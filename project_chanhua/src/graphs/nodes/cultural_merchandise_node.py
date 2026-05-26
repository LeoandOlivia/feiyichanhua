"""文化周边生成节点 - 根据设计文案生成文化周边产品图片"""
import os
import json
import logging
from jinja2 import Template
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient, ImageGenerationClient
from graphs.state import CulturalMerchandiseInput, CulturalMerchandiseOutput

logger = logging.getLogger(__name__)


def cultural_merchandise_node(
    state: CulturalMerchandiseInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> CulturalMerchandiseOutput:
    """
    title: 文化周边生成
    desc: 根据设计文案和设计图，生成文化周边产品设计图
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
        "design_copy": state.design_copy
    })

    cultural_images: list = []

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
            top_p=llm_config.get("top_p", 0.9),
            max_completion_tokens=llm_config.get("max_completion_tokens", 2048)
        )

        llm_response: str = ""
        if hasattr(llm_result, "content"):
            llm_response = llm_result.content
        elif isinstance(llm_result, str):
            llm_response = llm_result

        # 解析LLM返回的JSON
        cleaned: str = llm_response.strip()
        if cleaned.startswith("```"):
            lines: list = cleaned.split("\n")
            cleaned = "\n".join(lines[1:-1])

        merchandise_data: dict = {}
        try:
            merchandise_data = json.loads(cleaned)
        except json.JSONDecodeError:
            merchandise_data = {"cultural_image_prompts": []}

        cultural_image_prompts: list = merchandise_data.get("cultural_image_prompts", [])
        if not isinstance(cultural_image_prompts, list):
            cultural_image_prompts = []

        # 2. 生成文化周边设计图
        if cultural_image_prompts:
            try:
                img_client = ImageGenerationClient()
                for idx, prompt in enumerate(cultural_image_prompts):
                    prompt_str: str = str(prompt)
                    if not prompt_str.strip():
                        continue
                    img_result = img_client.generate(prompt=prompt_str)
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
                        cultural_images.append(img_url)
                        logger.info(f"[cultural_merchandise] 文化周边图{idx+1}生成成功")
            except Exception as img_err:
                logger.warning(f"[cultural_merchandise] 文化周边图生成异常: {img_err}")

        logger.info(f"[cultural_merchandise] 文化周边图生成完成，共{len(cultural_images)}张")

    except Exception as e:
        logger.error(f"[cultural_merchandise] 生成异常: {e}")

    return CulturalMerchandiseOutput(cultural_images=cultural_images)
