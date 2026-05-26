"""步骤循环子图 - 对单个制作步骤生成详细说明和示意图"""
import os
import json
import logging
from jinja2 import Template
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient, ImageGenerationClient
from graphs.state import (
    StepLoopState,
    StepLoopInput,
    StepLoopOutput,
    StepInstructionInput,
    StepInstructionOutput,
    StepImageInput,
    StepImageOutput
)

logger = logging.getLogger(__name__)


def step_instruction_node(
    state: StepInstructionInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> StepInstructionOutput:
    """
    title: 步骤说明生成
    desc: 为单个制作步骤生成详细的操作指导说明
    integrations: 大语言模型
    """
    ctx = runtime.context
    step_info: dict = state.step_info

    cfg_path: str = os.path.join(
        os.getenv("COZE_WORKSPACE_PATH", ""),
        config["metadata"]["llm_cfg"]
    )
    with open(cfg_path, "r", encoding="utf-8") as fd:
        _cfg: dict = json.load(fd)

    llm_config: dict = _cfg.get("config", {})
    sp: str = _cfg.get("sp", "")
    up: str = _cfg.get("up", "")

    up_tpl = Template(up)
    step_info_json: str = json.dumps(step_info, ensure_ascii=False) if isinstance(step_info, dict) else str(step_info)
    user_prompt: str = up_tpl.render({"step_info_json": step_info_json})

    step_instruction: str = ""

    try:
        client = LLMClient()
        messages = [
            SystemMessage(content=sp),
            HumanMessage(content=user_prompt)
        ]
        llm_result = client.invoke(
            messages=messages,
            model=llm_config.get("model", "doubao-seed-2-0-pro-260215"),
            temperature=llm_config.get("temperature", 0.1),
            top_p=llm_config.get("top_p", 0.3),
            max_completion_tokens=llm_config.get("max_completion_tokens", 4096)
        )

        llm_response: str = ""
        if hasattr(llm_result, "content"):
            llm_response = llm_result.content
        elif isinstance(llm_result, str):
            llm_response = llm_result

        # 解析JSON
        cleaned: str = llm_response.strip()
        if cleaned.startswith("```"):
            lines: list[str] = cleaned.split("\n")
            cleaned = "\n".join(lines[1:-1])

        try:
            instruction_data: dict = json.loads(cleaned)
        except json.JSONDecodeError:
            instruction_data = step_info.copy() if isinstance(step_info, dict) else {}
            instruction_data["detailed_instruction"] = cleaned

        step_instruction = json.dumps(instruction_data, ensure_ascii=False)
        logger.info(f"[step_instruction_node] 步骤 '{step_info.get('step_name', '')}' 说明生成完成")

    except Exception as e:
        step_instruction = json.dumps(step_info, ensure_ascii=False) if isinstance(step_info, dict) else "{}"
        logger.error(f"[step_instruction_node] 生成异常: {e}")

    return StepInstructionOutput(step_instruction=step_instruction)


def step_image_node(
    state: StepImageInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> StepImageOutput:
    """
    title: 步骤示意图生成
    desc: 为单个制作步骤生成操作示意图
    integrations: 图片生成
    """
    ctx = runtime.context
    step_info: dict = state.step_info
    step_image_url: str = ""

    # 优先使用步骤信息中的image_prompt
    image_prompt: str = ""
    if isinstance(step_info, dict):
        image_prompt = step_info.get("image_prompt", "")

    if not image_prompt:
        step_name: str = step_info.get("step_name", "craft step") if isinstance(step_info, dict) else "craft step"
        image_prompt = f"Close-up of ChanHua silk-wrapped flower crafting step: {step_name}, fingers holding a 4-5cm craft piece, visible silk thread winding texture, proportional elements, macro photography, clear workshop lighting, craft tutorial style"

    # 在提示词末尾追加比例要求，确保AI生图元素比例合理
    if isinstance(step_info, dict):
        step_num: int = step_info.get("step_number", 0)
        # 步骤1-2(打版/骨架): 强调手与小型部件的比例
        if step_num <= 2:
            image_prompt += ", close-up view, fingers and small 4-5cm craft parts in proportion, ruler nearby for scale reference"
        # 步骤3-4(缠线): 强调丝线与花瓣的比例
        elif step_num <= 4:
            image_prompt += ", close-up macro view, silk thread proportionally thin relative to 4-5cm petal, visible thread texture detail"
        # 步骤5+(组装/修整): 强调整体作品与手的比例
        else:
            image_prompt += ", close-up view, hand holding finished 4-5cm silk-wrapped flower, all parts in correct proportion, product scale reference"

    try:
        img_client = ImageGenerationClient()
        img_result = img_client.generate(prompt=image_prompt)

        if hasattr(img_result, "image_urls"):
            urls = img_result.image_urls
            if urls and isinstance(urls, list) and len(urls) > 0:
                step_image_url = urls[0]
        elif isinstance(img_result, dict):
            step_image_url = img_result.get("url", "")
        elif isinstance(img_result, str):
            step_image_url = img_result

        logger.info(f"[step_image_node] 步骤 '{step_info.get('step_name', '')}' 示意图生成完成")

    except Exception as e:
        logger.warning(f"[step_image_node] 图片生成异常: {e}")

    return StepImageOutput(step_image_url=step_image_url)


# ============ 构建子图 ============

_builder = StateGraph(
    StepLoopState,
    input_schema=StepLoopInput,
    output_schema=StepLoopOutput
)

_builder.add_node(
    "step_instruction",
    step_instruction_node,
    metadata={"type": "agent", "llm_cfg": "config/step_instruction_cfg.json"}
)
_builder.add_node("step_image", step_image_node)

_builder.set_entry_point("step_instruction")
_builder.add_edge("step_instruction", "step_image")
_builder.add_edge("step_image", END)

step_loop_graph = _builder.compile()
