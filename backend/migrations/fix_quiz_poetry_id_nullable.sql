-- 修改 quizzes 表的 poetry_id 字段，允许为 NULL
-- 这样综合测验就可以不指定单一诗词

ALTER TABLE quizzes 
ALTER COLUMN poetry_id DROP NOT NULL;

-- 添加注释说明
COMMENT ON COLUMN quizzes.poetry_id IS '关联的诗词ID（单首诗词测验必填，综合测验可为空）';
