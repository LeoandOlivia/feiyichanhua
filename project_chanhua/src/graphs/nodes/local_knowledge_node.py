"""本地知识库检索节点 - 从缠花作品集和设计方案知识库中检索相关信息"""
import logging
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import KnowledgeClient
from graphs.state import LocalKnowledgeInput, LocalKnowledgeOutput

logger = logging.getLogger(__name__)


def local_knowledge_node(
    state: LocalKnowledgeInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> LocalKnowledgeOutput:
    """
    title: 本地知识库检索
    desc: 从缠花作品集和设计方案知识库中检索与设计理念相关的参考信息
    integrations: 知识库
    """
    ctx = runtime.context
    design_concept: str = state.design_concept

    try:
        client = KnowledgeClient()
        query_text: str = f"缠花 {design_concept} 设计方案 作品 工艺技法"
        search_result = client.search(query=query_text, top_k=5)

        knowledge_parts: list[str] = []
        if isinstance(search_result, dict):
            items = search_result.get("items", search_result.get("results", []))
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict):
                        content = item.get("content", item.get("text", ""))
                        if content:
                            knowledge_parts.append(str(content))
                    elif isinstance(item, str):
                        knowledge_parts.append(item)
        elif isinstance(search_result, str):
            knowledge_parts.append(search_result)

        result_text: str = "\n---\n".join(knowledge_parts) if knowledge_parts else "知识库中暂无相关资料，将基于通用缠花知识进行创作"
        logger.info(f"[local_knowledge_node] 检索到 {len(knowledge_parts)} 条相关知识")

    except Exception as e:
        result_text: str = f"知识库检索异常，将基于通用知识创作：{e}"
        logger.warning(f"[local_knowledge_node] 检索异常: {e}")

    return LocalKnowledgeOutput(local_knowledge_result=result_text)
