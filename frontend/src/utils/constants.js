// 用户角色
export const USER_ROLES = {
  ADMIN: 'admin',
  TEACHER: 'teacher',
  STUDENT: 'student'
}

// 学段
export const GRADE_LEVELS = {
  PRIMARY: 'primary',
  MIDDLE: 'middle',
  HIGH: 'high'
}

export const GRADE_LEVEL_LABELS = {
  [GRADE_LEVELS.PRIMARY]: '小学',
  [GRADE_LEVELS.MIDDLE]: '初中',
  [GRADE_LEVELS.HIGH]: '高中'
}

// 题型
export const QUESTION_TYPES = {
  CHOICE: 'choice',
  FILL_BLANK: 'fill_blank',
  SHORT_ANSWER: 'short_answer'
}

export const QUESTION_TYPE_LABELS = {
  [QUESTION_TYPES.CHOICE]: '选择题',
  [QUESTION_TYPES.FILL_BLANK]: '填空题',
  [QUESTION_TYPES.SHORT_ANSWER]: '简答题'
}

// 教学材料类型
export const MATERIAL_TYPES = {
  APPRECIATION: 'appreciation',
  IMAGERY_ANALYSIS: 'imagery_analysis',
  BACKGROUND: 'background',
  ARTISTIC_TECHNIQUE: 'artistic_technique',
  THEME: 'theme'
}

export const MATERIAL_TYPE_LABELS = {
  appreciation: '诗歌鉴赏',
  imagery_analysis: '意象分析',
  writing_background: '写作背景',
  artistic_techniques: '艺术手法',
  theme_analysis: '主题思想'
}

// AI服务提供商
export const AI_PROVIDERS = {
  MODELSCOPE: 'modelscope',
  ZHIPU: 'zhipu',
  OPENAI: 'openai'
}

export const AI_PROVIDER_LABELS = {
  [AI_PROVIDERS.MODELSCOPE]: '魔搭 ModelScope',
  [AI_PROVIDERS.ZHIPU]: '智谱 Zhipu',
  [AI_PROVIDERS.OPENAI]: 'OpenAI',
  // 直接键访问支持
  modelscope: '魔搭 ModelScope',
  zhipu: '智谱 Zhipu',
  openai: 'OpenAI'
}

// AI功能类型
export const AI_FUNCTION_TYPES = {
  TEXT_GENERATION: 'text_generation',
  IMAGE_GENERATION: 'image_generation'
}

export const AI_FUNCTION_TYPE_LABELS = {
  [AI_FUNCTION_TYPES.TEXT_GENERATION]: '文本生成',
  [AI_FUNCTION_TYPES.IMAGE_GENERATION]: '图像生成'
}

// 任务状态
export const TASK_STATUS = {
  PENDING: 'pending',
  PROGRESS: 'progress',
  COMPLETED: 'completed',
  FAILED: 'failed'
}

export const TASK_STATUS_LABELS = {
  [TASK_STATUS.PENDING]: '待处理',
  [TASK_STATUS.PROGRESS]: '执行中',
  [TASK_STATUS.COMPLETED]: '已完成',
  [TASK_STATUS.FAILED]: '失败'
}

// 班级成员状态
export const MEMBERSHIP_STATUS = {
  PENDING: 'pending',
  APPROVED: 'approved',
  REJECTED: 'rejected'
}

export const MEMBERSHIP_STATUS_LABELS = {
  [MEMBERSHIP_STATUS.PENDING]: '待审核',
  [MEMBERSHIP_STATUS.APPROVED]: '已通过',
  [MEMBERSHIP_STATUS.REJECTED]: '已拒绝'
}

// 图像生成类型
export const IMAGE_GENERATION_TYPES = {
  TEACHER_TEACHING: 'teacher_teaching',
  STUDENT_CREATIVE: 'student_creative',
  KNOWLEDGE_FUSION: 'knowledge_fusion'
}

export const IMAGE_GENERATION_TYPE_LABELS = {
  [IMAGE_GENERATION_TYPES.TEACHER_TEACHING]: '教学用图',
  [IMAGE_GENERATION_TYPES.STUDENT_CREATIVE]: '创意图像',
  [IMAGE_GENERATION_TYPES.KNOWLEDGE_FUSION]: '知识融合'
}

// 图像艺术风格
export const IMAGE_STYLES = {
  INK_WASH: 'ink_wash',
  GONGBI: 'gongbi',
  OIL_PAINTING: 'oil_painting',
  MODERN_ILLUSTRATION: 'modern_illustration',
  WATERCOLOR: 'watercolor'
}

export const IMAGE_STYLE_LABELS = {
  [IMAGE_STYLES.INK_WASH]: '水墨画',
  [IMAGE_STYLES.GONGBI]: '工笔画',
  [IMAGE_STYLES.OIL_PAINTING]: '油画',
  [IMAGE_STYLES.MODERN_ILLUSTRATION]: '现代插画',
  [IMAGE_STYLES.WATERCOLOR]: '水彩画'
}

// 图像尺寸
export const IMAGE_SIZES = {
  SQUARE: '1024x1024',
  LANDSCAPE: '1792x1024',
  PORTRAIT: '1024x1792'
}

export const IMAGE_SIZE_LABELS = {
  [IMAGE_SIZES.SQUARE]: '方形 (1:1)',
  [IMAGE_SIZES.LANDSCAPE]: '横向 (16:9)',
  [IMAGE_SIZES.PORTRAIT]: '纵向 (9:16)'
}

// 图像质量
export const IMAGE_QUALITIES = {
  STANDARD: 'standard',
  HD: 'hd'
}

export const IMAGE_QUALITY_LABELS = {
  [IMAGE_QUALITIES.STANDARD]: '标准',
  [IMAGE_QUALITIES.HD]: '高清'
}

// 知识点类型
export const KNOWLEDGE_POINT_TYPES = {
  IMAGERY: 'imagery',
  EMOTION: 'emotion',
  BACKGROUND: 'background',
  TECHNIQUE: 'technique',
  THEME: 'theme'
}

export const KNOWLEDGE_POINT_TYPE_LABELS = {
  [KNOWLEDGE_POINT_TYPES.IMAGERY]: '意象',
  [KNOWLEDGE_POINT_TYPES.EMOTION]: '情感',
  [KNOWLEDGE_POINT_TYPES.BACKGROUND]: '背景',
  [KNOWLEDGE_POINT_TYPES.TECHNIQUE]: '手法',
  [KNOWLEDGE_POINT_TYPES.THEME]: '主题'
}
