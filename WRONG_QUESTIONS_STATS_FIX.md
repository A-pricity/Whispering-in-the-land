# 错题本统计数量修复

## 问题描述

错题本顶部的统计数量（总错题数、已掌握、待掌握）与下面列表中显示的标记情况不符合。

具体表现：
1. 当用户筛选特定条件（如诗词、题型）时，顶部统计显示的是全局数据，而不是筛选后的数据
2. 当用户筛选"已掌握"或"待掌握"状态时，统计数字不正确

## 问题原因

后端API在计算 `mastered_count`（已掌握数量）时，没有正确处理筛选条件：

1. 当用户筛选 `is_mastered=false`（只看待掌握的题目）时，后端仍然计算所有已掌握题目的数量，导致统计不一致
2. `mastered_count` 的计算逻辑不够清晰，容易产生混淆

## 修复方案

### 后端修复

修改文件：`backend/routers/wrong_questions_router.py`

修复逻辑：

1. **当用户筛选了掌握状态时**：
   - 筛选"已掌握"（`is_mastered=true`）：所有显示的题目都是已掌握的，所以 `mastered_count = total`
   - 筛选"未掌握"（`is_mastered=false`）：所有显示的题目都是未掌握的，所以 `mastered_count = 0`

2. **当用户没有筛选掌握状态时**：
   - 在当前筛选条件（诗词、题型、时间范围）下，计算已掌握的题目数量
   - 这样可以确保统计数字与列表内容一致

### 修复后的代码逻辑

```python
# 计算已掌握数量
if is_mastered is not None:
    # 如果用户筛选了掌握状态
    mastered_count = total if is_mastered else 0
else:
    # 如果没有筛选掌握状态，需要在当前筛选条件下计算已掌握的数量
    mastered_query = db.query(WrongQuestion).join(Exercise).filter(
        WrongQuestion.user_id == current_user.id,
        WrongQuestion.is_mastered == True
    )
    
    # 应用相同的筛选条件（诗词、题型、时间范围）
    if poetry_id:
        mastered_query = mastered_query.filter(Exercise.poetry_id == poetry_id)
    if question_type:
        mastered_query = mastered_query.filter(Exercise.question_type == question_type)
    if start_date:
        mastered_query = mastered_query.filter(WrongQuestion.created_at >= start_date)
    if end_date:
        mastered_query = mastered_query.filter(WrongQuestion.created_at <= end_date)
    
    mastered_count = mastered_query.count()
```

## 测试场景

### 场景1：无筛选条件
- 总错题数：显示所有错题
- 已掌握：显示所有已掌握的错题
- 待掌握：总错题数 - 已掌握

### 场景2：筛选特定诗词
- 总错题数：该诗词的所有错题
- 已掌握：该诗词的已掌握错题
- 待掌握：该诗词的待掌握错题

### 场景3：筛选特定题型
- 总错题数：该题型的所有错题
- 已掌握：该题型的已掌握错题
- 待掌握：该题型的待掌握错题

### 场景4：筛选"已掌握"状态
- 总错题数：所有已掌握的错题
- 已掌握：等于总错题数
- 待掌握：0

### 场景5：筛选"待掌握"状态
- 总错题数：所有待掌握的错题
- 已掌握：0
- 待掌握：等于总错题数

### 场景6：组合筛选（如：特定诗词 + 已掌握）
- 总错题数：该诗词的已掌握错题
- 已掌握：等于总错题数
- 待掌握：0

## 验证方法

1. 启动后端服务
2. 访问错题本页面
3. 测试各种筛选条件组合
4. 验证顶部统计数字与列表中的标记情况一致

## 注意事项

1. 前端代码无需修改，因为它直接使用后端返回的 `mastered_count`
2. 修复后，统计数字会实时反映当前筛选条件下的数据
3. 当用户标记/取消标记题目后，会自动刷新数据并更新统计

## 相关文件

- `backend/routers/wrong_questions_router.py` - 错题本路由（已修复）
- `frontend/src/views/quiz/WrongQuestions.vue` - 错题本前端页面（无需修改）
