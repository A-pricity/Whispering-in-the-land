-- 检查错题本数据的 SQL 查询

-- 1. 检查是否有 is_mastered 为 NULL 的记录
SELECT COUNT(*) as null_count
FROM wrong_questions
WHERE is_mastered IS NULL;

-- 2. 统计各种状态的数量
SELECT 
    is_mastered,
    COUNT(*) as count
FROM wrong_questions
GROUP BY is_mastered;

-- 3. 检查特定用户的错题统计（替换 'USER_ID' 为实际的用户ID）
SELECT 
    COUNT(*) as total,
    SUM(CASE WHEN is_mastered = true THEN 1 ELSE 0 END) as mastered,
    SUM(CASE WHEN is_mastered = false THEN 1 ELSE 0 END) as not_mastered,
    SUM(CASE WHEN is_mastered IS NULL THEN 1 ELSE 0 END) as null_mastered
FROM wrong_questions
WHERE user_id = 'USER_ID';

-- 4. 检查是否有 question_id 指向不存在的 Exercise
SELECT COUNT(*) as orphan_count
FROM wrong_questions wq
LEFT JOIN exercises e ON wq.question_id = e.id
WHERE e.id IS NULL;

-- 5. 详细查看前10条错题记录
SELECT 
    wq.id,
    wq.user_id,
    wq.question_id,
    wq.is_mastered,
    wq.wrong_count,
    e.question_text,
    e.question_type
FROM wrong_questions wq
LEFT JOIN exercises e ON wq.question_id = e.id
LIMIT 10;
