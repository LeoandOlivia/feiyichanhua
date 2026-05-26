"""
非遗"创·造·营"数智教学工作流状态定义
优化版：3分支并行架构，输出中英文产品文化宣传手册(PDF)
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from utils.file.file import File


# ============ 图输入输出定义 ============

class GraphInput(BaseModel):
    """工作流输入参数 - 固定为咸宁桂花主题"""
    design_concept: str = Field(
        default="请结合咸宁桂花特色和中国桂花文化，根据年轻人的潮流和喜好设计",
        description="设计理念，固定为咸宁桂花主题"
    )


class GraphOutput(BaseModel):
    """工作流输出参数"""
    design_images: List[str] = Field(
        default_factory=list,
        description="缠花产品设计图URL列表"
    )
    design_copy: str = Field(
        default="",
        description="设计文案"
    )
    cultural_images: List[str] = Field(
        default_factory=list,
        description="文化周边设计图URL列表"
    )
    process_steps: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="工艺步骤列表（含步骤描述和生图提示词）"
    )
    step_details: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="每个步骤的详细说明（含工具、技巧、注意事项）"
    )
    step_images: List[str] = Field(
        default_factory=list,
        description="步骤示意图URL列表"
    )
    xiaohongshu_copy: str = Field(
        default="",
        description="小红书文案"
    )
    video_script: str = Field(
        default="",
        description="文化宣传视频脚本"
    )
    video_storyboard: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="视频分镜列表"
    )
    english_video_url: str = Field(
        default="",
        description="英文文化宣传视频URL（含字幕+配音）"
    )
    chinese_handbook_url: str = Field(
        default="",
        description="中文产品文化宣传手册PDF下载URL"
    )
    english_handbook_url: str = Field(
        default="",
        description="英文产品文化宣传手册PDF下载URL"
    )


# ============ 全局状态定义 ============

class GlobalState(BaseModel):
    """全局状态，存储工作流执行过程中的所有数据"""
    # 输入
    design_concept: str = Field(
        default="请结合咸宁桂花特色和中国桂花文化，根据年轻人的潮流和喜好设计",
        description="设计理念（固定咸宁桂花主题）"
    )
    # 知识检索
    local_knowledge_result: str = Field(default="", description="本地知识库检索结果")
    web_search_result: str = Field(default="", description="在线搜索结果")
    # 文化创新（仅1张设计图+文案）
    design_images: List[str] = Field(default_factory=list, description="缠花设计图URL列表")
    design_copy: str = Field(default="", description="设计文案")
    # 文化周边（分支3生成）
    cultural_images: List[str] = Field(default_factory=list, description="文化周边设计图URL列表")
    # 工艺拆解
    process_steps: List[Dict[str, Any]] = Field(default_factory=list, description="工艺步骤（含描述和生图提示词）")
    # 步骤生成
    step_details: List[Dict[str, Any]] = Field(default_factory=list, description="步骤详细说明")
    step_images: List[str] = Field(default_factory=list, description="步骤示意图URL列表")
    # 小红书
    xiaohongshu_copy: str = Field(default="", description="小红书文案")
    # 视频脚本
    video_script: str = Field(default="", description="文化宣传视频脚本")
    video_storyboard: List[Dict[str, Any]] = Field(default_factory=list, description="视频分镜")
    # 视频制作
    english_video_url: str = Field(default="", description="英文文化宣传视频URL")
    # 手册
    chinese_handbook_url: str = Field(default="", description="中文产品文化宣传手册PDF下载URL")
    english_handbook_url: str = Field(default="", description="英文产品文化宣传手册PDF下载URL")


# ============ 节点输入输出定义 ============

# 1. 本地知识库检索节点
class LocalKnowledgeInput(BaseModel):
    design_concept: str = Field(default="请结合咸宁桂花特色和中国桂花文化，根据年轻人的潮流和喜好设计", description="设计理念")


class LocalKnowledgeOutput(BaseModel):
    local_knowledge_result: str = Field(..., description="本地知识库检索结果")


# 2. 在线搜索节点
class WebSearchInput(BaseModel):
    design_concept: str = Field(default="请结合咸宁桂花特色和中国桂花文化，根据年轻人的潮流和喜好设计", description="设计理念")


class WebSearchOutput(BaseModel):
    web_search_result: str = Field(..., description="在线搜索结果")


# 3. 文化创新节点（仅生成1张设计图+文案）
class CreateInput(BaseModel):
    design_concept: str = Field(default="请结合咸宁桂花特色和中国桂花文化，根据年轻人的潮流和喜好设计", description="设计理念")
    local_knowledge_result: str = Field(default="", description="本地知识库检索结果")
    web_search_result: str = Field(default="", description="在线搜索结果")


class CreateOutput(BaseModel):
    design_images: List[str] = Field(default_factory=list, description="缠花设计图URL列表（1张）")
    design_copy: str = Field(default="", description="设计文案")


# 4. 工艺拆解节点
class ProcessBreakdownInput(BaseModel):
    design_copy: str = Field(..., description="设计文案")
    design_images: List[str] = Field(default_factory=list, description="设计图URL列表")
    local_knowledge_result: str = Field(default="", description="本地知识库检索结果")


class ProcessBreakdownOutput(BaseModel):
    process_steps: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="工艺步骤列表（每项含step_name、description、image_prompt字段）"
    )


# 5. 步骤循环生成节点
class StepGenLoopInput(BaseModel):
    process_steps: List[Dict[str, Any]] = Field(..., description="工艺步骤列表")


class StepGenLoopOutput(BaseModel):
    step_details: List[Dict[str, Any]] = Field(default_factory=list, description="步骤详细说明列表")
    step_images: List[str] = Field(default_factory=list, description="步骤示意图URL列表")


# 6. 文化周边生成节点（新增）
class CulturalMerchandiseInput(BaseModel):
    design_copy: str = Field(..., description="设计文案")
    design_images: List[str] = Field(default_factory=list, description="设计图URL列表")


class CulturalMerchandiseOutput(BaseModel):
    cultural_images: List[str] = Field(default_factory=list, description="文化周边设计图URL列表")


# 7. 小红书文案节点（不再依赖step_details）
class XiaohongshuInput(BaseModel):
    design_copy: str = Field(..., description="设计文案")
    design_images: List[str] = Field(default_factory=list, description="设计图URL列表")
    cultural_images: List[str] = Field(default_factory=list, description="文化周边设计图URL列表")


class XiaohongshuOutput(BaseModel):
    xiaohongshu_copy: str = Field(..., description="小红书文案")


# 8. 视频脚本分镜节点
class VideoScriptInput(BaseModel):
    design_copy: str = Field(..., description="设计文案")
    design_images: List[str] = Field(default_factory=list, description="设计图URL列表")


class VideoScriptOutput(BaseModel):
    video_script: str = Field(..., description="文化宣传视频脚本")
    video_storyboard: List[Dict[str, Any]] = Field(default_factory=list, description="视频分镜列表")


# 9. 视频制作节点
class VideoProductionInput(BaseModel):
    video_script: str = Field(..., description="文化宣传视频脚本")
    video_storyboard: List[Dict[str, Any]] = Field(default_factory=list, description="视频分镜")
    design_images: List[str] = Field(default_factory=list, description="设计图URL列表")


class VideoProductionOutput(BaseModel):
    english_video_url: str = Field(default="", description="英文文化宣传视频URL（含字幕+配音）")


# 10. 方案总结节点（生成中英文手册PDF）
class SummaryInput(BaseModel):
    design_copy: str = Field(..., description="设计文案")
    design_images: List[str] = Field(default_factory=list, description="产品设计图")
    cultural_images: List[str] = Field(default_factory=list, description="文化周边设计图")
    process_steps: List[Dict[str, Any]] = Field(default_factory=list, description="工艺步骤")
    step_details: List[Dict[str, Any]] = Field(default_factory=list, description="步骤详情")
    step_images: List[str] = Field(default_factory=list, description="步骤图")
    xiaohongshu_copy: str = Field(default="", description="小红书文案")
    english_video_url: str = Field(default="", description="英文视频URL")


class SummaryOutput(BaseModel):
    chinese_handbook_url: str = Field(..., description="中文产品文化宣传手册PDF下载URL")
    english_handbook_url: str = Field(..., description="英文产品文化宣传手册PDF下载URL")


# ============ 子图：步骤循环 ============

class StepLoopState(BaseModel):
    """步骤循环子图全局状态"""
    step_info: Dict[str, Any] = Field(default_factory=dict, description="当前步骤信息")
    step_instruction: str = Field(default="", description="步骤详细说明JSON")
    step_image_url: str = Field(default="", description="步骤示意图URL")


class StepLoopInput(BaseModel):
    """步骤循环子图输入"""
    step_info: Dict[str, Any] = Field(..., description="当前步骤信息")


class StepLoopOutput(BaseModel):
    """步骤循环子图输出"""
    step_instruction: str = Field(default="", description="步骤详细说明JSON")
    step_image_url: str = Field(default="", description="步骤示意图URL")


class StepInstructionInput(BaseModel):
    """步骤说明生成节点输入"""
    step_info: Dict[str, Any] = Field(..., description="当前步骤信息")


class StepInstructionOutput(BaseModel):
    """步骤说明生成节点输出"""
    step_instruction: str = Field(..., description="步骤详细说明JSON")


class StepImageInput(BaseModel):
    """步骤示意图生成节点输入"""
    step_info: Dict[str, Any] = Field(default_factory=dict, description="步骤信息")
    step_instruction: str = Field(default="", description="步骤说明JSON")


class StepImageOutput(BaseModel):
    """步骤示意图生成节点输出"""
    step_image_url: str = Field(default="", description="步骤示意图URL")
