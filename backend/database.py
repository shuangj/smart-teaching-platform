"""
数据库连接模块
支持 MySQL 和 SQLite（备选）
用于存储用户数据、错题记录、学习行为等
"""
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

# 数据库配置 - 优先使用 MySQL，如果失败则使用 SQLite
USE_SQLITE = os.getenv("USE_SQLITE", "true").lower() == "true"

if USE_SQLITE:
    # 使用 SQLite（无需安装数据库）
    DB_PATH = os.path.join(os.path.dirname(__file__), "smart_teaching.db")
    DATABASE_URL = f"sqlite:///{DB_PATH}?charset=utf8"
else:
    # 使用 MySQL
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "root")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "smart_teaching")
    DATABASE_URL = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}?charset=utf8mb4"

# 创建引擎
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=3600)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """初始化数据库表"""
    if USE_SQLITE:
        # SQLite: 直接创建表
        Base.metadata.create_all(bind=engine)
    else:
        # MySQL: 先创建数据库
        import pymysql
        conn = pymysql.connect(
            host=MYSQL_HOST,
            port=int(MYSQL_PORT),
            user=MYSQL_USER,
            password=MYSQL_PASSWORD
        )
        try:
            with conn.cursor() as cursor:
                cursor.execute(f"CREATE DATABASE IF NOT EXISTS {MYSQL_DATABASE} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            conn.commit()
        finally:
            conn.close()
        
        # 创建表
        Base.metadata.create_all(bind=engine)


# ============ 数据模型 ============

class User(Base):
    """用户表"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    nickname = Column(String(50))
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    wrong_notes = relationship("WrongNote", back_populates="user")
    learning_records = relationship("LearningRecord", back_populates="user")


class WrongNote(Base):
    """错题记录表"""
    __tablename__ = "wrong_notes"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # 错题基本信息
    question_title = Column(String(255), nullable=False)  # 题目描述
    question_type = Column(String(50))  # 题型：选择题/填空题/解答题
    knowledge_points = Column(String(255))  # 涉及知识点（逗号分隔）
    correct_answer = Column(Text)  # 正确答案
    user_answer = Column(Text)  # 用户的错误答案
    error_reason = Column(Text)  # 错误原因
    analysis = Column(Text)  # 题目解析
    
    # 元数据
    source = Column(String(100))  # 来源：真题/模拟题/练习题
    year = Column(Integer)  # 年份（真题用）
    difficulty = Column(Integer, default=3)  # 难度 1-5
    wrong_count = Column(Integer, default=1)  # 错误次数
    is_mastered = Column(Boolean, default=False)  # 是否已掌握
    
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    user = relationship("User", back_populates="wrong_notes")


class LearningRecord(Base):
    """学习记录表"""
    __tablename__ = "learning_records"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # 学习内容
    knowledge_point = Column(String(100), nullable=False)  # 知识点
    action_type = Column(String(50))  # 操作类型：view/practice/test
    duration = Column(Integer, default=0)  # 学习时长（秒）
    score = Column(Float)  # 测试得分
    
    # 状态
    is_correct = Column(Boolean)  # 是否正确
    mastery_level = Column(Integer, default=0)  # 掌握程度 0-5
    
    created_at = Column(DateTime, default=datetime.now)
    
    # 关系
    user = relationship("User", back_populates="learning_records")


class Question(Base):
    """习题表"""
    __tablename__ = "questions"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # 题目信息
    title = Column(Text, nullable=False)  # 题目内容
    question_type = Column(String(50))  # 题型
    knowledge_points = Column(String(255))  # 涉及知识点
    correct_answer = Column(Text)  # 正确答案
    analysis = Column(Text)  # 解析
    difficulty = Column(Integer, default=3)  # 难度
    
    # 来源
    source = Column(String(100))  # 来源
    year = Column(Integer)  # 年份
    category = Column(String(50))  # 分类
    
    created_at = Column(DateTime, default=datetime.now)


class UserQuestionRecord(Base):
    """用户做题记录表"""
    __tablename__ = "user_question_records"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    
    # 做题结果
    user_answer = Column(Text)
    is_correct = Column(Boolean)
    score = Column(Float)
    
    # 时间
    answered_at = Column(DateTime, default=datetime.now)


class Recommendation(Base):
    """推荐记录表"""
    __tablename__ = "recommendations"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # 推荐内容
    recommended_type = Column(String(50))  # 推荐类型：question/knowledge_path
    content = Column(Text)  # 推荐内容（JSON）
    reason = Column(Text)  # 推荐理由
    
    # 状态
    is_clicked = Column(Boolean, default=False)
    is_completed = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.now)
