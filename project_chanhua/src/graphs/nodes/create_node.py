"""文化创新节点 - 生成1张缠花设计图和设计文案"""
import os
import json
import logging
from jinja2 import Template
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient, ImageGenerationClient
from graphs.state import CreateInput, CreateOutput

logger = logging.getLogger(__name__)


def create_node(
    state: CreateInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> CreateOutput:
    """
    title: 文化创新生成
    desc: 基于知识库和搜索结果，生成缠花产品设计图(1张)和设计文案
    integrations: 大语言模型, 图片生成
    """
    ctx = runtime.context

    # 1. 读取LLM配置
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
        "design_concept": state.design_concept,
        "local_knowledge_result": state.local_knowledge_result,
        "web_search_result": state.web_search_result
    })

    design_copy: str = ""
    design_images: list = []

    try:
        client = LLMClient()
        messages = [
            SystemMessage(content=sp),
            HumanMessage(content=user_prompt)
        ]
        llm_result = client.invoke(
            messages=messages,
            model=llm_config.get("model", "doubao-seed-2-0-pro-260215"),
            temperature=llm_config.get("temperature", 0.8),
            top_p=llm_config.get("top_p", 0.9),
            max_completion_tokens=llm_config.get("max_completion_tokens", 4096)
        )

        llm_response: str = ""
        if hasattr(llm_result, "content"):
            llm_response = llm_result.content
        elif isinstance(llm_result, str):
            llm_response = llm_result

        # 解析LLM返回的JSON
        design_data: dict = {}
        cleaned: str = llm_response.strip()
        if cleaned.startswith("```"):
            lines: list = cleaned.split("\n")
            cleaned = "\n".join(lines[1:-1])

        try:
            design_data = json.loads(cleaned)
        except json.JSONDecodeError:
            design_data = {"design_copy": cleaned, "image_prompt": ""}

        design_copy = str(design_data.get("design_copy", cleaned))
        image_prompt: str = str(design_data.get("image_prompt", ""))

        # 2. 生成1张产品设计图
        if image_prompt and image_prompt.strip():
            try:
                img_client = ImageGenerationClient()
                img_result = img_client.generate(prompt=image_prompt.strip())
                img_url: str = ""
                if hasattr(img_result, "image_urls"):
                    urls = img_result.image_urls
                    if urls and isinstance(urls, list) and len(urls) > 0:
                        img_url = urls[0]
                elif isinstance(img_result, dict):
                    img_url = img_result.get("url", "")
                elif isinstance(img_result, str):
                    img_url = img_result

                if img_url:
                    design_images.append(img_url)
                    logger.info("[create_node] 设计图生成成功")
            except Exception as img_err:
                logger.warning(f"[create_node] 产品设计图生成异常: {img_err}")

        logger.info(f"[create_node] 设计文案生成完成，产品图{len(design_images)}张")

    except Exception as e:
        design_copy = f"设计方案生成异常：{e}"
        logger.error(f"[create_node] 生成异常: {e}")

    return CreateOutput(
        design_images=design_images,
        design_copy=design_copy,
    )
