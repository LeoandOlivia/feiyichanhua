"""步骤循环生成节点 - 对每个制作步骤生成详细说明和示意图"""
import logging
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import StepGenLoopInput, StepGenLoopOutput

logger = logging.getLogger(__name__)


def step_gen_loop_node(
    state: StepGenLoopInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> StepGenLoopOutput:
    """
    title: 步骤循环生成
    desc: 循环遍历每个工艺步骤，调用子图生成详细操作说明和步骤示意图
    integrations: 大语言模型, 图片生成
    """
    ctx = runtime.context

    step_details: list[dict] = []
    step_images: list[str] = []

    try:
        from graphs.loop_graph import step_loop_graph

        for idx, step_info in enumerate(state.process_steps):
            if not isinstance(step_info, dict):
                continue

            logger.info(f"[step_gen_loop_node] 处理步骤 {idx+1}/{len(state.process_steps)}: {step_info.get('step_name', '')}")

            sub_result = step_loop_graph.invoke({"step_info": step_info})

            step_detail: dict = sub_result.get("step_detail", step_info)
            step_image_url: str = sub_result.get("step_image_url", "")

            step_details.append(step_detail)
            if step_image_url:
                step_images.append(step_image_url)

        logger.info(f"[step_gen_loop_node] 完成 {len(step_details)} 个步骤的详细生成")

    except Exception as e:
        logger.error(f"[step_gen_loop_node] 循环生成异常: {e}")
        for step_info in state.process_steps:
            if isinstance(step_info, dict):
                step_details.append(step_info)

    return StepGenLoopOutput(step_details=step_details, step_images=step_images)
