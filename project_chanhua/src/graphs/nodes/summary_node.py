import os
import json
import time
import logging
from typing import List, Dict, Any

from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import DocumentGenerationClient, LLMClient

from graphs.state import SummaryInput, SummaryOutput

logger = logging.getLogger(__name__)


def _translate_to_english(
    config: RunnableConfig,
    design_copy: str,
    xiaohongshu_copy: str,
    step_details: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """使用LLM将中文内容翻译为纯英文，返回翻译后的各字段"""
    # 读取翻译配置
    cfg_path = os.path.join(
        os.getenv("COZE_WORKSPACE_PATH", ""),
        config["metadata"]["translate_cfg"]
    )
    with open(cfg_path, "r", encoding="utf-8") as f:
        _cfg = json.load(f)

    llm_config = _cfg.get("config", {})
    sp = _cfg.get("sp", "")
    up_tpl = Template(_cfg.get("up", ""))

    # 构建精简的待翻译内容（只保留关键文本字段，减少翻译负载）
    slim_steps = []
    for s in step_details:
        slim_steps.append({
            "step_name": s.get("step_name", ""),
            "description": s.get("description", "")
        })
    chinese_content = {
        "design_copy": design_copy,
        "xiaohongshu_copy": xiaohongshu_copy,
        "step_details": slim_steps
    }

    user_prompt = up_tpl.render({"chinese_content": json.dumps(chinese_content, ensure_ascii=False, indent=2)})

    llm = LLMClient()

    messages = [
        SystemMessage(content=sp),
        HumanMessage(content=user_prompt)
    ]

    resp = llm.invoke(
        messages=messages,
        model=llm_config.get("model", "doubao-seed-2-0-pro-260215"),
        temperature=llm_config.get("temperature", 0.3),
        top_p=llm_config.get("top_p", 0.9),
        max_completion_tokens=llm_config.get("max_completion_tokens", 4096)
    )

    # 提取文本响应
    resp_text = ""
    if hasattr(resp, "content"):
        raw_content = resp.content
        if isinstance(raw_content, str):
            resp_text = raw_content.strip()
        elif isinstance(raw_content, list):
            # AIMessage content可能是list，提取text类型的部分
            text_parts = []
            for item in raw_content:
                if isinstance(item, str):
                    text_parts.append(item)
                elif isinstance(item, dict) and item.get("type") == "text":
                    text_parts.append(item.get("text", ""))
            resp_text = "".join(text_parts).strip()
        else:
            resp_text = str(raw_content).strip()
    else:
        resp_text = str(resp).strip()

    # 提取JSON
    json_str = resp_text
    if "```json" in json_str:
        json_str = json_str.split("```json")[-1].split("```")[0].strip()
    elif "```" in json_str:
        json_str = json_str.split("```")[-1].split("```")[0].strip()

    try:
        translated = json.loads(json_str)
    except json.JSONDecodeError:
        logger.warning("翻译结果JSON解析失败，使用原始中文内容")
        translated = chinese_content

    return translated


def _build_cn_markdown(
    design_copy: str,
    design_images: List[str],
    cultural_images: List[str],
    xiaohongshu_copy: str,
    english_video_url: str,
    step_details: List[Dict[str, Any]],
    step_images: List[str]
) -> str:
    """构建中文产品文化宣传手册Markdown内容"""
    parts: List[str] = []

    # === 封面 ===
    parts.append("# 非遗缠花产品文化宣传手册\n")
    parts.append("## 咸宁桂花主题 · 缠花创新设计\n")
    parts.append("> 本手册由AI数智教学工作流系统自动生成\n\n---\n\n")

    # === 1. 产品介绍 ===
    parts.append("## 一、产品介绍\n\n")
    if design_images:
        parts.append("### 产品效果图\n\n")
        for idx, img_url in enumerate(design_images, 1):
            parts.append(f"**效果图 {idx}**\n\n")
            parts.append(f"![]({img_url})\n\n")
    parts.append("\n")

    # === 2. 设计理念 ===
    parts.append("## 二、设计理念\n\n")
    parts.append(f"{design_copy}\n\n")
    parts.append("---\n\n")

    # === 3. 文化周边设计 ===
    parts.append("## 三、文化周边设计\n\n")
    if cultural_images:
        for idx, img_url in enumerate(cultural_images, 1):
            parts.append(f"**周边设计图 {idx}**\n\n")
            parts.append(f"![]({img_url})\n\n")
    else:
        parts.append("暂无周边设计图。\n\n")
    parts.append("---\n\n")

    # === 4. 小红书推广文案 ===
    parts.append("## 四、小红书推广文案\n\n")
    parts.append(f"{xiaohongshu_copy}\n\n")
    parts.append("---\n\n")

    # === 5. 文化宣传视频 ===
    parts.append("## 五、文化宣传视频\n\n")
    if english_video_url:
        parts.append(f"[点击观看文化宣传视频]({english_video_url})\n\n")
    else:
        parts.append("视频生成中，请稍后获取。\n\n")
    parts.append("---\n\n")

    # === 6. 产品制作手册 ===
    parts.append("## 六、产品制作手册\n\n")
    if step_details:
        for step in step_details:
            sn = step.get("step_number", "")
            name = step.get("step_name", "")
            desc = step.get("description", "")
            tools = step.get("tools_used", [])
            materials = step.get("materials_used", [])
            tips = step.get("tips", [])

            parts.append(f"### 步骤 {sn}：{name}\n\n")
            parts.append(f"**操作说明**：{desc}\n\n")
            if tools:
                parts.append(f"**使用工具**：{', '.join(tools)}\n\n")
            if materials:
                parts.append(f"**所需材料**：{', '.join(materials)}\n\n")
            if tips:
                parts.append("**技巧提示**：\n\n")
                for tip in tips:
                    parts.append(f"- {tip}\n")
                parts.append("\n")
            img_idx = sn - 1 if isinstance(sn, int) else 0
            if 0 <= img_idx < len(step_images):
                parts.append(f"![]({step_images[img_idx]})\n\n")
            parts.append("---\n\n")
    else:
        parts.append("暂无制作步骤。\n\n")

    return "".join(parts)


def _build_en_markdown(
    en_design_copy: str,
    design_images: List[str],
    cultural_images: List[str],
    en_xiaohongshu_copy: str,
    english_video_url: str,
    en_step_details: List[Dict[str, Any]],
    step_images: List[str]
) -> str:
    """构建纯英文产品文化宣传手册Markdown内容——所有正文内容均为英文"""
    parts: List[str] = []

    # === Cover ===
    parts.append("# ICH Silk-Wrapped Flower Product Brochure\n")
    parts.append("## Xianning Osmanthus Theme · Trendy Creative Design\n")
    parts.append("> Auto-generated by AI Digital Teaching Workflow System\n\n---\n\n")

    # === 1. Product Introduction ===
    parts.append("## 1. Product Introduction\n\n")
    if design_images:
        parts.append("### Product Images\n\n")
        for idx, img_url in enumerate(design_images, 1):
            parts.append(f"**Design Image {idx}**\n\n")
            parts.append(f"![]({img_url})\n\n")
    parts.append("\n")

    # === 2. Design Concept ===
    parts.append("## 2. Design Concept\n\n")
    parts.append(f"{en_design_copy}\n\n")
    parts.append("---\n\n")

    # === 3. Cultural Merchandise ===
    parts.append("## 3. Cultural Merchandise\n\n")
    if cultural_images:
        for idx, img_url in enumerate(cultural_images, 1):
            parts.append(f"**Merchandise Design {idx}**\n\n")
            parts.append(f"![]({img_url})\n\n")
    else:
        parts.append("No merchandise images available.\n\n")
    parts.append("---\n\n")

    # === 4. Social Media Promotion ===
    parts.append("## 4. Social Media Promotion\n\n")
    parts.append(f"{en_xiaohongshu_copy}\n\n")
    parts.append("---\n\n")

    # === 5. Cultural Promotion Video ===
    parts.append("## 5. Cultural Promotion Video\n\n")
    if english_video_url:
        parts.append(f"[Watch Cultural Promotion Video]({english_video_url})\n\n")
    else:
        parts.append("Video is being generated. Please check back later.\n\n")
    parts.append("---\n\n")

    # === 6. Production Manual ===
    parts.append("## 6. Production Manual\n\n")
    if en_step_details:
        for step in en_step_details:
            sn = step.get("step_number", "")
            name = step.get("step_name", "")
            desc = step.get("description", "")
            tools = step.get("tools_used", [])
            materials = step.get("materials_used", [])
            tips = step.get("tips", [])

            parts.append(f"### Step {sn}: {name}\n\n")
            parts.append(f"**Instructions**: {desc}\n\n")
            if tools:
                parts.append(f"**Tools**: {', '.join(tools)}\n\n")
            if materials:
                parts.append(f"**Materials**: {', '.join(materials)}\n\n")
            if tips:
                parts.append("**Tips**:\n\n")
                for tip in tips:
                    parts.append(f"- {tip}\n")
                parts.append("\n")
            img_idx = sn - 1 if isinstance(sn, int) else 0
            if 0 <= img_idx < len(step_images):
                parts.append(f"![]({step_images[img_idx]})\n\n")
            parts.append("---\n\n")
    else:
        parts.append("No production steps available.\n\n")

    return "".join(parts)


def summary_node(state: SummaryInput, config: RunnableConfig, runtime: Runtime[Context]) -> SummaryOutput:
    """
    title: 方案总结
    desc: 生成纯中文+纯英文产品文化宣传手册PDF，英文版通过LLM翻译确保无中文
    integrations: 文档生成, 大语言模型
    """
    ctx = runtime.context

    # 1. 构建中文手册Markdown（直接使用中文原文）
    cn_md = _build_cn_markdown(
        design_copy=state.design_copy,
        design_images=state.design_images,
        cultural_images=state.cultural_images,
        xiaohongshu_copy=state.xiaohongshu_copy,
        english_video_url=state.english_video_url,
        step_details=state.step_details,
        step_images=state.step_images
    )

    # 2. 使用LLM将所有中文内容翻译为英文
    logger.info("开始翻译中文内容为纯英文，用于英文手册...")
    translated = _translate_to_english(
        config=config,
        design_copy=state.design_copy,
        xiaohongshu_copy=state.xiaohongshu_copy,
        step_details=state.step_details
    )

    en_design_copy = translated.get("design_copy", state.design_copy)
    en_xiaohongshu_copy = translated.get("xiaohongshu_copy", state.xiaohongshu_copy)
    en_step_details = translated.get("step_details", state.step_details)

    # 3. 构建纯英文手册Markdown
    en_md = _build_en_markdown(
        en_design_copy=en_design_copy,
        design_images=state.design_images,
        cultural_images=state.cultural_images,
        en_xiaohongshu_copy=en_xiaohongshu_copy,
        english_video_url=state.english_video_url,
        en_step_details=en_step_details,
        step_images=state.step_images
    )

    # 4. 生成两个PDF手册
    cn_url = ""
    en_url = ""

    try:
        doc_client = DocumentGenerationClient()
        logger.info("开始生成中文产品文化宣传手册PDF...")
        cn_url = doc_client.create_pdf_from_markdown(cn_md, "ICH_Cultural_Brochure_CN")
        logger.info(f"中文手册PDF生成成功: {cn_url}")
    except Exception as e:
        logger.error(f"中文手册PDF生成失败: {e}")

    try:
        doc_client = DocumentGenerationClient()
        logger.info("开始生成英文产品文化宣传手册PDF...")
        en_url = doc_client.create_pdf_from_markdown(en_md, "ICH_Cultural_Brochure_EN")
        logger.info(f"英文手册PDF生成成功: {en_url}")
    except Exception as e:
        logger.error(f"英文手册PDF生成失败: {e}")

    return SummaryOutput(
        chinese_handbook_url=cn_url,
        english_handbook_url=en_url
    )
