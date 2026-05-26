"""工艺拆解节点 - 将设计方案拆解为标准化制作步骤"""
import os
import json
import logging
from jinja2 import Template
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import ProcessBreakdownInput, ProcessBreakdownOutput

logger = logging.getLogger(__name__)


def process_breakdown_node(
    state: ProcessBreakdownInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> ProcessBreakdownOutput:
    """
    title: 工艺拆解
    desc: 将缠花设计方案拆解为标准化的制作步骤，每个步骤含描述和生图提示词
    integrations: 大语言模型
    """
    ctx = runtime.context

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
    user_prompt: str = up_tpl.render({
        "design_copy": state.design_copy,
        "local_knowledge_result": state.local_knowledge_result
    })

    process_steps: list[dict] = []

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
            max_completion_tokens=llm_config.get("max_completion_tokens", 8192)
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

        result_data: dict = {}
        try:
            result_data = json.loads(cleaned)
        except json.JSONDecodeError:
            result_data = {"process_steps": []}

        raw_steps: list = result_data.get("process_steps", [])
        if isinstance(raw_steps, list):
            for step in raw_steps:
                if isinstance(step, dict):
                    process_steps.append(step)

        logger.info(f"[process_breakdown_node] 拆解为 {len(process_steps)} 个步骤")

    except Exception as e:
        logger.error(f"[process_breakdown_node] 拆解异常: {e}")

    return ProcessBreakdownOutput(process_steps=process_steps)
