"""在线搜索节点 - 搜索缠花相关的设计趋势和市场热点"""
import logging
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import SearchClient
from graphs.state import WebSearchInput, WebSearchOutput

logger = logging.getLogger(__name__)


def web_search_node(
    state: WebSearchInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> WebSearchOutput:
    """
    title: 在线搜索
    desc: 搜索缠花相关的设计趋势、市场热点和文化创新案例
    integrations: Web搜索
    """
    ctx = runtime.context
    design_concept: str = state.design_concept

    try:
        client = SearchClient()
        query_text: str = f"缠花 非遗 设计创新 {design_concept} 2024 趋势"
        search_result = client.search(query=query_text, count=5)

        search_parts: list[str] = []
        if isinstance(search_result, dict):
            items = search_result.get("items", search_result.get("results", []))
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict):
                        title = item.get("title", "")
                        snippet = item.get("snippet", item.get("content", ""))
                        if title or snippet:
                            search_parts.append(f"{title}: {snippet}")
                    elif isinstance(item, str):
                        search_parts.append(item)
        elif isinstance(search_result, str):
            search_parts.append(search_result)

        result_text: str = "\n---\n".join(search_parts) if search_parts else "未搜索到相关结果"
        logger.info(f"[web_search_node] 搜索到 {len(search_parts)} 条结果")

    except Exception as e:
        result_text: str = f"在线搜索异常：{e}"
        logger.warning(f"[web_search_node] 搜索异常: {e}")

    return WebSearchOutput(web_search_result=result_text)
