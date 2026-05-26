"""小红书文案生成节点 - 基于设计方案和文化周边生成小红书种草文案"""
import os
import json
import logging
from jinja2 import Template
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import XiaohongshuInput, XiaohongshuOutput

logger = logging.getLogger(__name__)


def xiaohongshu_node(
    state: XiaohongshuInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> XiaohongshuOutput:
    """
    title: 小红书文案生成
    desc: 基于设计方案和文化周边设计，生成小红书种草文案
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

    cultural_info: str = ""
    if state.cultural_images:
        cultural_info = f"共设计了{len(state.cultural_images)}款文化周边产品（含贴纸、手机壳、帆布包、冰箱贴、明信片等）"

    up_tpl = Template(up)
    user_prompt: str = up_tpl.render({
        "design_copy": state.design_copy,
        "cultural_info": cultural_info
    })

    xiaohongshu_copy: str = ""

    try:
        client = LLMClient()
        messages = [
            SystemMessage(content=sp),
            HumanMessage(content=user_prompt)
        ]
        llm_result = client.invoke(
            messages=messages,
            model=llm_config.get("model", "doubao-seed-2-0-pro-260215"),
            temperature=llm_config.get("temperature", 0.7),
            top_p=llm_config.get("top_p", 0.8),
            max_completion_tokens=llm_config.get("max_completion_tokens", 4096)
        )

        if hasattr(llm_result, "content"):
            xiaohongshu_copy = llm_result.content
        elif isinstance(llm_result, str):
            xiaohongshu_copy = llm_result

        logger.info(f"[xiaohongshu_node] 文案生成完成，长度 {len(xiaohongshu_copy)}")

    except Exception as e:
        xiaohongshu_copy = f"小红书文案生成异常：{e}"
        logger.error(f"[xiaohongshu_node] 生成异常: {e}")

    return XiaohongshuOutput(xiaohongshu_copy=xiaohongshu_copy)
