import os
import json
import time
import logging
from typing import List, Dict, Any, Optional

from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import VideoGenerationClient, TTSClient
from coze_coding_dev_sdk.video.models import TextContent, ImageURLContent, ImageURL
from coze_coding_dev_sdk.video_edit import VideoEditClient
from coze_coding_dev_sdk.video_edit.models import (
    SubtitleConfig,
    FontPosConfig,
    TextItem,
    OutputSync,
)

from graphs.state import VideoProductionInput, VideoProductionOutput

logger = logging.getLogger(__name__)


def video_production_node(
    state: VideoProductionInput,
    config: RunnableConfig,
    runtime: Runtime[Context],
) -> VideoProductionOutput:
    """
    title: 文化宣传视频制作
    desc: 根据分镜生成10秒文化传播英文视频，含字幕和音频，支持失败重试
    integrations: 视频生成, TTS语音合成, 视频编辑
    """
    ctx = runtime.context

    storyboard: List[Dict[str, Any]] = state.video_storyboard
    design_images: List[str] = state.design_images

    if not storyboard:
        logger.warning("[video_production] 无分镜数据，跳过视频生成")
        return VideoProductionOutput(english_video_url="")

    video_client = VideoGenerationClient()
    tts_client = TTSClient()
    edit_client = VideoEditClient()

    # 取第一组分镜（仅1段10秒）
    scene: Dict[str, Any] = storyboard[0]
    scene_narration: str = scene.get("narration_en", "")
    first_frame_prompt: str = scene.get("first_frame_prompt", "")

    # 第一步：生成10秒视频（带重试机制，最多3次）
    scene_url: str = ""
    max_retries: int = 3
    for attempt in range(1, max_retries + 1):
        try:
            content_items: list = []
            # 添加首帧图片参考
            ref_image: str = design_images[0] if design_images else ""
            if ref_image:
                content_items.append(ImageURLContent(image_url=ImageURL(url=ref_image), role="first_frame"))
            content_items.append(TextContent(text=first_frame_prompt))

            logger.info(f"[video_production] 开始生成10秒视频（第{attempt}次尝试）...")

            video_url_result, _, _ = video_client.video_generation(
                content_items=content_items,
                duration=10,
                ratio="9:16",
            )

            if video_url_result:
                scene_url = video_url_result
                logger.info(f"[video_production] 视频生成成功: {scene_url[:80]}...")
                break
            else:
                logger.warning(f"[video_production] 第{attempt}次视频生成返回空URL")

        except Exception as e:
            logger.error(f"[video_production] 第{attempt}次视频生成异常: {e}")

        # 重试前等待（递增等待时间）
        if attempt < max_retries and not scene_url:
            wait_sec: int = attempt * 10
            logger.info(f"[video_production] 等待{wait_sec}秒后重试...")
            time.sleep(wait_sec)

    if not scene_url:
        logger.warning("[video_production] 视频生成失败（已重试3次），跳过后续步骤")
        return VideoProductionOutput(english_video_url="")

    # 第二步：TTS生成英文旁白音频
    audio_url: str = ""
    try:
        logger.info("[video_production] 开始生成英文旁白TTS...")
        tts_audio_url, _ = tts_client.synthesize(
            uid="ich_workflow",
            text=scene_narration,
            speaker="zh_female_vv_uranus_bigtts",
        )
        if tts_audio_url:
            audio_url = tts_audio_url
            logger.info(f"[video_production] TTS音频生成成功: {audio_url[:80]}...")
    except Exception as e:
        logger.error(f"[video_production] TTS生成异常: {e}")

    # 第三步：音视频合并
    video_with_audio_url: str = scene_url
    if audio_url:
        try:
            logger.info("[video_production] 开始合并音视频...")
            compile_response = edit_client.compile_video_audio(
                video=scene_url,
                audio=audio_url,
                output_sync=OutputSync(sync_method="trim", sync_mode="video"),
            )
            if compile_response and hasattr(compile_response, "url") and compile_response.url:
                video_with_audio_url = compile_response.url
            logger.info("[video_production] 音视频合并完成")
        except Exception as e:
            logger.error(f"[video_production] 音视频合并异常: {e}")

    # 第四步：添加英文字幕
    final_url: str = video_with_audio_url
    try:
        words: List[str] = scene_narration.split()
        subtitle_items: List[TextItem] = []
        words_per_line: int = 6
        video_duration_sec: float = 10.0
        for i in range(0, len(words), words_per_line):
            line_text: str = " ".join(words[i : i + words_per_line])
            start_sec: float = round(i / max(len(words), 1) * video_duration_sec, 2)
            end_sec: float = round(min((i + words_per_line) / max(len(words), 1), 1.0) * video_duration_sec, 2)
            subtitle_items.append(
                TextItem(text=line_text, start_time=start_sec, end_time=end_sec)
            )

        if subtitle_items:
            logger.info("[video_production] 开始添加英文字幕...")
            subtitle_config = SubtitleConfig(
                font_pos_config=FontPosConfig(
                    pos_x="0",
                    pos_y="85%",
                    width="100%",
                    height="10%",
                ),
                font_size=36,
                font_color="#FFFFFFFF",
                font_type="1525745",
                background_color="#00000000",
                background_border_width=0,
                border_width=1,
                border_color="#00000088",
            )

            subtitle_result = edit_client.add_subtitles(
                video=video_with_audio_url,
                subtitle_config=subtitle_config,
                text_list=subtitle_items,
            )
            if subtitle_result and hasattr(subtitle_result, "url") and subtitle_result.url:
                final_url = subtitle_result.url

            logger.info("[video_production] 字幕添加完成")

    except Exception as e:
        logger.error(f"[video_production] 字幕添加异常: {e}")

    logger.info("[video_production] 文化宣传视频制作完成！")

    return VideoProductionOutput(english_video_url=final_url)
