# 需求文档 - 诗词里的山河古诗文AI教辅备课平台

## 简介

本项目是一个面向古诗文教师的AI辅助备课与教学平台，旨在通过AI技术减轻教师备课负担，提供个性化教学支持，并通过在线测验和错题本功能帮助教师掌握学生学习情况。平台采用前后端分离架构，使用FastAPI作为后端框架，Vue.js作为前端框架，PostgreSQL作为数据库，Celery处理异步AI任务。

## 术语表

- **Platform**: 诗词里的山河古诗文AI教辅备课平台
- **Teacher**: 使用平台进行备课和教学管理的教师用户，拥有创建班级、管理学生、生成教学资源的权限
- **Student**: 使用平台进行学习和练习的学生用户，可以加入班级、完成练习、查看错题本
- **Admin**: 拥有用户管理和系统配置权限的管理员用户
- **Class**: 教师创建的教学班级，用于组织和管理学生
- **Class_Code**: 班级唯一邀请码，学生通过此码申请加入班级
- **Syllabus**: 教师上传的教学大纲文档
- **Poetry**: 从教学大纲中提取或手动添加的古诗词
- **Teaching_Material**: AI生成的教学材料（如诗歌鉴赏、意象分析等）
- **Exercise**: AI生成的练习题
- **Quiz**: 在线测验
- **Answer_Record**: 学生的答题记录，包含答案、得分和时间
- **Wrong_Question_Book**: 用户的错题本，自动收集错题及AI解析
- **Achievement**: 用户解锁的成就
- **API_Key**: 用户管理的AI服务API密钥，支持多服务商（魔搭、智谱、OpenAI等）和多功能类型（文本生成、图像生成等）
- **Service_Provider**: AI服务提供商，如魔搭（ModelScope）、智谱（Zhipu）、OpenAI等
- **Function_Type**: AI功能类型，如文本生成、图像生成、语音合成等
- **Celery_Task**: 后台异步执行的AI任务
- **WebSocket**: 用于实时推送任务状态的通信协议

## 需求

### 需求 1: 用户注册与认证

**用户故事:** 作为一名用户（教师或学生），我希望能够注册账户并安全登录平台，以便使用平台的各项功能。

#### 验收标准

1. WHEN 用户提交有效的注册信息（用户名、邮箱、密码、角色），THEN THE Platform SHALL 创建新用户账户并分配对应角色
2. WHEN 用户提交已存在的用户名或邮箱，THEN THE Platform SHALL 拒绝注册并返回明确的错误提示
3. WHEN 用户使用正确的用户名和密码登录，THEN THE Platform SHALL 生成JWT令牌并返回用户信息和角色
4. WHEN 用户使用错误的凭证登录，THEN THE Platform SHALL 拒绝登录并返回认证失败消息
5. WHEN 用户携带有效的JWT令牌访问受保护的API端点，THEN THE Platform SHALL 验证令牌和角色权限并允许访问

### 需求 2: 个人信息管理

**用户故事:** 作为一名用户，我希望能够管理我的个人信息，以便保持账户信息的准确性和安全性。

#### 验收标准

1. WHEN 用户访问个人中心，THEN THE Platform SHALL 显示用户的当前个人信息（用户名、邮箱、头像等）
2. WHEN 用户提交新密码并通过旧密码验证，THEN THE Platform SHALL 更新用户密码并返回成功消息
3. WHEN 用户上传头像图片文件，THEN THE Platform SHALL 存储图片并更新用户头像URL
4. WHEN 用户修改个人信息（如邮箱），THEN THE Platform SHALL 验证新信息的有效性并更新数据库

### 需求 3: 多AI服务密钥管理

**用户故事:** 作为一名教师，我希望能够为不同的AI功能配置不同服务商的API密钥，以便在效果、成本和稳定性之间取得最优平衡。

#### 验收标准

1. WHEN 用户添加新的API密钥时指定服务商类型（如魔搭、智谱、OpenAI）和功能类型（如文本生成、图像生成），THEN THE Platform SHALL 验证密钥格式并存储加密后的密钥
2. WHEN 用户为特定功能类型激活某个服务商的密钥，THEN THE Platform SHALL 将该密钥设置为该功能类型的当前使用密钥
3. WHEN 用户删除API密钥，THEN THE Platform SHALL 从数据库中移除该密钥并检查是否有功能依赖该密钥
4. WHEN 用户查看API密钥列表，THEN THE Platform SHALL 按服务商和功能类型分组显示密钥的部分信息（脱敏）和状态
5. WHEN 系统执行特定AI任务时，THEN THE Platform SHALL 根据任务类型自动选择用户为该功能配置的激活密钥

### 需求 4: 角色与权限管理

**用户故事:** 作为管理员，我希望能够管理用户角色和权限，以便控制不同用户对系统功能的访问。

#### 验收标准

1. THE Platform SHALL 支持三种角色：管理员（admin）、教师（teacher）和学生（student）
2. WHEN 教师访问班级管理和教学资源生成功能，THEN THE Platform SHALL 允许访问
3. WHEN 学生尝试访问教师专属功能（如创建班级、生成教学材料），THEN THE Platform SHALL 拒绝访问并返回权限不足错误
4. WHEN 管理员修改用户角色，THEN THE Platform SHALL 更新用户角色并立即生效
5. THE Platform SHALL 在每个需要权限控制的API端点验证用户角色

### 需求 5: 班级创建与管理（教师端）

**用户故事:** 作为一名教师，我希望能够创建和管理自己的教学班级，以便组织学生并开展教学活动。

#### 验收标准

1. WHEN 教师创建新班级并提供班级名称和描述，THEN THE Platform SHALL 创建班级记录并生成唯一的班级邀请码
2. WHEN 教师查看班级列表，THEN THE Platform SHALL 显示该教师创建的所有班级及其学生数量
3. WHEN 教师查看班级详情，THEN THE Platform SHALL 显示班级信息、邀请码和班级内所有学生列表
4. WHEN 教师审核学生加入申请，THEN THE Platform SHALL 允许教师批准或拒绝申请
5. WHEN 教师将学生移出班级，THEN THE Platform SHALL 删除学生与班级的关联关系

### 需求 6: 班级加入（学生端）

**用户故事:** 作为一名学生，我希望能够通过班级码加入教师的班级，以便参与班级的学习活动。

#### 验收标准

1. WHEN 学生输入有效的班级邀请码，THEN THE Platform SHALL 验证邀请码并创建加入申请
2. WHEN 班级邀请码无效或不存在，THEN THE Platform SHALL 拒绝申请并返回错误提示
3. WHEN 学生已在该班级中，THEN THE Platform SHALL 拒绝重复加入并返回提示消息
4. WHEN 教师批准学生的加入申请，THEN THE Platform SHALL 建立学生与班级的关联关系
5. WHEN 学生查看已加入的班级列表，THEN THE Platform SHALL 显示所有已加入的班级信息

### 需求 7: 学生学情监控（教师端）

**用户故事:** 作为一名教师，我希望能够查看班级内学生的学习情况，以便了解学生的知识掌握程度并提供针对性指导。

#### 验收标准

1. WHEN 教师查看班级学生列表，THEN THE Platform SHALL 显示每个学生的基本信息和练习统计数据
2. WHEN 教师查看特定学生的详细学情，THEN THE Platform SHALL 显示该学生的所有答题记录、得分和错题详情
3. THE Platform SHALL 计算并显示班级的平均分、正确率等统计指标
4. THE Platform SHALL 支持按诗词、题型、时间范围等维度筛选学生的练习数据
5. WHEN 教师导出学情报告，THEN THE Platform SHALL 生成包含班级整体和个人数据的报告文件

### 需求 8: 教学大纲上传与解析

**用户故事:** 作为一名教师，我希望能够上传教学大纲文档，以便系统自动提取和分析其中的诗词内容。

#### 验收标准

1. THE Platform SHALL 支持上传`.docx`、`.pdf`、`.md`、`.txt`格式的教学大纲文件
2. WHEN 用户上传大纲文件，THEN THE Platform SHALL 验证文件格式和大小限制
3. WHEN 文件上传成功，THEN THE Platform SHALL 创建大纲记录并触发异步解析任务
4. WHEN 文件格式不支持或文件损坏，THEN THE Platform SHALL 拒绝上传并返回明确的错误消息
5. THE Platform SHALL 将上传的文件存储在安全的位置并记录文件路径

### 需求 9: 智能大纲内容生成

**用户故事:** 作为一名教师，我希望系统能够自动分析和优化我的教学大纲，并提取其中的诗词，以便快速构建教学资源库。

#### 验收标准

1. WHEN 大纲文件上传完成，THEN THE Platform SHALL 创建Celery异步任务进行大纲分析
2. WHILE 任务执行中，THE Platform SHALL 通过WebSocket向用户推送任务进度更新
3. WHEN 大纲分析完成，THEN THE Platform SHALL 提取诗词列表并存储到数据库
4. WHEN AI服务调用失败，THEN THE Platform SHALL 记录错误日志并更新任务状态为失败
5. WHEN 任务完成，THEN THE Platform SHALL 通知用户并提供查看结果的链接

### 需求 10: 大纲管理

**用户故事:** 作为一名教师，我希望能够查看和管理我创建的所有教学大纲，以便组织我的教学资源。

#### 验收标准

1. WHEN 用户访问大纲列表页面，THEN THE Platform SHALL 显示该用户创建的所有大纲
2. THE Platform SHALL 支持按创建时间、标题等维度对大纲进行排序
3. WHEN 用户删除大纲，THEN THE Platform SHALL 删除大纲记录及其关联的文件
4. WHEN 用户查看大纲详情，THEN THE Platform SHALL 显示大纲的完整信息和提取的诗词列表
5. THE Platform SHALL 确保用户只能访问和管理自己创建的大纲

### 需求 11: 诗词自动入库

**用户故事:** 作为一名教师，我希望从教学大纲中提取的诗词能够自动加入我的个人诗词库，以便后续使用。

#### 验收标准

1. WHEN 大纲分析任务提取到诗词，THEN THE Platform SHALL 将诗词信息存储到数据库
2. WHEN 诗词已存在于用户的诗词库中，THEN THE Platform SHALL 避免重复添加
3. WHEN 用户确认添加诗词，THEN THE Platform SHALL 将诗词与用户关联并标记为已确认
4. THE Platform SHALL 记录诗词的来源大纲信息
5. WHEN 诗词入库成功，THEN THE Platform SHALL 通知用户并更新诗词库统计数据

### 需求 12: 诗词手动管理

**用户故事:** 作为一名教师，我希望能够手动添加、编辑和删除诗词，以便完善我的个人诗词库。

#### 验收标准

1. WHEN 用户提交新诗词信息（标题、作者、内容、朝代等），THEN THE Platform SHALL 验证数据并创建诗词记录
2. WHEN 用户编辑诗词信息，THEN THE Platform SHALL 更新诗词记录并保留修改历史
3. WHEN 用户删除诗词，THEN THE Platform SHALL 删除诗词记录及其关联的教学材料和练习题
4. THE Platform SHALL 支持为诗词关联学段（小学、初中、高中）和教材版本
5. WHEN 用户查看诗词详情，THEN THE Platform SHALL 显示诗词的完整信息和关联的教学资源

### 需求 13: 诗词检索

**用户故事:** 作为一名教师，我希望能够快速检索诗词，以便找到符合特定条件的教学资源。

#### 验收标准

1. THE Platform SHALL 支持按诗词标题、作者、朝代进行模糊搜索
2. THE Platform SHALL 支持按学段和教材版本进行筛选
3. THE Platform SHALL 支持按用户维度筛选（仅查看自己的诗词）
4. WHEN 用户输入搜索条件，THEN THE Platform SHALL 返回匹配的诗词列表
5. THE Platform SHALL 支持分页显示搜索结果

### 需求 14: 教学材料生成

**用户故事:** 作为一名教师，我希望能够一键生成多种类型的教学材料，以便快速准备教学内容。

#### 验收标准

1. WHEN 用户选择诗词并指定材料类型（如诗歌鉴赏、意象分析），THEN THE Platform SHALL 创建异步生成任务
2. WHILE 任务执行中，THE Platform SHALL 通过WebSocket推送任务进度
3. WHEN AI生成完成，THEN THE Platform SHALL 存储生成的教学材料并关联到诗词
4. THE Platform SHALL 支持至少五种教学材料类型
5. WHEN 用户查看生成的材料，THEN THE Platform SHALL 显示完整的材料内容并支持导出

### 需求 15: 练习题生成

**用户故事:** 作为一名教师，我希望能够批量生成多种类型的练习题，以便为学生提供练习资源。

#### 验收标准

1. WHEN 用户选择诗词并指定题目类型和数量，THEN THE Platform SHALL 创建异步生成任务
2. THE Platform SHALL 支持生成选择题、填空题、简答题等多种题型
3. WHEN 题目生成完成，THEN THE Platform SHALL 存储题目及其答案和解析
4. WHEN 生成的题目数量不足用户要求，THEN THE Platform SHALL 记录实际生成数量并通知用户
5. THE Platform SHALL 确保生成的题目与诗词内容相关且具有教学价值

### 需求 16: 课程设计生成

**用户故事:** 作为一名教师，我希望AI能够根据我的输入自动生成完整的课程大纲，以便快速规划教学内容。

#### 验收标准

1. WHEN 用户输入年级、主题和自定义要求，THEN THE Platform SHALL 创建课程设计生成任务
2. WHEN AI生成课程大纲，THEN THE Platform SHALL 包含教学目标、教学内容、教学方法等要素
3. WHEN 生成完成，THEN THE Platform SHALL 存储课程设计并允许用户编辑
4. THE Platform SHALL 支持将课程设计导出为多种格式（PDF、Word）
5. WHEN 用户对生成结果不满意，THEN THE Platform SHALL 支持重新生成

### 需求 17: 组卷与在线答题

**用户故事:** 作为一名教师，我希望能够从题库中组卷并让学生在线答题，以便评估学生的学习效果。

#### 验收标准

1. WHEN 用户选择诗词和题目数量，THEN THE Platform SHALL 从题库中随机抽取题目组成测验
2. WHEN 学生开始测验，THEN THE Platform SHALL 记录测验开始时间并显示题目
3. THE Platform SHALL 支持单选题、多选题、填空题、简答题等多种题型
4. WHEN 学生提交答案，THEN THE Platform SHALL 记录答案和提交时间
5. THE Platform SHALL 限制测验时间并在超时后自动提交

### 需求 18: 智能批改与分析

**用户故事:** 作为一名教师，我希望系统能够自动批改测验并提供详细分析，以便了解学生的掌握情况。

#### 验收标准

1. WHEN 学生提交测验，THEN THE Platform SHALL 自动批改客观题（选择题、填空题）
2. WHEN 批改主观题（简答题），THEN THE Platform SHALL 调用AI服务进行智能评分
3. WHEN 批改完成，THEN THE Platform SHALL 计算总分并生成成绩报告
4. WHEN 学生答错题目，THEN THE Platform SHALL 调用AI生成错题解析
5. THE Platform SHALL 统计测验的正确率、平均分等数据

### 需求 19: 错题本

**用户故事:** 作为一名学生，我希望系统能够自动收集我的错题，以便我进行针对性复习。

#### 验收标准

1. WHEN 学生在测验中答错题目，THEN THE Platform SHALL 自动将错题添加到错题本
2. WHEN 学生访问错题本，THEN THE Platform SHALL 显示所有错题及其解析
3. THE Platform SHALL 支持按诗词、题型、时间等维度筛选错题
4. WHEN 学生标记错题为已掌握，THEN THE Platform SHALL 更新错题状态
5. THE Platform SHALL 支持从错题本中生成专项练习

### 需求 20: AI鼓励师

**用户故事:** 作为一名学生，我希望在完成测验后能够收到个性化的鼓励，以便保持学习动力。

#### 验收标准

1. WHEN 学生完成测验，THEN THE Platform SHALL 根据测验成绩调用AI生成鼓励语
2. WHEN AI生成鼓励语，THEN THE Platform SHALL 包含对学生表现的肯定和改进建议
3. THE Platform SHALL 调用AI生成与鼓励语匹配的配图
4. WHEN 生成完成，THEN THE Platform SHALL 在测验结果页面显示鼓励内容
5. THE Platform SHALL 确保鼓励语言积极正面且符合学生年龄特点

### 需求 21: 成就系统

**用户故事:** 作为一名用户，我希望在完成特定行为后能够解锁成就，以便增加使用平台的趣味性。

#### 验收标准

1. THE Platform SHALL 定义多种成就类型（如完成首次测验、生成100份材料等）
2. WHEN 用户完成触发成就的行为，THEN THE Platform SHALL 自动解锁对应成就
3. WHEN 成就解锁，THEN THE Platform SHALL 通知用户并显示成就详情
4. WHEN 用户查看成就列表，THEN THE Platform SHALL 显示已解锁和未解锁的成就
5. THE Platform SHALL 记录成就解锁时间和进度

### 需求 22: AI服务适配器与智能调度

**用户故事:** 作为平台开发者，我希望系统能够支持多种AI服务商的无缝集成和智能调度，以便为用户提供最优质的AI服务。

#### 验收标准

1. THE Platform SHALL 实现统一的AI服务适配器接口，支持不同服务商的标准化调用
2. WHEN 添加新的AI服务商，THEN THE Platform SHALL 仅需实现对应的适配器而无需修改核心业务逻辑
3. WHEN AI任务执行时，THE Platform SHALL 根据用户配置的密钥自动选择对应的服务商适配器
4. WHEN 某个服务商调用失败，THEN THE Platform SHALL 记录错误详情并支持用户切换到备用服务商
5. THE Platform SHALL 记录每次AI调用的服务商、耗时、Token消耗等指标用于成本分析

### 需求 23: 任务跟踪

**用户故事:** 作为一名用户，我希望能够实时了解AI任务的执行进度，以便掌握任务状态。

#### 验收标准

1. WHEN 用户触发AI任务，THEN THE Platform SHALL 创建任务记录并返回任务ID
2. WHILE 任务执行中，THE Platform SHALL 通过WebSocket推送任务状态更新
3. THE Platform SHALL 支持任务状态包括：待处理、执行中、已完成、失败
4. WHEN 用户查询任务状态，THEN THE Platform SHALL 返回任务的当前状态和进度百分比
5. WHEN 任务失败，THEN THE Platform SHALL 记录失败原因并通知用户

### 需求 24: 用户管理（管理员）

**用户故事:** 作为管理员，我希望能够管理所有用户，以便维护平台的正常运行。

#### 验收标准

1. WHEN 管理员访问用户管理页面，THEN THE Platform SHALL 显示所有用户列表
2. THE Platform SHALL 支持按用户名、邮箱、角色等条件搜索用户
3. WHEN 管理员修改用户角色，THEN THE Platform SHALL 更新用户角色并记录操作日志
4. WHEN 管理员重置用户密码，THEN THE Platform SHALL 生成新密码并通知用户
5. WHEN 管理员删除用户，THEN THE Platform SHALL 删除用户及其关联数据

### 需求 25: 成就管理（管理员）

**用户故事:** 作为管理员，我希望能够定义和管理系统中的所有成就，以便丰富平台的激励机制。

#### 验收标准

1. WHEN 管理员创建新成就，THEN THE Platform SHALL 验证成就信息并存储到数据库
2. THE Platform SHALL 支持为成就设置触发条件、图标、描述等属性
3. WHEN 管理员编辑成就，THEN THE Platform SHALL 更新成就信息并保留历史版本
4. WHEN 管理员删除成就，THEN THE Platform SHALL 删除成就记录但保留用户已解锁的记录
5. THE Platform SHALL 支持将成就分配给特定角色或用户群体

### 需求 26: 基础数据管理（管理员）

**用户故事:** 作为管理员，我希望能够维护学段和教材版本等基础数据，以便支持平台的正常运行。

#### 验收标准

1. THE Platform SHALL 支持管理学段数据（小学、初中、高中）
2. THE Platform SHALL 支持管理教材版本数据（人教版、北师大版等）
3. WHEN 管理员添加新的基础数据，THEN THE Platform SHALL 验证数据唯一性并存储
4. WHEN 管理员修改基础数据，THEN THE Platform SHALL 更新数据并同步到关联记录
5. WHEN 管理员删除基础数据，THEN THE Platform SHALL 检查是否有关联记录并提示确认
