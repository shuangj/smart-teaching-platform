-- 考研数学题库 SQLite 数据库
-- 使用方法: sqlite3 exam_questions.db < init_db.sql

CREATE TABLE IF NOT EXISTS exam_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,                    -- 考试年份
    exam_type TEXT NOT NULL,                  -- 试卷类型: 数学一/数学二/数学三
    question_type TEXT NOT NULL,               -- 题型: 选择题/填空题/解答题
    category TEXT NOT NULL,                    -- 知识分类: 极限/导数/微分方程等
    knowledge_point TEXT,                      -- 具体知识点
    content TEXT NOT NULL,                     -- 题目内容
    answer TEXT,                              -- 答案
    analysis TEXT,                             -- 解析
    difficulty INTEGER DEFAULT 2,               -- 难度等级 1-4
    score INTEGER DEFAULT 10,                 -- 分值
    source TEXT,                               -- 来源描述
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引加速查询
CREATE INDEX IF NOT EXISTS idx_category ON exam_questions(category);
CREATE INDEX IF NOT EXISTS idx_year ON exam_questions(year);
CREATE INDEX IF NOT EXISTS idx_exam_type ON exam_questions(exam_type);
CREATE INDEX IF NOT EXISTS idx_knowledge_point ON exam_questions(knowledge_point);

-- 知识分类表（用于关联知识点）
CREATE TABLE IF NOT EXISTS knowledge_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,                 -- 分类名称
    alias TEXT,                                -- 别名（用于模糊匹配）
    related_exam_category TEXT,                -- 关联的真题分类
    description TEXT
);

-- 知识点-真题关联表
CREATE TABLE IF NOT EXISTS question_knowledge_mapping (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL,
    knowledge_name TEXT NOT NULL,
    FOREIGN KEY (question_id) REFERENCES exam_questions(id)
);

-- 视图：方便按知识分类查询
CREATE VIEW IF NOT EXISTS v_exam_by_category AS
SELECT 
    q.*,
    GROUP_CONCAT(m.knowledge_name) as related_knowledge
FROM exam_questions q
LEFT JOIN question_knowledge_mapping m ON q.id = m.question_id
GROUP BY q.id;
