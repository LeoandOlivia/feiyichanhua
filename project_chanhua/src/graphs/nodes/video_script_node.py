"""视频脚本与分镜生成节点 - 生成文化传播视频脚本与分镜"""
import os
import json
import logging
from typing import List, Dict, Any
from jinja2 import Template
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import VideoScriptInput, VideoScriptOutput

logger = logging.getLogger(__name__)


def video_script_node(
    state: VideoScriptInput,
    config: RunnableConfig,
    runtime: Runtime[Context],
) -> VideoScriptOutput:
    """
    title: 视频脚本分镜
    desc: 根据设计文案生成文化传播视频脚本与分镜(10秒)，聚焦文化传播而非工艺介绍
    integrations: 大语言模型
    """
    ctx = runtime.context

    cfg_file: str = os.path.join(
        os.getenv("COZE_WORKSPACE_PATH"), config["metadata"]["llm_cfg"]
    )
    with open(cfg_file, "r", encoding="utf-8") as fd:
        _cfg: dict = json.load(fd)

    llm_config: dict = _cfg.get("config", {})
    sp: str = _cfg.get("sp", "")
    up: str = _cfg.get("up", "")

    up_tpl = Template(up)
    user_prompt_content: str = up_tpl.render(
        {
            "design_copy": state.design_copy,
        }
    )

    llm_client = LLMClient()
    messages = [
        SystemMessage(content=sp),
        HumanMessage(content=user_prompt_content),
    ]
    llm_result = llm_client.invoke(
        messages=messages,
        model=llm_config.get("model", "doubao-seed-2-0-lite-260215"),
        temperature=llm_config.get("temperature", 0.7),
        top_p=llm_config.get("top_p", 0.9),
        max_completion_tokens=llm_config.get("max_completion_tokens", 4096),
    )

    raw_text: str = ""
    if hasattr(llm_result, "content"):
        raw_text = llm_result.content or ""
    elif isinstance(llm_result, str):
        raw_text = llm_result

    # 提取JSON
    json_str: str = raw_text
    if "```json" in json_str:
        json_str = json_str.split("```json", 1)[1]
        json_str = json_str.split("```", 1)[0]
    elif "```" in json_str:
        json_str = json_str.split("```", 1)[1]
        json_str = json_str.split("```", 1)[0]

    json_str = json_str.strip()

    video_script: str = ""
    video_storyboard: List[Dict[str, Any]] = []

    try:
        result: dict = json.loads(json_str)
        video_script = result.get("video_script", "")
        video_storyboard = result.get("video_storyboard", [])
        if not isinstance(video_storyboard, list):
            video_storyboard = []
    except json.JSONDecodeError:
        video_script = raw_text
        video_storyboard = []

    logger.info(
        f"[video_script] 文化传播视频脚本生成完成，分镜数: {len(video_storyboard)}"
    )

    return VideoScriptOutput(
        video_script=video_script,
        video_storyboard=video_storyboard,
    )
