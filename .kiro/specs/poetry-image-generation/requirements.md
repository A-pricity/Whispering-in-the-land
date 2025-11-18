# 需求文档 - 诗词意境图像生成功能

## 简介

本功能是诗词教学平台的核心特色功能，旨在通过AI图像生成技术将诗词的意境、知识点可视化，帮助教师和学生更直观地理解和感受古诗词的艺术魅力。系统支持教师生成教学用图、学生创作个性化意境图，并提供图像再生成和调整功能。

## 术语表

- **Platform**: 诗词里的山河古诗文AI教辅备课平台
- **Teacher**: 教师用户，可以为教学材料生成意境图像
- **Student**: 学生用户，可以根据自己的理解创作意境图像
- **Poetry**: 古诗词作品
- **Image_Generation_Task**: AI图像生成任务
- **Artistic_Image**: 生成的诗词意境图像
- **Image_Prompt**: 图像生成提示词，由诗词内容和用户需求自动构建
- **Regeneration_Request**: 图像重新生成请求，包含用户的调整指令
- **Image_History**: 图像生成历史记录，包含所有版本
- **Knowledge_Fusion**: 知识融合，将诗词的意象、情感、背景等知识点融入图像
- **User_Interpretation**: 用户（学生）对诗词的个人理解和创意
- **Adjustment_Instruction**: 用户对生成图像不满意时提供的调整指令
- **Image_Gallery**: 图像画廊，展示用户生成的所有意境图像
- **AI_Image_Service**: AI图像生成服务，支持多服务商（魔搭、智谱、OpenAI等）

## 需求

### 需求 1: 教师诗词意境图像生成

**用户故事:** 作为一名教师，我希望能够为选定的诗词生成意境图像，以便在教学中直观展示诗词的意境和氛围。

#### 验收标准

1. WHEN 教师选择诗词并点击"生成意境图"，THEN THE Platform SHALL 自动分析诗词内容并构建图像生成提示词
2. WHEN 提示词构建完成，THEN THE Platform SHALL 调用用户配置的AI图像生成服务创建异步任务
3. WHILE 图像生成任务执行中，THE Platform SHALL 通过WebSocket推送任务进度更新
4. WHEN 图像生成完成，THEN THE Platform SHALL 存储图像URL并关联到诗词和用户
5. WHEN 图像生成失败，THEN THE Platform SHALL 记录错误信息并允许用户重试

### 需求 2: 知识融合图像生成

**用户故事:** 作为一名教师，我希望生成的图像能够融合诗词的关键知识点（意象、情感、背景等），以便帮助学生理解诗词的深层含义。

#### 验收标准

1. WHEN 教师选择"知识融合模式"生成图像，THEN THE Platform SHALL 提取诗词的意象、情感、时代背景等知识点
2. WHEN 知识点提取完成，THEN THE Platform SHALL 将知识点融入图像生成提示词中
3. WHEN 图像生成完成，THEN THE Platform SHALL 在图像详情中标注融合的知识点
4. THE Platform SHALL 支持教师选择要融合的知识点类型（意象、情感、背景、艺术手法）
5. WHEN 教师查看生成的图像，THEN THE Platform SHALL 显示图像与知识点的对应关系

### 需求 3: 学生创意意境图像生成

**用户故事:** 作为一名学生，我希望能够根据自己对诗词的理解和想象生成个性化的意境图像，以便表达我的创意和感受。

#### 验收标准

1. WHEN 学生选择诗词并输入自己的理解描述，THEN THE Platform SHALL 将学生的理解融入图像生成提示词
2. WHEN 学生提交生成请求，THEN THE Platform SHALL 创建图像生成任务并推送进度
3. WHEN 图像生成完成，THEN THE Platform SHALL 保存图像并标记为学生创作
4. THE Platform SHALL 支持学生为图像添加创作说明和标题
5. WHEN 学生查看自己的创作，THEN THE Platform SHALL 显示创作时间、诗词来源和创作说明

### 需求 4: 图像再生成与调整

**用户故事:** 作为用户，我希望能够对生成的图像提出调整要求并重新生成，以便获得更符合期望的图像效果。

#### 验收标准

1. WHEN 用户对生成的图像不满意，THEN THE Platform SHALL 提供"重新生成"功能并允许输入调整指令
2. WHEN 用户输入调整指令（如"增加色彩饱和度"、"改变画面构图"），THEN THE Platform SHALL 将调整指令融入原提示词
3. WHEN 重新生成任务创建，THEN THE Platform SHALL 保留原图像作为历史版本
4. WHEN 新图像生成完成，THEN THE Platform SHALL 将新图像设置为当前版本并保持版本关联
5. THE Platform SHALL 支持用户查看同一诗词的所有图像生成历史版本

### 需求 5: 图像生成历史管理

**用户故事:** 作为用户，我希望能够查看和管理我生成的所有诗词意境图像，以便回顾和使用这些教学资源。

#### 验收标准

1. WHEN 用户访问图像画廊，THEN THE Platform SHALL 显示用户生成的所有意境图像
2. THE Platform SHALL 支持按诗词、生成时间、图像类型（教师/学生）筛选图像
3. WHEN 用户查看图像详情，THEN THE Platform SHALL 显示诗词信息、生成提示词、生成时间和版本历史
4. WHEN 用户删除图像，THEN THE Platform SHALL 删除图像文件和数据库记录
5. THE Platform SHALL 支持用户下载图像到本地

### 需求 6: 智能提示词构建

**用户故事:** 作为平台开发者，我希望系统能够智能构建高质量的图像生成提示词，以便生成符合诗词意境的优质图像。

#### 验收标准

1. WHEN 系统构建提示词，THEN THE Platform SHALL 分析诗词的朝代、意象、情感、场景等元素
2. WHEN 诗词包含特定意象（如"月"、"山"、"水"），THEN THE Platform SHALL 在提示词中强调这些视觉元素
3. WHEN 诗词表达特定情感（如"思乡"、"豪迈"），THEN THE Platform SHALL 在提示词中体现情感氛围
4. THE Platform SHALL 根据诗词朝代选择合适的艺术风格（如唐代工笔、宋代水墨）
5. WHEN 用户提供额外描述，THEN THE Platform SHALL 将用户描述与自动分析结果结合

### 需求 7: 多AI服务商图像生成支持

**用户故事:** 作为用户，我希望能够选择不同的AI图像生成服务商，以便在效果、成本和速度之间取得平衡。

#### 验收标准

1. THE Platform SHALL 支持魔搭（ModelScope）、智谱（CogView）、OpenAI（DALL-E）等图像生成服务
2. WHEN 用户配置图像生成API密钥，THEN THE Platform SHALL 验证密钥有效性并存储
3. WHEN 用户激活特定服务商的密钥，THEN THE Platform SHALL 使用该服务商进行图像生成
4. WHEN 图像生成任务执行，THEN THE Platform SHALL 根据用户配置自动选择对应的服务商适配器
5. WHEN 服务商调用失败，THEN THE Platform SHALL 记录错误并允许用户切换服务商重试

### 需求 8: 图像生成任务管理

**用户故事:** 作为用户，我希望能够实时了解图像生成任务的状态，以便掌握生成进度。

#### 验收标准

1. WHEN 用户提交图像生成请求，THEN THE Platform SHALL 创建任务记录并返回任务ID
2. WHILE 任务执行中，THE Platform SHALL 通过WebSocket推送任务状态（排队中、生成中、完成、失败）
3. WHEN 任务完成，THEN THE Platform SHALL 推送完成通知并提供图像预览链接
4. WHEN 任务失败，THEN THE Platform SHALL 推送失败通知并显示错误原因
5. THE Platform SHALL 支持用户查询任务历史和状态

### 需求 9: 图像质量与参数配置

**用户故事:** 作为用户，我希望能够配置图像生成参数（如尺寸、风格、质量），以便获得符合需求的图像。

#### 验收标准

1. THE Platform SHALL 支持用户选择图像尺寸（方形、横向、纵向）
2. THE Platform SHALL 支持用户选择艺术风格（水墨画、工笔画、油画、现代插画）
3. THE Platform SHALL 支持用户调整图像质量参数（标准、高清）
4. WHEN 用户选择参数，THEN THE Platform SHALL 将参数应用到图像生成提示词和API调用
5. THE Platform SHALL 为不同服务商提供合适的默认参数配置

### 需求 10: 图像展示与分享

**用户故事:** 作为教师，我希望能够在教学材料中展示生成的意境图像，并分享给学生，以便增强教学效果。

#### 验收标准

1. WHEN 教师生成意境图像，THEN THE Platform SHALL 自动关联图像到对应的教学材料
2. WHEN 教师查看教学材料，THEN THE Platform SHALL 在材料中嵌入显示相关的意境图像
3. THE Platform SHALL 支持教师将图像分享到班级（班级内学生可见）
4. WHEN 学生查看教师分享的图像，THEN THE Platform SHALL 显示图像和教师的说明
5. THE Platform SHALL 支持生成图像的公开链接用于外部分享

### 需求 11: 图像生成成本统计

**用户故事:** 作为用户，我希望能够查看图像生成的成本统计，以便控制AI服务的使用费用。

#### 验收标准

1. WHEN 图像生成完成，THEN THE Platform SHALL 记录生成耗时、服务商、图像尺寸等信息
2. THE Platform SHALL 统计用户的图像生成次数和总耗时
3. WHEN 用户查看统计数据，THEN THE Platform SHALL 按服务商、时间范围展示使用情况
4. THE Platform SHALL 支持管理员查看全平台的图像生成统计
5. THE Platform SHALL 在用户接近配额限制时发出提醒

### 需求 12: 图像内容安全审核

**用户故事:** 作为平台管理员，我希望系统能够对生成的图像进行内容安全审核，以便确保图像内容符合教育场景要求。

#### 验收标准

1. WHEN 图像生成完成，THEN THE Platform SHALL 对图像进行内容安全检查
2. WHEN 图像包含不适当内容，THEN THE Platform SHALL 拒绝保存并通知用户
3. THE Platform SHALL 记录被拒绝的图像生成请求用于审计
4. THE Platform SHALL 支持管理员查看和审核标记的图像
5. THE Platform SHALL 允许管理员配置内容安全策略（严格、标准、宽松）

### 需求 13: 图像元数据更新

**用户故事:** 作为用户，我希望能够更新已生成图像的元数据（如创作说明、知识点标签），以便更好地管理和使用这些图像。

#### 验收标准

1. WHEN 用户更新图像的创作说明，THEN THE Platform SHALL 保存更新并记录修改时间
2. WHEN 用户修改知识点标签，THEN THE Platform SHALL 验证标签格式并保存
3. WHEN 用户更改图像的分享状态，THEN THE Platform SHALL 更新可见性设置
4. THE Platform SHALL 只允许图像创建者更新图像元数据
5. WHEN 更新失败，THEN THE Platform SHALL 返回明确的错误信息

### 需求 14: 图像删除管理

**用户故事:** 作为用户，我希望能够删除不需要的图像，以便管理我的图像库。

#### 验收标准

1. WHEN 用户删除图像，THEN THE Platform SHALL 验证用户权限（只有创建者可删除）
2. WHEN 用户选择删除图像及其所有版本，THEN THE Platform SHALL 删除整个版本链
3. WHEN 用户只删除单个版本，THEN THE Platform SHALL 保留其他版本
4. THE Platform SHALL 支持批量删除多个图像
5. WHEN 删除操作完成，THEN THE Platform SHALL 返回删除的图像数量

### 需求 15: 图像微调优化

**用户故事:** 作为用户，我希望能够对生成的图像进行细微调整（如色彩、光影、细节），而不改变整体风格，以便获得更满意的效果。

#### 验收标准

1. THE Platform SHALL 支持五种微调类型（色彩、构图、细节、光影、氛围）
2. WHEN 用户选择微调类型并输入指令，THEN THE Platform SHALL 创建微调任务
3. WHEN 微调任务执行，THEN THE Platform SHALL 保持原图的整体风格和主要元素
4. THE Platform SHALL 支持用户调整微调强度（0-1范围）
5. WHEN 微调完成，THEN THE Platform SHALL 创建新版本并保持与原图的关联

### 需求 16: 图像局部重绘

**用户故事:** 作为用户，我希望能够对图像的特定区域进行重绘，以便修改局部不满意的内容。

#### 验收标准

1. THE Platform SHALL 提供画布工具让用户标记需要重绘的区域
2. WHEN 用户标记重绘区域并输入重绘指令，THEN THE Platform SHALL 创建局部重绘任务
3. WHEN 局部重绘执行，THEN THE Platform SHALL 只修改标记区域，保持其他区域不变
4. THE Platform SHALL 支持画笔、橡皮擦和矩形选区工具
5. WHEN 重绘完成，THEN THE Platform SHALL 创建新版本并记录遮罩信息

### 需求 17: 版本对比查看

**用户故事:** 作为用户，我希望能够对比查看不同版本的图像，以便选择最满意的版本。

#### 验收标准

1. WHEN 用户查看版本历史，THEN THE Platform SHALL 显示所有版本的缩略图和信息
2. THE Platform SHALL 支持用户选择任意两个版本进行并排对比
3. WHEN 对比版本时，THEN THE Platform SHALL 显示版本间的差异信息（调整类型、指令等）
4. THE Platform SHALL 支持用户恢复到任意历史版本
5. WHEN 恢复版本，THEN THE Platform SHALL 将选定版本设置为当前版本

### 需求 18: 智能意境分析

**用户故事:** 作为平台开发者，我希望系统能够使用AI深度分析诗词意境，以便生成更准确、更有艺术感的图像提示词。

#### 验收标准

1. WHEN 用户配置了文本生成AI服务，THEN THE Platform SHALL 使用AI分析诗词意境
2. WHEN AI分析诗词，THEN THE Platform SHALL 提取意象、情感、场景、色彩等结构化信息
3. WHEN AI服务不可用或分析失败，THEN THE Platform SHALL 自动降级到规则引擎分析
4. THE Platform SHALL 缓存相同诗词的分析结果以提高性能
5. WHEN 分析完成，THEN THE Platform SHALL 基于分析结果生成优化的图像提示词

