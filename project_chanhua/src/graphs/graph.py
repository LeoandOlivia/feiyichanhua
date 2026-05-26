"""
非遗"创·造·营"数智教学工作流 - 主图编排
架构：输入→[知识库||搜索]→文化创新(1图+文案)→3分支并行→方案总结→END

分支1：视频制作（video_script → video_production）
分支2：工艺制作（process_breakdown → step_gen_loop）
分支3：周边+小红书（cultural_merchandise || xiaohongshu）
"""
from langgraph.graph import StateGraph, END
from graphs.state import (
    GlobalState,
    GraphInput,
    GraphOutput,
)

# 导入节点函数
from graphs.nodes.local_knowledge_node import local_knowledge_node
from graphs.nodes.web_search_node import web_search_node
from graphs.nodes.create_node import create_node
from graphs.nodes.video_script_node import video_script_node
from graphs.nodes.video_production_node import video_production_node
from graphs.nodes.process_breakdown_node import process_breakdown_node
from graphs.nodes.step_gen_loop_node import step_gen_loop_node
from graphs.nodes.cultural_merchandise_node import cultural_merchandise_node
from graphs.nodes.xiaohongshu_node import xiaohongshu_node
from graphs.nodes.summary_node import summary_node

# 创建状态图
builder = StateGraph(
    GlobalState,
    input_schema=GraphInput,
    output_schema=GraphOutput
)

# ========== 添加节点 ==========
# 知识检索层
builder.add_node("local_knowledge", local_knowledge_node)
builder.add_node("web_search", web_search_node)

# 文化创新层（仅生成1张设计图+文案）
builder.add_node("create", create_node, metadata={
    "type": "agent",
    "llm_cfg": "config/create_design_cfg.json"
})

# 分支1：视频制作
builder.add_node("video_script", video_script_node, metadata={
    "type": "agent",
    "llm_cfg": "config/video_script_cfg.json"
})
builder.add_node("video_production", video_production_node)

# 分支2：工艺制作
builder.add_node("process_breakdown", process_breakdown_node, metadata={
    "type": "agent",
    "llm_cfg": "config/process_breakdown_cfg.json"
})
builder.add_node("step_gen_loop", step_gen_loop_node, metadata={
    "type": "looparray"
})

# 分支3：周边+小红书
builder.add_node("cultural_merchandise", cultural_merchandise_node, metadata={
    "type": "agent",
    "llm_cfg": "config/cultural_merchandise_cfg.json"
})
builder.add_node("xiaohongshu", xiaohongshu_node, metadata={
    "type": "agent",
    "llm_cfg": "config/xiaohongshu_cfg.json"
})

# 方案总结（生成中英文PDF手册）
builder.add_node("summary", summary_node, metadata={
    "type": "agent",
    "llm_cfg": "config/summary_cfg.json",
    "translate_cfg": "config/translate_cfg.json"
})

# ========== 设置边 ==========
# 入口 → 知识检索并行（通过__start__连接两个节点实现并行）
builder.add_edge("__start__", "local_knowledge")
builder.add_edge("__start__", "web_search")

# 知识检索并行汇聚 → 文化创新
builder.add_edge(["local_knowledge", "web_search"], "create")
builder.add_edge("create", "video_script")              # 分支1：视频
builder.add_edge("create", "process_breakdown")          # 分支2：工艺
builder.add_edge("create", "cultural_merchandise")       # 分支3：周边→小红书

# 分支1：视频脚本 → 视频制作
builder.add_edge("video_script", "video_production")

# 分支2：工艺拆解 → 步骤循环生成
builder.add_edge("process_breakdown", "step_gen_loop")

# 分支3：周边生成 → 小红书文案
builder.add_edge("cultural_merchandise", "xiaohongshu")

# 3个分支叶子节点汇聚 → 方案总结
builder.add_edge(
    ["video_production", "step_gen_loop", "xiaohongshu"],
    "summary"
)

# 方案总结 → END
builder.add_edge("summary", END)

# 编译图
main_graph = builder.compile()
