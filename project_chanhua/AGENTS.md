## 项目概述
- **名称**: 非遗"创·造·营"数智教学工作流系统
- **功能**: 以咸宁桂花缠花为例，融合年轻人潮流元素，实现"AI+非遗"教学与文化出海，最终输出产品文化宣传中英文PDF手册

### DAG 工作流架构（3分支并行）
```
Input(固定:咸宁桂花+潮流元素)
  → [本地知识库 || 在线搜索] → 文化创新(1张设计图+文案)
      → 分支1: 视频脚本 → 视频制作(英文10秒+字幕+配音)
      → 分支2: 工艺拆解 → 步骤循环生成
      → 分支3: 周边生成 → 小红书文案
  → 方案总结(纯中文PDF + 纯英文PDF)
```

### 节点清单
| 节点名 | 文件位置 | 类型 | 功能描述 | 分支逻辑 | 配置文件 |
|-------|---------|------|---------|---------|---------|
| local_knowledge | `nodes/local_knowledge_node.py` | task | 本地知识库检索缠花作品集和设计方案 | - | - |
| web_search | `nodes/web_search_node.py` | task | 在线搜索咸宁桂花文化资讯与潮流趋势 | - | - |
| create | `nodes/create_node.py` | agent | 文化创新生成：1张产品设计图+设计文案 | 扇出到3个分支 | `config/create_design_cfg.json` |
| video_script | `nodes/video_script_node.py` | agent | 文化传播视频脚本和分镜(10秒1场景) | 分支1 | `config/video_script_cfg.json` |
| video_production | `nodes/video_production_node.py` | task | 英文文化宣传视频(10秒+英文字幕+TTS配音) | 分支1 | - |
| process_breakdown | `nodes/process_breakdown_node.py` | agent | 工艺拆解：拆解制作步骤+步骤图片提示词 | 分支2 | `config/process_breakdown_cfg.json` |
| step_gen_loop | `nodes/step_gen_loop_node.py` | looparray | 循环调用子图，为每个步骤生成说明和图片 | 分支2 | - |
| cultural_merchandise | `nodes/cultural_merchandise_node.py` | agent | 文化周边产品设计图生成(贴纸/手机壳/帆布袋等) | 分支3 | `config/cultural_merchandise_cfg.json` |
| xiaohongshu | `nodes/xiaohongshu_node.py` | agent | 小红书推广文案生成(基于设计+周边) | 分支3 | `config/xiaohongshu_cfg.json` |
| summary | `nodes/summary_node.py` | agent | 生成纯中文+纯英文产品文化宣传手册PDF(英文版通过LLM翻译) | 汇聚3个分支 | `config/summary_cfg.json`, `config/translate_cfg.json` |

**类型说明**: task(task节点) / agent(大模型) / condition(条件分支) / looparray(列表循环) / loopcond(条件循环)

## 子图清单
| 子图名 | 文件位置 | 功能描述 | 被调用节点 |
|-------|---------|------|---------|
| step_subgraph | `graphs/loop_graph.py` | 单个步骤的说明生成与图片生成 | step_gen_loop |

## 技能使用
- 节点 `local_knowledge` 使用 **知识库(Knowledge)** 技能
- 节点 `web_search` 使用 **Web搜索** 技能
- 节点 `create` 使用 **大语言模型(LLM)** + **图片生成(Image Generation)** 技能
- 节点 `video_script` 使用 **大语言模型(LLM)** 技能
- 节点 `video_production` 使用 **视频生成(Video Generation)** + **视频编辑(Video Edit)** + **TTS语音合成** 技能
- 节点 `process_breakdown` 使用 **大语言模型(LLM)** 技能
- 节点 `step_gen_loop` 的子图中使用 **大语言模型(LLM)** + **图片生成(Image Generation)** 技能
- 节点 `cultural_merchandise` 使用 **大语言模型(LLM)** + **图片生成(Image Generation)** 技能
- 节点 `xiaohongshu` 使用 **大语言模型(LLM)** 技能
- 节点 `summary` 使用 **文档生成(Document Generation)** + **大语言模型(LLM翻译)** 技能

## 模型配置文件
| 配置文件 | 对应节点 | 温度 | 用途 |
|---------|---------|------|------|
| `config/create_design_cfg.json` | create | 0.8 | 文化创新设计生成(1张图) |
| `config/process_breakdown_cfg.json` | process_breakdown | 0.1 | 工艺拆解（精确模式） |
| `config/step_instruction_cfg.json` | step_gen_loop子图 | 0.3 | 步骤说明生成 |
| `config/cultural_merchandise_cfg.json` | cultural_merchandise | 0.7 | 文化周边设计图提示词生成 |
| `config/xiaohongshu_cfg.json` | xiaohongshu | 0.7 | 小红书文案创作 |
| `config/video_script_cfg.json` | video_script | 0.7 | 文化传播视频脚本分镜(10秒1场景) |
| `config/summary_cfg.json` | summary | 0.3 | 手册内容生成 |
| `config/translate_cfg.json` | summary(翻译) | 0.3 | 英文手册内容翻译(中文→纯英文) |

## 项目文档
| 文档 | 文件位置 | 说明 |
|------|---------|------|
| README.md | `README.md` | 项目总览（技术架构、开发框架、开发流程，面向外行） |
| 使用手册 | `docs/使用手册.md` | 功能介绍、操作步骤、输出说明、常见问题 |
| 安装手册 | `docs/安装手册.md` | 环境要求、安装步骤、配置说明、部署方式 |
| 开发记录 | `docs/开发记录.md` | 架构演进、关键决策、踩坑记录、优化历程 |
