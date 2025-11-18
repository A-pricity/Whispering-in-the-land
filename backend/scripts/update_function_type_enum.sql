-- 更新FunctionType枚举类型，添加语音合成和语音识别支持
-- 执行方法: psql -U postgres -d poetry_platform -f update_function_type_enum.sql

-- 添加新的枚举值
ALTER TYPE functiontype ADD VALUE IF NOT EXISTS 'speech_synthesis';
ALTER TYPE functiontype ADD VALUE IF NOT EXISTS 'speech_recognition';

-- 验证更新
SELECT enumlabel FROM pg_enum WHERE enumtypid = 'functiontype'::regtype ORDER BY enumsortorder;
