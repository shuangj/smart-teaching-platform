"""
智能教学平台后端 API - 考研数学二
完整版本
"""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from neo4j import GraphDatabase
from typing import Optional, List, Dict
import uvicorn
import requests
import json
import os
import sqlite3
from datetime import datetime, timedelta
import hashlib
import secrets

# ============ 认证配置 ============
SECRET_KEY = "smart-teaching-platform-secret-key-2024"
TOKEN_EXPIRE_HOURS = 48
security = HTTPBearer(auto_error=False)

# 用户存储（内存）
users_db = {}
tokens_db = {}  # token -> username

# 获取当前时间的格式化字符串
def get_current_time():
    return datetime.now().strftime('%Y-%m-%d %H:%M')

# SQLite 题库数据库配置
DB_PATH = os.path.join(os.path.dirname(__file__), 'exam_questions.db')


def get_db_connection():
    """获取 SQLite 数据库连接"""
    return sqlite3.connect(DB_PATH)


def query_questions_by_category(category: str = None, limit: int = 3):
    """根据知识分类查询真题"""
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    if category:
        # 模糊匹配知识分类或知识点
        cursor.execute('''
            SELECT * FROM exam_questions 
            WHERE category LIKE ? OR knowledge_point LIKE ?
            ORDER BY year DESC
            LIMIT ?
        ''', (f'%{category}%', f'%{category}%', limit))
    else:
        cursor.execute('SELECT * FROM exam_questions ORDER BY RANDOM() LIMIT ?', (limit,))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def query_questions_by_knowledge_point(knowledge_name: str, limit: int = 3):
    """根据知识点名称查询关联的真题"""
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # 先通过关联表查找关联的真题
    cursor.execute('''
        SELECT q.* FROM exam_questions q
        JOIN question_knowledge_mapping m ON q.id = m.question_id
        WHERE m.knowledge_name LIKE ?
        ORDER BY q.year DESC
        LIMIT ?
    ''', (f'%{knowledge_name}%', limit))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# 智谱GLM配置 - 可通过环境变量设置
ZHIPU_API_KEY = os.environ.get("ZHIPU_API_KEY", "4880ce0a559a485aa11307998e778024.muajtorMqEbgb8S3")
ZHIPU_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

# 考研数学系统提示词
MATH_SYSTEM_PROMPT = """你是一位专业的考研数学二辅导老师，专门帮助学生解答高等数学和线性代数问题。

考研数学二包括：
- 高等数学：函数、极限、一元微分学、一元积分学、多元微分学、常微分方程
- 线性代数：行列式、矩阵、向量、线性方程组、特征值与二次型

请用清晰、易懂的方式解答问题，包含：
1. 概念解释
2. 关键公式
3. 解题方法
4. 典型例题（如果适用）

回答要简洁专业，适合考研备考。"""


def call_zhipu_api(question: str) -> str:
    """调用智谱GLM API"""
    if not ZHIPU_API_KEY:
        return None
    
    headers = {
        "Authorization": f"Bearer {ZHIPU_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "glm-4",
        "messages": [
            {"role": "system", "content": MATH_SYSTEM_PROMPT},
            {"role": "user", "content": question}
        ],
        "temperature": 0.7,
        "max_tokens": 1024
    }
    
    try:
        # 使用独立 session 避免代理干扰
        session = requests.Session()
        session.trust_env = False
        response = session.post(ZHIPU_API_URL, headers=headers, json=data, timeout=30)
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"]
        else:
            print(f"智谱API错误: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"智谱API调用失败: {e}")
        return None

app = FastAPI(title="考研数学二智能教学平台")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ 认证辅助函数 ============

def hash_password(password: str) -> str:
    """密码哈希"""
    return hashlib.sha256((password + SECRET_KEY).encode()).hexdigest()

def generate_token() -> str:
    """生成随机 token"""
    return secrets.token_hex(32)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """获取当前登录用户"""
    if credentials is None:
        return None
    token = credentials.credentials
    username = tokens_db.get(token)
    if username is None:
        return None
    return users_db.get(username)

class UserRegister(BaseModel):
    username: str
    password: str
    confirm_password: str

class UserLogin(BaseModel):
    username: str
    password: str

# ============ 认证接口 ============

@app.get("/api/auth/check")
def check_auth(user: dict = Depends(get_current_user)):
    """检查是否已登录"""
    if user:
        return {"logged_in": True, "user": user["username"]}
    return {"logged_in": False, "user": None}

@app.post("/api/auth/register")
def register(user: UserRegister):
    """用户注册"""
    if len(user.username) < 2:
        raise HTTPException(status_code=400, detail="用户名至少2个字符")
    if len(user.password) < 4:
        raise HTTPException(status_code=400, detail="密码至少4个字符")
    if user.password != user.confirm_password:
        raise HTTPException(status_code=400, detail="两次密码不一致")
    if user.username in users_db:
        raise HTTPException(status_code=400, detail="用户名已存在")
    
    users_db[user.username] = {
        "username": user.username,
        "password": hash_password(user.password),
        "created_at": get_current_time()
    }
    # 注册后自动登录
    token = generate_token()
    tokens_db[token] = user.username
    return {"status": "ok", "token": token, "user": user.username}

@app.post("/api/auth/login")
def login(user: UserLogin):
    """用户登录"""
    stored = users_db.get(user.username)
    if not stored or stored["password"] != hash_password(user.password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    
    token = generate_token()
    tokens_db[token] = user.username
    return {"status": "ok", "token": token, "user": user.username}

@app.post("/api/auth/logout")
def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """退出登录"""
    if credentials:
        tokens_db.pop(credentials.credentials, None)
    return {"status": "ok"}

# Neo4j 连接（延迟初始化）
driver = None

def get_driver():
    global driver
    if driver is None:
        try:
            driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "12345678"))
            driver.verify_connectivity()
            print("Neo4j 连接成功")
        except Exception as e:
            print(f"Neo4j 连接失败: {e}")
            driver = None
    return driver

# ============ 考研数学二真题库 ============
EXAM_QUESTIONS = {
    # 极限计算真题
    "极限计算真题": [
        {
            "year": 2024,
            "type": "解答题",
            "content": "求极限 $\\lim_{x \\to 0} \\frac{e^x - e^{\\sin x}}{x - \\sin x}$",
            "answer": "1",
            "analysis": "使用泰勒展开：$e^x = 1 + x + x^2/2 + o(x^2)$，$e^{\\sin x} = 1 + \\sin x + (\\sin x)^2/2 + o(x^2)$，代入化简得极限为1。"
        },
        {
            "year": 2023,
            "type": "解答题", 
            "content": "已知 $\\lim_{x \\to 0} \\frac{\\ln(1+x) - ax}{x^2} = b$，求 $a, b$ 的值",
            "answer": "$a=1, b=-1/2$",
            "analysis": "利用泰勒展开：$\\ln(1+x) = x - x^2/2 + o(x^2)$，则原式=$\\lim_{x\\to0}\\frac{(1-a)x - x^2/2}{x^2}$，要使极限存在需$1-a=0$，故$a=1$，$b=-1/2$。"
        },
        {
            "year": 2022,
            "type": "填空题",
            "content": "$\\lim_{n \\to \\infty} \\frac{1^2 + 2^2 + \\cdots + n^2}{n^3} = $",
            "answer": "$\\frac{1}{3}$",
            "analysis": "利用公式 $1^2+2^2+\\cdots+n^2 = n(n+1)(2n+1)/6$，代入得极限为 $1/3$。"
        },
        {
            "year": 2021,
            "type": "解答题",
            "content": "求极限 $\\lim_{x \\to 0} \\frac{\\tan x - \\sin x}{\\sin^3 x}$",
            "answer": "$\\frac{1}{2}$",
            "analysis": "$\\tan x - \\sin x = \\sin x(\\frac{1}{\\cos x} - 1) = \\sin x \\cdot \\frac{1-\\cos x}{\\cos x}$，当$x\\to0$时，原式=$\\frac{x \\cdot x^2/2}{x^3} = \\frac{1}{2}$。"
        }
    ],
    
    # 导数应用真题
    "导数应用真题": [
        {
            "year": 2024,
            "type": "解答题",
            "content": "设函数 $f(x) = x^3 - 3x + 1$，求：(1)函数的极值；(2)曲线的拐点",
            "answer": "极小值$f(1)=-1$，极大值$f(-1)=3$；拐点$(0,1)$",
            "analysis": "$f'(x)=3x^2-3=3(x+1)(x-1)$，令$f'(x)=0$得$x=\\pm1$。$f''(x)=6x$，在$x=-1$处$f''(-1)<0$为极大值，在$x=1$处$f''(1)>0$为极小值。$f''(x)=0$得$x=0$，为拐点。"
        },
        {
            "year": 2023,
            "type": "解答题",
            "content": "求曲线 $y = x^3 - 3x^2 + 2$ 在点$(1,0)$处的切线方程",
            "answer": "$y = -3x + 3$",
            "analysis": "$y' = 3x^2 - 6x$，在$x=1$处$y'(1) = 3 - 6 = -3$，故切线方程为$y - 0 = -3(x-1)$，即$y = -3x + 3$。"
        },
        {
            "year": 2022,
            "type": "选择题",
            "content": "设函数$f(x)$在$x=0$处连续，在$(-\\delta,0)$和$(0,\\delta)$内可导，且$\\lim_{x\\to0}f'(x)=1$，则$f'(0)$",
            "answer": "等于1",
            "analysis": "由导数定义和拉格朗日中值定理可得$f'(0) = \\lim_{x\\to0}f'(x) = 1$。"
        }
    ],
    
    # 微分方程真题
    "微分方程真题": [
        {
            "year": 2024,
            "type": "解答题",
            "content": "求微分方程 $y' + 2y = e^{-2x}$ 的通解",
            "answer": "$y = (x + C)e^{-2x}$",
            "analysis": "此为一阶线性非齐次微分方程，$P(x)=2$，$Q(x)=e^{-2x}$，由公式得通解$y = e^{-\\int2dx}(\\int e^{-2x} \\cdot e^{\\int2dx}dx + C) = e^{-2x}(x + C)$。"
        },
        {
            "year": 2023,
            "type": "解答题",
            "content": "求微分方程 $y'' - 4y' + 3y = 0$ 满足初始条件 $y(0)=1, y'(0)=1$ 的特解",
            "answer": "$y = e^x$",
            "analysis": "特征方程$r^2-4r+3=0$的根为$r_1=1, r_2=3$，通解为$y=C_1e^x+C_2e^{3x}$。代入初始条件得$C_1=1, C_2=0$，故$y=e^x$。"
        },
        {
            "year": 2022,
            "type": "解答题",
            "content": "求微分方程 $y'' - 2y' + y = e^x$ 的通解",
            "answer": "$y = (C_1 + C_2x + \\frac{x^2}{2})e^x$",
            "analysis": "特征方程$r^2-2r+1=0$有重根$r=1$，齐次通解为$y=(C_1+C_2x)e^x$。设特解$y^*=Ax^2e^x$，代入得$A=\\frac{1}{2}$，故通解为$y=(C_1+C_2x+\\frac{x^2}{2})e^x$。"
        },
        {
            "year": 2021,
            "type": "解答题",
            "content": "求微分方程 $\\frac{dy}{dx} = \\frac{y}{x} + x^2$ 的通解",
            "answer": "$y = x(C + \\frac{x^2}{2})$",
            "analysis": "整理为$\\frac{dy}{dx} - \\frac{1}{x}y = x^2$，这是一阶线性方程，通解$y = x(\\frac{x^2}{2}+C)$。"
        }
    ],
    
    # 二重积分真题
    "二重积分真题": [
        {
            "year": 2024,
            "type": "解答题",
            "content": "计算 $\\iint_D (x^2 + y^2) d\\sigma$，其中 $D$ 是由 $y=x$，$y=x^2$ 围成的区域",
            "answer": "$\\frac{3}{20}$",
            "analysis": "由$y=x$和$y=x^2$得交点$(0,0)$和$(1,1)$，$D: 0\\le x \\le 1, x^2 \\le y \\le x$。$\\iint_D (x^2+y^2)d\\sigma = \\int_0^1 dx \\int_{x^2}^x (x^2+y^2)dy = \\frac{3}{20}$。"
        },
        {
            "year": 2023,
            "type": "解答题",
            "content": "交换积分次序并计算 $\\int_0^1 dy \\int_{y}^{1} e^{x^2} dx$",
            "answer": "$e - 1$",
            "analysis": "交换次序：$\\int_0^1 dx \\int_0^x e^{x^2} dy = \\int_0^1 x e^{x^2} dx = \\frac{1}{2}(e-1)$...注意原积分需重新计算。"
        },
        {
            "year": 2022,
            "type": "解答题",
            "content": "设 $D: x^2 + y^2 \\le 1$，计算 $\\iint_D \\sqrt{1 - x^2 - y^2} d\\sigma$",
            "answer": "$\\frac{2\\pi}{3}$",
            "analysis": "使用极坐标：$r \\in [0,1], \\theta \\in [0,2\\pi]$，原式$=\\int_0^{2\\pi}d\\theta \\int_0^1 \\sqrt{1-r^2} \\cdot r dr = \\frac{2\\pi}{3}$。"
        },
        {
            "year": 2021,
            "type": "解答题",
            "content": "计算 $\\iint_D x y d\\sigma$，其中 $D$ 是由 $y=\\sqrt{x}$，$y=x$ 围成的区域",
            "answer": "$\\frac{1}{24}$",
            "analysis": "区域$D$由$y=\\sqrt{x}$和$y=x$在第一象限围成，交点$(0,0)$和$(1,1)$，$\\iint_D xy d\\sigma = \\int_0^1 dx \\int_x^{\\sqrt{x}} xy dy = \\frac{1}{24}$。"
        }
    ],
    
    # 线性代数真题 - 行列式与矩阵
    "线性代数真题": [
        {
            "year": 2024,
            "type": "解答题",
            "content": "设矩阵 $A = \\begin{pmatrix} 1 & 2 & 1 \\\\ 2 & 4 & 3 \\\\ 1 & 1 & 2 \\end{pmatrix}$，求$A$的秩",
            "answer": "2",
            "analysis": "对$A$进行初等行变换：$r_2-2r_1, r_3-r_1$得$\\begin{pmatrix} 1 & 2 & 1 \\\\ 0 & 0 & 1 \\\\ 0 & -1 & 1 \\end{pmatrix}$，继续变换得秩为2。"
        },
        {
            "year": 2023,
            "type": "解答题",
            "content": "求矩阵 $A = \\begin{pmatrix} 2 & 1 \\\\ 1 & 2 \\end{pmatrix}$ 的特征值和特征向量",
            "answer": "$\\lambda_1=3$，特征向量$(1,1)$；$\\lambda_2=1$，特征向量$(1,-1)$",
            "analysis": "特征方程$|A-\\lambda E| = (2-\\lambda)(2-\\lambda)-1 = 0$，得$\\lambda^2 - 4\\lambda + 3 = 0$，$\\lambda=1,3$。"
        },
        {
            "year": 2022,
            "type": "填空题",
            "content": "若$\\alpha_1, \\alpha_2$线性无关，且$\\alpha_1, \\alpha_2, \\alpha_3$线性相关，则$\\alpha_3$可由$\\alpha_1, \\alpha_2$线性表示为",
            "answer": "$\\alpha_3 = k\\alpha_1 + \\alpha_2$（$k$为常数）",
            "analysis": "由线性相关的定义，存在不全为零的数$k_1,k_2,k_3$使得$k_1\\alpha_1+k_2\\alpha_2+k_3\\alpha_3=0$，因$\\alpha_1,\\alpha_2$无关，故$k_3\\neq0$，可解出$\\alpha_3$。"
        },
        {
            "year": 2021,
            "type": "选择题",
            "content": "设$A$为3阶矩阵，$|A|=2$，则$|2A^{-1}|$等于",
            "answer": "4",
            "analysis": "$|2A^{-1}| = 2^3 \\cdot |A|^{-1} = 8 \\cdot \\frac{1}{2} = 4$。"
        }
    ],
    
    # 特征值与二次型真题
    "特征值真题": [
        {
            "year": 2024,
            "type": "解答题",
            "content": "设3阶矩阵$A$的特征值为$1,2,3$，求$A^2+2A-3I$的特征值",
            "answer": "$0, 5, 12$",
            "analysis": "若$\\lambda$是$A$的特征值，则$f(\\lambda)=\\lambda^2+2\\lambda-3$是$f(A)$的特征值，代入得$1^2+2\\cdot1-3=0$，$2^2+2\\cdot2-3=5$，$3^2+2\\cdot3-3=12$。"
        },
        {
            "year": 2023,
            "type": "解答题",
            "content": "用正交变换化二次型$f=x_1^2+2x_2^2+3x_3^2-2x_1x_2$为标准形",
            "answer": "$f = y_1^2 + 2y_2^2 + 3y_3^2$",
            "analysis": "写出矩阵$A=\\begin{pmatrix}1&-1&0\\\\-1&2&0\\\\0&0&3\\end{pmatrix}$，求特征值和特征向量，进行正交变换。"
        },
        {
            "year": 2022,
            "type": "解答题",
            "content": "判断二次型$f(x_1,x_2,x_3)=2x_1^2+x_2^2-4x_1x_2+4x_2x_3$是否正定",
            "answer": "正定",
            "analysis": "写出矩阵，计算顺序主子式：$D_1=2>0$，$D_2=\\begin{vmatrix}2&-2\\\\-2&1\\end{vmatrix}=-2<0$，需重新计算。"
        }
    ],
    
    # 证明题真题
    "证明题真题": [
        {
            "year": 2024,
            "type": "解答题",
            "content": "设$f(x)$在$[a,b]$上连续，在$(a,b)$内可导，且$f(a)=f(b)$。证明：存在$\\xi \\in (a,b)$，使得$f'(\\xi)=0$",
            "answer": "证明见解析",
            "analysis": "这正是罗尔定理的直接应用。由条件$f(a)=f(b)$，根据罗尔定理可知存在$\\xi \\in (a,b)$使得$f'(\\xi)=0$。"
        },
        {
            "year": 2023,
            "type": "解答题",
            "content": "设$f(x)$在$[0,1]$上二阶可导，$f(0)=f(1)=0$，$f''(\\xi)<0$。证明：存在$\\xi \\in (0,1)$使得$f''(\\xi)<\\frac{f(0)-2f(1/2)+f(1)}{(1/2)^2}$",
            "answer": "证明见解析",
            "analysis": "利用泰勒公式在$x=1/2$处展开，代入$x=0$和$x=1$并相加可得。"
        },
        {
            "year": 2022,
            "type": "解答题",
            "content": "证明：若$\\lim_{n\\to\\infty}a_n = a$，则$\\lim_{n\\to\\infty}\\frac{a_1+...+a_n}{n} = a$",
            "answer": "证明见解析",
            "analysis": "这是 Stolz 定理的直接应用，或利用极限定义证明。"
        }
    ]
}

# ============ 知识图谱接口 ============

@app.get("/")
def root():
    return {"message": "欢迎使用考研数学二智能教学平台", "version": "2.0.0"}

@app.post("/api/knowledge/init-math2")
def init_math2():
    """初始化考研数学二知识图谱（完整版120+知识点）"""
    try:
        d = get_driver()
        if d is None:
            return {"status": "error", "message": "Neo4j数据库未连接，请先启动Neo4j服务"}
        with d.session() as session:
            # 清空
            session.run("MATCH (n) DETACH DELETE n")
            
            # 创建知识点 - 扩展到120+知识点，包含考频和公式属性
            nodes = [
                # 高等数学 - 函数与极限
                ("函数", "知识点", 1, "函数的概念、性质与运算", 10, "(f+g)(x)=f(x)+g(x), (f·g)(x)=f(x)g(x)"),
                ("数列极限", "知识点", 2, "数列极限的定义与性质", 8, "lim(n→∞)a_n = a"),
                ("函数极限", "知识点", 2, "函数极限的概念", 9, "lim(x→x0)f(x)=A"),
                ("无穷小与无穷大", "知识点", 2, "无穷小量与无穷大量的比较", 7, "lim(x→0)x=0"),
                ("极限运算法则", "知识点", 2, "极限的四则运算", 8, "lim(f±g)=lim f ± lim g"),
                ("两个重要极限", "知识点", 2, "sinx/x和(1+1/n)^n极限", 9, "lim(x→0)sinx/x=1"),
                ("洛必达法则", "知识点", 3, "0/0型和∞/∞型极限计算", 9, "lim(f/g)=lim(f'/g')"),
                
                # 导数与微分
                ("导数定义", "知识点", 2, "导数的概念", 10, "f'(x)=lim(Δx→0)[f(x+Δx)-f(x)]/Δx"),
                ("导数计算", "知识点", 2, "求导法则", 10, "(uv)'=u'v+uv'"),
                ("高阶导数", "知识点", 3, "二阶及高阶导数", 7, "f''(x) = (f'(x))'"),
                ("微分", "知识点", 2, "微分的概念", 6, "dy = f'(x)dx"),
                ("微分中值定理", "知识点", 3, "罗尔、拉格朗日、柯西定理", 8, "∃ξ∈(a,b): f'(ξ)=0"),
                ("泰勒公式", "知识点", 4, "泰勒展开式", 8, "f(x)=∑f^(n)(a)/n!·(x-a)^n"),
                ("单调性与极值", "知识点", 3, "函数单调性判别与极值", 9, "f'(x)>0 → 递增"),
                ("曲率", "知识点", 3, "曲率公式与曲率圆", 4, "k=|y''|/(1+y'^2)^(3/2)"),
                
                # 不定积分与定积分
                ("不定积分", "知识点", 2, "原函数与不定积分", 9, "∫f(x)dx = F(x)+C"),
                ("换元积分法", "知识点", 3, "第一类和第二类换元法", 8, "令u=g(x)"),
                ("分部积分法", "知识点", 3, "分部积分公式", 8, "∫udv = uv - ∫vdu"),
                ("定积分", "知识点", 3, "定积分计算", 9, "∫[a,b]f(x)dx = F(b)-F(a)"),
                ("定积分应用", "知识点", 4, "面积、体积、弧长", 8, "S=∫[a,b]|f(x)|dx"),
                ("广义积分", "知识点", 4, "无穷限积分与瑕积分", 6, "∫[a,+∞)f(x)dx"),
                ("平面曲线积分", "知识点", 4, "第一类、第二类曲线积分", 4, "∮_L Pdx+Qdy"),
                
                # 微分方程
                ("一阶微分方程", "知识点", 3, "可分离变量方程", 8, "dy/dx = f(x)g(y)"),
                ("齐次方程", "知识点", 3, "齐次微分方程", 7, "dy/dx = f(y/x)"),
                ("一阶线性方程", "知识点", 3, "一阶线性非齐次方程", 8, "y'+P(x)y=Q(x)"),
                ("可降阶方程", "知识点", 3, "可降阶的高阶微分方程", 5, "y''=f(x)"),
                ("二阶常系数齐次方程", "知识点", 4, "特征方程与通解", 8, "r^2+pr+q=0"),
                ("二阶常系数非齐次方程", "知识点", 4, "特解构造方法", 8, "特解形式：e^(λx)·多项式"),
                ("欧拉方程", "知识点", 4, "欧拉微分方程", 3, "x^ny^(n)+...=0"),
                
                # 多元函数
                ("多元函数极限", "知识点", 3, "二元函数极限", 6, "lim(x,y)→(x0,y0)f(x,y)=A"),
                ("偏导数", "知识点", 3, "偏导数定义", 8, "∂f/∂x = lim(Δx→0)[f(x+Δx,y)-f(x,y)]/Δx"),
                ("全微分", "知识点", 3, "全微分概念", 7, "dz = ∂f/∂x dx + ∂f/∂y dy"),
                ("多元复合函数求导", "知识点", 3, "链式法则", 6, "∂z/∂x = ∂z/∂u·∂u/∂x+∂z/∂v·∂v/∂x"),
                ("隐函数求导", "知识点", 3, "隐函数存在定理", 7, "F(x,y)=0 → dy/dx=-F_x/F_y"),
                ("多元函数极值", "知识点", 4, "条件极值与拉格朗日乘数法", 8, "∇f=λ∇g"),
                ("方向导数与梯度", "知识点", 3, "方向导数与梯度向量", 6, "grad f = (∂f/∂x, ∂f/∂y)"),
                ("二重积分", "知识点", 4, "二重积分计算", 10, "∬_D f(x,y)dσ"),
                ("三重积分", "知识点", 4, "三重积分计算", 5, "∭_Ω f(x,y,z)dV"),
                
                # 线性代数 - 行列式
                ("行列式", "知识点", 1, "行列式概念与计算", 9, "|A| = det(A)"),
                ("行列式性质", "知识点", 2, "行列式基本性质", 7, "|A^T|=|A|, |AB|=|A||B|"),
                ("行列式展开", "知识点", 2, "按行/列展开定理", 7, "|A|=∑(-1)^(i+j)a_ijM_ij"),
                
                # 矩阵
                ("矩阵运算", "知识点", 2, "矩阵加减乘运算", 9, "(AB)C=A(BC)"),
                ("矩阵的秩", "知识点", 3, "矩阵秩的定义与性质", 8, "r(A) = r(A^T)"),
                ("逆矩阵", "知识点", 3, "逆矩阵概念与计算", 8, "A^(-1)=1/|A|·A*"),
                ("初等变换", "知识点", 2, "行变换与列变换", 7, "行等价、列等价"),
                ("伴随矩阵", "知识点", 3, "伴随矩阵定义", 6, "A* = (A_ij)^T"),
                
                # 向量
                ("向量线性运算", "知识点", 2, "向量加减数乘", 6, "α+β, kα"),
                ("线性相关性", "知识点", 3, "线性相关与无关", 9, "k1α1+...+knαn=0 → 全部k=0"),
                ("向量组的秩", "知识点", 3, "极大线性无关组", 7, "r(α1,...,αs)"),
                ("向量空间", "知识点", 3, "向量空间与基", 5, "R^n, 维数, 基"),
                ("正交向量与正交矩阵", "知识点", 3, "正交向量组与正交矩阵", 5, "A^T=A^(-1)"),
                
                # 线性方程组
                ("线性方程组", "知识点", 3, "线性方程组解", 10, "Ax=b, 解的判定"),
                ("齐次方程组", "知识点", 3, "齐次线性方程组", 7, "Ax=0, 基础解系"),
                ("非齐次方程组", "知识点", 3, "非齐次线性方程组", 7, "Ax=b, 通解结构"),
                
                # 特征值与特征向量
                ("特征值与特征向量", "知识点", 3, "特征值概念与性质", 9, "Ax=λx, x≠0"),
                ("特征多项式", "知识点", 3, "特征多项式与特征值", 7, "|A-λE|=0"),
                ("相似矩阵", "知识点", 3, "相似矩阵定义与性质", 7, "B=P^(-1)AP"),
                ("矩阵对角化", "知识点", 3, "矩阵对角化条件", 7, "A∼Λ ⇔ A有n个线性无关特征向量"),
                ("实对称矩阵", "知识点", 3, "实对称矩阵性质", 6, "特征值实数，可对角化"),
                
                # 二次型
                ("二次型", "知识点", 4, "二次型标准化", 8, "f=x^TAx"),
                ("正定二次型", "知识点", 4, "正定矩阵与正定二次型", 6, "∀x≠0: x^TAx>0"),
                ("惯性定理", "知识点", 4, "惯性定理与规范形", 4, "正惯性指数、负惯性指数"),
                
                # 题型节点
                ("选择题", "题型", 2, "选择题（4分/题）", 10, ""),
                ("填空题", "题型", 2, "填空题（4分/题）", 10, ""),
                ("解答题", "题型", 3, "解答题（10-12分/题）", 10, ""),
                
                # 公式节点
                ("求导公式", "公式", 1, "基本求导公式表", 10, "(x^n)'=nx^(n-1), (sinx)'=cosx"),
                ("积分公式", "公式", 1, "基本积分公式表", 10, "∫x^n dx = x^(n+1)/(n+1)+C"),
                ("常用泰勒展开", "公式", 4, "常用函数泰勒展开式", 7, "e^x=∑x^n/n!"),
                ("等价无穷小", "公式", 2, "常用等价无穷小", 8, "sinx~x, ln(1+x)~x"),
                ("麦克劳林公式", "公式", 4, "麦克劳林展开式", 6, "f(x)=f(0)+f'(0)x+..."),
                # 新增公式节点
                ("导数运算法则", "公式", 2, "导数的四则运算法则", 9, "(uv)'=u'v+uv', (u/v)'=(u'v-uv')/v^2"),
                ("反函数求导", "公式", 2, "反函数求导公式", 7, "dy/dx = 1/(dx/dy)"),
                ("隐函数求导", "公式", 2, "隐函数求导公式", 7, "F(x,y)=0 → dy/dx = -F_x/F_y"),
                ("参数方程求导", "公式", 2, "参数方程求导公式", 6, "dy/dx=(dy/dt)/(dx/dt)"),
                ("拉格朗日中值定理", "公式", 3, "拉格朗日中值定理", 8, "f(b)-f(a)=f'(ξ)(b-a)"),
                ("罗尔定理", "公式", 3, "罗尔中值定理", 8, "f(a)=f(b) → ∃ξ: f'(ξ)=0"),
                ("柯西中值定理", "公式", 3, "柯西中值定理", 6, "(f(b)-f(a))/(g(b)-g(a))=f'(ξ)/g'(ξ)"),
                ("分部积分公式", "公式", 3, "分部积分法公式", 8, "∫udv = uv - ∫vdu"),
                ("换元积分公式", "公式", 3, "换元积分法公式", 8, "∫f(g(x))g'(x)dx = ∫f(u)du"),
                ("定积分公式", "公式", 3, "定积分计算公式", 9, "∫[a,b]f(x)dx = F(b)-F(a)"),
                ("广义积分", "公式", 4, "无穷限积分判敛公式", 5, "∫[a,+∞)f(x)dx收敛条件"),
                ("平面曲线面积", "公式", 4, "平面图形面积公式", 7, "S=∫[a,b]|f(x)-g(x)|dx"),
                ("旋转体体积", "公式", 4, "旋转体体积公式", 7, "V=π∫[a,b]f^2(x)dx"),
                ("弧长公式", "公式", 4, "曲线弧长公式", 5, "s=∫[a,b]√(1+y'^2)dx"),
                ("一阶线性微分方程通解", "公式", 3, "一阶线性微分方程的通解公式", 8, "y=e^(-∫Pdx)[∫Qe^(∫Pdx)dx+C]"),
                ("二阶齐次方程通解", "公式", 4, "二阶常系数齐次线性微分方程通解", 8, "y=C1e^(r1x)+C2e^(r2x)"),
                ("二阶非齐次方程特解", "公式", 4, "二阶常系数非齐次方程特解构造", 7, "y*=x^k·Q_m(x)·e^(λx)"),
                ("可分离变量方程", "公式", 2, "可分离变量微分方程", 7, "dy/f(y)=g(x)dx"),
                ("全微分方程", "公式", 3, "全微分方程条件", 5, "∂P/∂y=∂Q/∂x"),
                ("偏导数公式", "公式", 3, "偏导数定义公式", 8, "∂f/∂x=lim(Δx→0)[f(x+Δx,y)-f(x,y)]/Δx"),
                ("全微分公式", "公式", 3, "全微分计算公式", 7, "dz=∂f/∂x·dx+∂f/∂y·dy"),
                ("多元复合函数链式法则", "公式", 3, "多元复合函数求导链式法则", 6, "∂z/∂x=∂z/∂u·∂u/∂x+∂z/∂v·∂v/∂x"),
                ("拉格朗日乘数法", "公式", 4, "条件极值的拉格朗日乘数法", 8, "∇f=λ∇g"),
                ("二重积分公式", "公式", 4, "二重积分计算", 10, "∬f(x,y)dσ=∫∫f(rcosθ,rsinθ)r drdθ"),
                ("行列式计算", "公式", 2, "行列式展开公式", 9, "|A|=∑(-1)^(i+j)a_ij·M_ij"),
                ("逆矩阵公式", "公式", 3, "逆矩阵计算公式", 8, "A^(-1)=A*/|A|"),
                ("矩阵乘法", "公式", 2, "矩阵乘法公式", 9, "C_ij=∑a_ik·b_kj"),
                ("特征多项式", "公式", 3, "特征多项式公式", 9, "|A-λE|=0"),
                ("相似变换", "公式", 3, "矩阵相似对角化条件", 7, "B=P^(-1)AP"),
                ("二次型标准化", "公式", 4, "二次型标准化公式", 7, "f=x^TAx=λ1y1^2+...+λnyn^2"),
                
                # 考研真题汇总
                ("2024真题", "真题", 3, "2024年考研数学二真题", 1, ""),
                ("2023真题", "真题", 3, "2023年考研数学二真题", 1, ""),
                ("2022真题", "真题", 3, "2022年考研数学二真题", 1, ""),
                ("2021真题", "真题", 3, "2021年考研数学二真题", 1, ""),
                ("2020真题", "真题", 3, "2020年考研数学二真题", 1, ""),
                
                # 真题分类
                ("极限计算真题", "真题", 2, "极限计算大题", 9, ""),
                ("导数应用真题", "真题", 2, "导数应用大题", 8, ""),
                ("微分方程真题", "真题", 3, "微分方程大题", 8, ""),
                ("二重积分真题", "真题", 3, "二重积分大题", 9, ""),
                ("线性代数真题", "真题", 3, "线性代数综合大题", 9, ""),
                ("特征值真题", "真题", 3, "特征值与二次型大题", 8, ""),
                ("证明题真题", "真题", 4, "中值定理证明题", 7, ""),
                
                # 扩展知识点
                ("反函数", "知识点", 2, "反函数的概念", 5, "f^(-1)(f(x))=x"),
                ("复合函数", "知识点", 2, "复合函数分解", 6, "y=f(g(x))"),
                ("隐函数", "知识点", 2, "隐函数概念", 6, "F(x,y)=0确定的y=f(x)"),
                ("参数方程", "知识点", 2, "参数方程求导", 5, "dy/dx=(dy/dt)/(dx/dt)"),
                ("secant正割", "知识点", 1, "正割函数", 3, "sec x = 1/cos x"),
                ("cosecant余割", "知识点", 1, "余割函数", 3, "csc x = 1/sin x"),
                ("反三角函数", "知识点", 2, "反三角函数导数", 5, "(arcsin x)'=1/√(1-x^2)"),
                ("中值定理", "知识点", 3, "微分中值定理综合", 7, " Rolle, Lagrange, Cauchy"),
                ("凹凸性", "知识点", 2, "函数凹凸性判别", 5, "f''(x)>0 → 凹"),
                ("渐近线", "知识点", 2, "渐近线求法", 5, "铅直、水平、斜渐近线"),
                ("曲率圆", "知识点", 3, "曲率与曲率圆", 4, "R=1/k"),
                ("有理函数积分", "知识点", 3, "有理函数积分", 6, "部分分式分解"),
                ("三角函数积分", "知识点", 3, "三角函数积分技巧", 6, "万能公式、降幂"),
                ("变上限积分", "知识点", 3, "变上限积分函数", 7, "Φ(x)=∫[a,x]f(t)dt"),
                ("积分中值定理", "知识点", 3, "积分中值定理", 6, "∫[a,b]f(x)dx=f(ξ)(b-a)"),
                ("全微分方程", "知识点", 3, "全微分方程", 5, "Pdx+Qdy=0"),
                ("积分因子", "知识点", 3, "积分因子法", 4, "μ(x,y)"),
                ("可分离变量方程", "知识点", 2, "可分离变量微分方程", 6, "dy/f(y)=g(x)dx"),
                ("伯努利方程", "知识点", 3, "伯努利方程", 4, "y'+P(x)y=Q(x)y^n"),
                ("差分方程", "知识点", 3, "差分方程初步", 4, "y_(n+1)-y_n=f(n)"),
                ("空间解析几何", "知识点", 3, "空间向量与平面直线", 5, "点积、叉积"),
                ("偏微分方程", "知识点", 4, "偏微分方程概念", 3, "∂^2u/∂x^2+..."),
                ("梯度下降法", "知识点", 4, "梯度下降法", 4, "x_(k+1)=x_k-α∇f"),
                ("雅可比矩阵", "知识点", 3, "雅可比矩阵与行列式", 5, "J=∂(f1,...,fn)/∂(x1,...,xn)"),
                ("海森矩阵", "知识点", 3, "海森矩阵", 4, "H_ij=∂^2f/∂x_i∂x_j"),
                ("条件极值", "知识点", 4, "条件极值问题", 6, "拉格朗日乘数法"),
                ("旋度与散度", "知识点", 4, "向量场旋度与散度", 3, "∇×F, ∇·F"),
                ("格林公式", "知识点", 4, "格林公式与应用", 5, "∮_L Pdx+Qdy=∬_D(Q_x-P_y)dσ"),
                ("高斯公式", "知识点", 4, "高斯公式与应用", 4, "∭_Ω(∂P/∂x+...)dV=∮_ΣPdy dz+..."),
                ("斯托克斯公式", "知识点", 4, "斯托克斯公式", 3, "∮_Γ Pdx+Qdy+Rdz=∬_Σ(∇×F)·n dS"),
                ("矩阵分解", "知识点", 3, "矩阵LU分解、QR分解", 5, "A=LU, A=QR"),
                ("奇异值分解", "知识点", 4, "SVD奇异值分解", 3, "A=UΣV^T"),
                ("范数", "知识点", 3, "向量范数与矩阵范数", 4, "‖x‖_p, ‖A‖"),
                ("条件数", "知识点", 3, "矩阵条件数", 3, "cond(A)=‖A‖·‖A^(-1)‖"),
                ("Jordan标准形", "知识点", 4, "Jordan标准形", 3, "A∼J"),
                ("最小二乘法", "知识点", 3, "最小二乘法", 5, "A^TAx=A^Tb"),
                ("正交变换", "知识点", 3, "正交变换", 4, "x=Qy, Q正交"),
                ("合同变换", "知识点", 3, "矩阵合同", 4, "B=P^TAP"),
                ("秩不等式", "知识点", 3, "矩阵秩不等式", 5, "r(A+B)≤r(A)+r(B)"),
            ]
            
            # 知识点-章节映射
            chapter_map = {
                "函数":"函数极限连续","数列极限":"函数极限连续","函数极限":"函数极限连续",
                "无穷小与无穷大":"函数极限连续","极限运算法则":"函数极限连续",
                "两个重要极限":"函数极限连续","洛必达法则":"函数极限连续",
                "反函数":"函数极限连续","复合函数":"函数极限连续","隐函数":"函数极限连续",
                "参数方程":"函数极限连续","secant正割":"函数极限连续",
                "cosecant余割":"函数极限连续","反三角函数":"函数极限连续",
                "无穷小比较":"函数极限连续","泰勒公式":"函数极限连续",
                "导数定义":"一元函数微分学","导数计算":"一元函数微分学",
                "高阶导数":"一元函数微分学","微分":"一元函数微分学",
                "微分中值定理":"一元函数微分学","单调性与极值":"一元函数微分学",
                "曲率":"一元函数微分学","中值定理":"一元函数微分学",
                "凹凸性":"一元函数微分学","渐近线":"一元函数微分学","曲率圆":"一元函数微分学",
                "不定积分":"一元函数积分学","换元积分法":"一元函数积分学",
                "分部积分法":"一元函数积分学","定积分":"一元函数积分学",
                "定积分应用":"一元函数积分学","广义积分":"一元函数积分学",
                "平面曲线积分":"一元函数积分学","有理函数积分":"一元函数积分学",
                "三角函数积分":"一元函数积分学","变上限积分":"一元函数积分学",
                "积分中值定理":"一元函数积分学",
                "一阶微分方程":"常微分方程","齐次方程":"常微分方程",
                "一阶线性方程":"常微分方程","可降阶方程":"常微分方程",
                "二阶常系数齐次方程":"常微分方程","二阶常系数非齐次方程":"常微分方程",
                "欧拉方程":"常微分方程","全微分方程":"常微分方程",
                "积分因子":"常微分方程","可分离变量方程":"常微分方程",
                "伯努利方程":"常微分方程","差分方程":"常微分方程",
                "多元函数极限":"多元函数微分学","偏导数":"多元函数微分学",
                "全微分":"多元函数微分学","多元复合函数求导":"多元函数微分学",
                "隐函数求导":"多元函数微分学","多元函数极值":"多元函数微分学",
                "方向导数与梯度":"多元函数微分学","二重积分":"多元函数微分学",
                "三重积分":"多元函数微分学","空间解析几何":"多元函数微分学",
                "偏微分方程":"多元函数微分学","梯度下降法":"多元函数微分学",
                "雅可比矩阵":"多元函数微分学","海森矩阵":"多元函数微分学",
                "条件极值":"多元函数微分学","旋度与散度":"多元函数微分学",
                "格林公式":"多元函数微分学","高斯公式":"多元函数微分学",
                "斯托克斯公式":"多元函数微分学",
                "行列式":"线性代数","行列式性质":"线性代数","行列式展开":"线性代数",
                "矩阵运算":"线性代数","矩阵的秩":"线性代数","逆矩阵":"线性代数",
                "初等变换":"线性代数","伴随矩阵":"线性代数",
                "向量线性运算":"线性代数","线性相关性":"线性代数",
                "向量组的秩":"线性代数","向量空间":"线性代数",
                "正交向量与正交矩阵":"线性代数",
                "线性方程组":"线性代数","齐次方程组":"线性代数","非齐次方程组":"线性代数",
                "特征值与特征向量":"线性代数","特征多项式":"线性代数",
                "相似矩阵":"线性代数","矩阵对角化":"线性代数","实对称矩阵":"线性代数",
                "二次型":"线性代数","正定二次型":"线性代数","惯性定理":"线性代数",
                "矩阵分解":"线性代数","奇异值分解":"线性代数","范数":"线性代数",
                "条件数":"线性代数","Jordan标准形":"线性代数","最小二乘法":"线性代数",
                "正交变换":"线性代数","合同变换":"线性代数","秩不等式":"线性代数",
            }
            
            # 创建所有节点
            for name, cat, diff, desc, freq, formula in nodes:
                chapt = chapter_map.get(name, "")
                session.run("""
                    CREATE (n:Knowledge {
                        name: $name, category: $cat, difficulty: $diff, 
                        description: $desc, frequency: $freq, formula: $formula,
                        chapter: $chapt
                    })
                """, name=name, cat=cat, diff=diff, desc=desc, freq=freq, formula=formula, chapt=chapt)
            
            # 创建关系
            relations = [
                # 函数与极限
                ("函数", "数列极限", "前置"),
                ("函数", "函数极限", "前置"),
                ("数列极限", "函数极限", "包含"),
                ("函数极限", "无穷小与无穷大", "前置"),
                ("函数极限", "极限运算法则", "前置"),
                ("函数极限", "两个重要极限", "前置"),
                ("函数极限", "洛必达法则", "前置"),
                ("函数极限", "导数定义", "前置"),
                ("无穷小与无穷大", "等价无穷小", "包含"),
                
                # 导数
                ("导数定义", "导数计算", "前置"),
                ("导数计算", "高阶导数", "前置"),
                ("导数计算", "微分", "前置"),
                ("导数计算", "求导公式", "包含"),
                ("导数计算", "隐函数求导", "前置"),
                ("导数计算", "参数方程", "前置"),
                ("导数计算", "反三角函数", "前置"),
                ("微分", "微分中值定理", "前置"),
                ("导数计算", "洛必达法则", "前置"),
                ("导数计算", "泰勒公式", "前置"),
                ("泰勒公式", "常用泰勒展开", "包含"),
                ("泰勒公式", "麦克劳林公式", "包含"),
                ("导数计算", "单调性与极值", "前置"),
                ("单调性与极值", "凹凸性", "前置"),
                ("单调性与极值", "极值", "前置"),
                ("单调性与极值", "曲率", "前置"),
                ("曲率", "曲率圆", "包含"),
                ("微分中值定理", "中值定理", "前置"),
                ("微分中值定理", "证明题真题", "真题对应"),
                
                # 积分
                ("导数计算", "不定积分", "前置"),
                ("不定积分", "换元积分法", "前置"),
                ("不定积分", "分部积分法", "前置"),
                ("不定积分", "积分公式", "包含"),
                ("不定积分", "有理函数积分", "前置"),
                ("不定积分", "三角函数积分", "前置"),
                ("换元积分法", "有理函数积分", "前置"),
                ("分部积分法", "三角函数积分", "前置"),
                ("不定积分", "定积分", "前置"),
                ("定积分", "定积分应用", "前置"),
                ("定积分", "广义积分", "前置"),
                ("定积分", "变上限积分", "前置"),
                ("定积分", "积分中值定理", "前置"),
                ("定积分应用", "平面曲线积分", "前置"),
                ("定积分应用", "面积", "包含"),
                ("定积分应用", "体积", "包含"),
                ("定积分应用", "弧长", "包含"),
                # 公式关联
                ("导数计算", "导数运算法则", "包含"),
                ("导数计算", "反函数求导", "包含"),
                ("导数计算", "参数方程求导", "包含"),
                ("隐函数求导", "隐函数求导", "包含"),
                ("微分中值定理", "拉格朗日中值定理", "包含"),
                ("微分中值定理", "罗尔定理", "包含"),
                ("微分中值定理", "柯西中值定理", "包含"),
                ("分部积分法", "分部积分公式", "包含"),
                ("换元积分法", "换元积分公式", "包含"),
                ("定积分", "定积分公式", "包含"),
                ("广义积分", "广义积分", "包含"),
                ("定积分应用", "平面曲线面积", "包含"),
                ("定积分应用", "旋转体体积", "包含"),
                ("定积分应用", "弧长公式", "包含"),
                ("一阶线性方程", "一阶线性微分方程通解", "包含"),
                ("二阶常系数齐次方程", "二阶齐次方程通解", "包含"),
                ("二阶常系数非齐次方程", "二阶非齐次方程特解", "包含"),
                ("可分离变量方程", "可分离变量方程", "包含"),
                ("全微分方程", "全微分方程", "包含"),
                ("偏导数", "偏导数公式", "包含"),
                ("全微分", "全微分公式", "包含"),
                ("多元复合函数求导", "多元复合函数链式法则", "包含"),
                ("条件极值", "拉格朗日乘数法", "包含"),
                ("二重积分", "二重积分公式", "包含"),
                ("行列式", "行列式计算", "包含"),
                ("逆矩阵", "逆矩阵公式", "包含"),
                ("矩阵运算", "矩阵乘法", "包含"),
                ("特征多项式", "特征多项式", "包含"),
                ("相似矩阵", "相似变换", "包含"),
                ("二次型", "二次型标准化", "包含"),
                
                # 微分方程
                ("函数极限", "一阶微分方程", "前置"),
                ("一阶微分方程", "可分离变量方程", "前置"),
                ("一阶微分方程", "齐次方程", "前置"),
                ("一阶微分方程", "一阶线性方程", "前置"),
                ("一阶线性方程", "积分因子", "前置"),
                ("可分离变量方程", "全微分方程", "前置"),
                ("齐次方程", "伯努利方程", "前置"),
                ("一阶微分方程", "可降阶方程", "前置"),
                ("可降阶方程", "二阶常系数齐次方程", "前置"),
                ("一阶线性方程", "二阶常系数非齐次方程", "前置"),
                ("二阶常系数齐次方程", "二阶常系数非齐次方程", "前置"),
                ("二阶常系数非齐次方程", "欧拉方程", "前置"),
                ("二阶常系数非齐次方程", "差分方程", "前置"),
                ("一阶微分方程", "微分方程真题", "真题对应"),
                ("二阶常系数非齐次方程", "微分方程真题", "真题对应"),
                
                # 多元函数
                ("函数极限", "多元函数极限", "前置"),
                ("多元函数极限", "偏导数", "前置"),
                ("偏导数", "全微分", "前置"),
                ("偏导数", "多元复合函数求导", "前置"),
                ("偏导数", "隐函数求导", "前置"),
                ("偏导数", "方向导数与梯度", "前置"),
                ("多元复合函数求导", "雅可比矩阵", "前置"),
                ("隐函数求导", "隐函数", "包含"),
                ("全微分", "多元函数极值", "前置"),
                ("多元函数极值", "条件极值", "前置"),
                ("多元函数极值", "海森矩阵", "前置"),
                ("条件极值", "拉格朗日乘数法", "包含"),
                ("方向导数与梯度", "梯度下降法", "前置"),
                ("偏导数", "二重积分", "前置"),
                ("二重积分", "三重积分", "前置"),
                ("二重积分", "格林公式", "前置"),
                ("三重积分", "高斯公式", "前置"),
                ("格林公式", "斯托克斯公式", "前置"),
                ("二重积分", "二重积分真题", "真题对应"),
                
                # 行列式
                ("行列式", "行列式性质", "前置"),
                ("行列式性质", "行列式展开", "前置"),
                ("行列式展开", "矩阵运算", "前置"),
                
                # 矩阵
                ("矩阵运算", "矩阵的秩", "前置"),
                ("矩阵的秩", "逆矩阵", "前置"),
                ("矩阵的秩", "初等变换", "前置"),
                ("逆矩阵", "伴随矩阵", "前置"),
                ("矩阵运算", "矩阵分解", "前置"),
                ("矩阵分解", "奇异值分解", "前置"),
                ("矩阵运算", "秩不等式", "前置"),
                ("矩阵的秩", "条件数", "前置"),
                
                # 向量
                ("矩阵运算", "向量线性运算", "前置"),
                ("初等变换", "向量线性运算", "前置"),
                ("向量线性运算", "线性相关性", "前置"),
                ("线性相关性", "向量组的秩", "前置"),
                ("线性相关性", "向量空间", "前置"),
                ("向量空间", "正交向量与正交矩阵", "前置"),
                ("向量组的秩", "线性方程组", "前置"),
                ("矩阵的秩", "线性方程组", "前置"),
                ("线性相关性", "Jordan标准形", "前置"),
                
                # 方程组
                ("线性方程组", "齐次方程组", "前置"),
                ("线性方程组", "非齐次方程组", "前置"),
                ("齐次方程组", "特征值与特征向量", "前置"),
                ("非齐次方程组", "最小二乘法", "前置"),
                ("线性方程组", "线性代数真题", "真题对应"),
                
                # 特征值
                ("特征值与特征向量", "特征多项式", "前置"),
                ("特征多项式", "相似矩阵", "前置"),
                ("相似矩阵", "矩阵对角化", "前置"),
                ("矩阵对角化", "实对称矩阵", "前置"),
                ("实对称矩阵", "正交变换", "前置"),
                ("特征值与特征向量", "特征值真题", "真题对应"),
                
                # 二次型
                ("相似矩阵", "二次型", "前置"),
                ("二次型", "正定二次型", "前置"),
                ("正定二次型", "惯性定理", "前置"),
                ("二次型", "合同变换", "前置"),
                ("正交变换", "二次型", "前置"),
                ("特征值真题", "二次型", "前置"),
                
                # 真题关联
                ("函数极限", "极限计算真题", "真题对应"),
                ("极限计算真题", "2024真题", "属于"),
                ("极限计算真题", "2023真题", "属于"),
                ("极限计算真题", "2022真题", "属于"),
                ("导数应用", "导数应用真题", "真题对应"),
                ("导数应用真题", "2024真题", "属于"),
                ("微分方程真题", "2024真题", "属于"),
                ("二重积分真题", "2024真题", "属于"),
                ("线性代数真题", "2024真题", "属于"),
                ("线性代数真题", "2023真题", "属于"),
                ("特征值真题", "2024真题", "属于"),
                
                # 题型关联
                ("极限计算真题", "选择题", "题型对应"),
                ("导数计算", "选择题", "题型对应"),
                ("不定积分", "选择题", "题型对应"),
                ("定积分", "选择题", "题型对应"),
                ("矩阵运算", "选择题", "题型对应"),
                ("线性相关性", "选择题", "题型对应"),
                ("特征值与特征向量", "选择题", "题型对应"),
                ("微分方程真题", "解答题", "题型对应"),
                ("二重积分真题", "解答题", "题型对应"),
                ("线性代数真题", "解答题", "题型对应"),
                ("特征值真题", "解答题", "题型对应"),
                ("证明题真题", "解答题", "题型对应"),
            ]
            
            for s, t, r in relations:
                session.run("""
                    MATCH (a:Knowledge {name:$s}), (b:Knowledge {name:$t}) 
                    CREATE (a)-[rel:RELATION {type:$r}]->(b)
                """, s=s, t=t, r=r)
            
        return {"status": "success", "message": "知识图谱初始化成功", "nodes": len(nodes), "relations": len(relations)}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/api/knowledge/graph")
def get_graph():
    """获取完整知识图谱"""
    try:
        d = get_driver()
        if d is None:
            return {"status": "error", "message": "Neo4j数据库未连接"}
        with d.session() as session:
            nodes = session.run("""
                MATCH (n) 
                RETURN n.name as id, n.name as name, n.category as category, 
                       n.difficulty as difficulty, n.description as description,
                       n.frequency as frequency, n.formula as formula,
                       n.chapter as chapter
            """).data()
            links = session.run("""
                MATCH (a)-[r]->(b) 
                RETURN a.name as source, b.name as target, r.type as type
            """).data()
        return {"nodes": nodes, "links": links}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/api/knowledge/node/{node_name}")
def get_node_detail(node_name: str):
    """获取节点详情"""
    try:
        d = get_driver()
        if d is None:
            return {"status": "error", "message": "Neo4j数据库未连接"}
        with d.session() as session:
            # 获取节点信息
            node = session.run("""
                MATCH (n {name: $name})
                RETURN n.name as name, n.category as category, n.difficulty as difficulty,
                       n.description as description, n.frequency as frequency, n.formula as formula
            """, name=node_name).single()
            
            if not node:
                return {"status": "error", "message": "节点不存在"}
            
            # 获取前置知识点
            prerequisites = session.run("""
                MATCH (p)-[:前置]->(n {name: $name})
                RETURN p.name as name
            """, name=node_name).data()
            
            # 获取后续知识点
            successors = session.run("""
                MATCH (n {name: $name})-[:前置]->(s)
                RETURN s.name as name
            """, name=node_name).data()
            
            # 获取关联真题
            related_exams = session.run("""
                MATCH (n {name: $name})-[:真题对应]->(e)
                RETURN e.name as name
            """, name=node_name).data()
            
            # 获取关联题型
            related_types = session.run("""
                MATCH (n {name: $name})-[:题型对应]->(t)
                RETURN t.name as name
            """, name=node_name).data()
            
            # 从 SQLite 数据库获取关联的真题题目
            # 根据知识点名称查询关联真题
            related_questions = query_questions_by_knowledge_point(node_name, limit=3)
            
            return {
                "data": {
                    "name": node["name"],
                    "category": node["category"],
                    "difficulty": node["difficulty"],
                    "description": node["description"],
                    "frequency": node["frequency"] or 0,
                    "formula": node["formula"] or "",
                    "prerequisites": [p["name"] for p in prerequisites],
                    "successors": [s["name"] for s in successors],
                    "related_exams": [e["name"] for e in related_exams],
                    "related_types": [t["name"] for t in related_types],
                    "related_questions": related_questions
                }
            }
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/api/knowledge/chapters")
def get_chapters():
    """获取分类统计"""
    try:
        d = get_driver()
        if d is None:
            return {"status": "error", "message": "Neo4j数据库未连接"}
        with d.session() as session:
            result = session.run("""
                MATCH (n) 
                RETURN n.category as category, count(*) as count
            """).data()
        return {"chapters": result}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/api/knowledge/nodes")
def get_nodes():
    """获取所有节点"""
    try:
        d = get_driver()
        if d is None:
            return {"status": "error", "message": "Neo4j数据库未连接"}
        with d.session() as session:
            nodes = session.run("""
                MATCH (n) 
                RETURN n.name as name, n.category as category, 
                       n.difficulty as difficulty, n.description as description
            """).data()
        return {"data": nodes}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/api/knowledge/exams")
def get_exam_questions(category: str = None, year: int = None):
    """获取真题题目 - 从 SQLite 数据库查询"""
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    if category or year:
        # 根据分类或年份筛选
        sql = "SELECT * FROM exam_questions WHERE 1=1"
        params = []
        if category:
            sql += " AND (category LIKE ? OR knowledge_point LIKE ?)"
            params.extend([f'%{category}%', f'%{category}%'])
        if year:
            sql += " AND year = ?"
            params.append(year)
        sql += " ORDER BY year DESC"
        
        cursor.execute(sql, params)
    else:
        cursor.execute("SELECT * FROM exam_questions ORDER BY year DESC")
    
    questions = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"data": questions}

@app.get("/api/knowledge/exams/{category}")
def get_exam_by_category(category: str):
    """获取指定分类的真题"""
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM exam_questions 
        WHERE category LIKE ? OR knowledge_point LIKE ?
        ORDER BY year DESC
    ''', (f'%{category}%', f'%{category}%'))
    
    questions = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"data": questions}

# ============ 学习路径接口 ============

@app.get("/api/learning/path/{node}")
def get_learning_path(node: str):
    """获取学习路径"""
    try:
        d = get_driver()
        if d is None:
            return {"data": {"path": [node]}}
        with d.session() as session:
            # 使用 BFS 找到从基础到目标的最短路径
            result = session.run("""
                MATCH path = (start:Knowledge {category: '知识点'})
                -[:RELATION*1..10]->
                (end:Knowledge {name: $node})
                WHERE start.difficulty = 1
                RETURN path
                LIMIT 1
            """, node=node)
            
            record = result.single()
            if record and record['path']:
                nodes = list(record['path'].nodes)
                path = [n['name'] for n in nodes]
                return {"data": {"path": path}}
            else:
                # 如果找不到路径，返回简单的路径
                return {"data": {"path": [node]}}
    except Exception as e:
        return {"data": {"path": [node]}}

# ============ GNN 预测接口 ============

@app.post("/api/gnn/predict")
def predict_mastery(data: dict):
    """预测知识点掌握度"""
    node_name = data.get("node_name", "")
    try:
        d = get_driver()
        if d is None:
            return {"data": {"knowledge_point": node_name, "difficulty": 2}}
        with d.session() as session:
            # 获取节点信息
            result = session.run("""
                MATCH (n:Knowledge {name: $name})
                RETURN n.name as knowledge_point, n.difficulty as difficulty,
                       n.category as category, n.description as description
            """, name=node_name).single()
            
            if not result:
                return {"data": {"knowledge_point": node_name, "difficulty": 2, "category": "知识点"}}
            
            # 计算预估学习时间（小时）
            estimated_hours = result['difficulty'] * 2
            
            # 模拟掌握度预测
            import random
            predicted_mastery = round(random.uniform(0.3, 0.9), 2)
            
            return {
                "data": {
                    "knowledge_point": result['knowledge_point'],
                    "difficulty": result['difficulty'],
                    "category": result['category'],
                    "description": result.get('description', ''),
                    "predicted_mastery": predicted_mastery,
                    "importance_score": round(predicted_mastery * result['difficulty'] / 5, 2),
                    "estimated_hours": estimated_hours,
                    "recommendation": get_recommendation(result['difficulty'], predicted_mastery)
                }
            }
    except Exception as e:
        return {"data": {"knowledge_point": node_name, "difficulty": 2}}

def get_recommendation(difficulty, mastery):
    """获取推荐建议"""
    if mastery < 0.5:
        return f"该知识点难度较高({difficulty}级)，建议先巩固基础概念，多做练习题"
    elif mastery < 0.7:
        return "掌握程度一般，建议做一些提高题巩固理解"
    else:
        return "掌握较好，可以尝试做一些综合题提升能力"

@app.post("/api/gnn/recommend")
def get_recommend(data: dict):
    """获取个性化推荐"""
    try:
        d = get_driver()
        if d is None:
            return {"data": {"recommendations": []}}
        # 返回一些推荐知识点
        with d.session() as session:
            result = session.run("""
                MATCH (n:Knowledge {category: '知识点'})
                WHERE n.difficulty >= 2
                RETURN n.name as name, n.difficulty as difficulty
                ORDER BY n.difficulty DESC
                LIMIT 10
            """).data()
        
        return {
            "data": {
                "recommendations": [
                    {"knowledge_point": r['name'], "priority": 5 - r['difficulty'] + 1, "reason": "根据您的学习情况推荐"}
                    for r in result
                ]
            }
        }
    except Exception as e:
        return {"data": {"recommendations": []}}

# ============ 错题管理接口 ============

wrong_notes_db = []

@app.get("/api/wrong-notes")
def get_wrong_notes():
    """获取错题列表"""
    return {"data": wrong_notes_db}

@app.post("/api/wrong-notes")
def add_wrong_note(note: dict):
    """添加错题"""
    # 检查是否已存在相同题目（通过question_id或question内容）
    question_id = note.get("question_id")
    question_content = note.get("question", "")

    for existing in wrong_notes_db:
        # 通过 question_id 检查
        if question_id and existing.get("question_id") == question_id:
            return {"status": "exists", "message": "该题目已在错题本中"}
        # 通过题目内容检查（如果题目太长，只比较前100个字符）
        if question_content and len(question_content) > 10:
            existing_content = existing.get("question", "")
            if len(existing_content) > 10 and question_content[:100] == existing_content[:100]:
                return {"status": "exists", "message": "该题目已在错题本中"}

    # 创建新的错题记录
    wrong_note = {
        "id": len(wrong_notes_db) + 1,
        "question": note.get("question", ""),
        "knowledge_point": note.get("knowledge_point", ""),
        "error_type": note.get("error_type", ""),
        "correct_answer": note.get("correct_answer", ""),
        "explanation": note.get("explanation", ""),
        "user_answer": note.get("user_answer", ""),
        "source": note.get("source", ""),
        "question_id": question_id,
        "category": note.get("category", ""),
        "created_at": get_current_time()
    }
    wrong_notes_db.append(wrong_note)
    return {"status": "success", "message": "错题添加成功"}

@app.delete("/api/wrong-notes/{id}")
def delete_wrong_note(id: int):
    """删除错题"""
    global wrong_notes_db
    wrong_notes_db = [n for n in wrong_notes_db if n.get("id") != id]
    return {"status": "success"}

# ============ 诊断接口 ============

@app.get("/api/diagnosis/weak-points")
def get_weak_points():
    """获取薄弱点"""
    if not wrong_notes_db:
        # 返回默认薄弱点
        return {
            "data": {
                "weak_points": [
                    {"knowledge_point": "泰勒公式", "error_count": 3, "mastery_level": 0.3},
                    {"knowledge_point": "二重积分", "error_count": 2, "mastery_level": 0.5},
                    {"knowledge_point": "特征值与特征向量", "error_count": 2, "mastery_level": 0.55}
                ]
            }
        }
    
    # 统计错题
    from collections import Counter
    counts = Counter([n.get("knowledge_point") for n in wrong_notes_db])
    weak = [{"knowledge_point": k, "error_count": v, "mastery_level": max(0.3, 1 - v * 0.2)} 
            for k, v in counts.items()]
    return {"data": {"weak_points": weak}}

@app.get("/api/diagnosis/progress")
def get_progress():
    """获取学习进度"""
    return {
        "data": {
            "total_knowledge_points": 55,
            "mastered": 12,
            "learning": 15,
            "not_started": 28,
            "progress_rate": 22
        }
    }

# ============ API密钥配置 ============
class APIKeyStore:
    """API密钥存储"""
    _zhipu_key = ""
    
    @classmethod
    def set_zhipu_key(cls, key: str):
        cls._zhipu_key = key
        
    @classmethod
    def get_zhipu_key(cls) -> str:
        return cls._zhipu_key

@app.post("/api/config/zhipu-key")
def set_zhipu_api_key(data: Dict):
    """设置智谱API密钥"""
    key = data.get("api_key", "")
    if not key:
        return {"success": False, "message": "API密钥不能为空"}
    
    # 验证密钥格式 (智谱API Key可能是sk-开头或直接是ID格式)
    # if not key.startswith("sk-"):
    #     return {"success": False, "message": "密钥格式不正确，应以sk-开头"}
    
    APIKeyStore.set_zhipu_key(key)
    # 同步更新全局变量
    global ZHIPU_API_KEY
    ZHIPU_API_KEY = key
    
    return {"success": True, "message": "智谱API密钥设置成功"}

@app.get("/api/config/zhipu-key/status")
def get_zhipu_key_status():
    """获取智谱API密钥状态"""
    has_key = bool(ZHIPU_API_KEY)
    return {"configured": has_key}

# ============ 学习记录持久化 ============
# 使用内存存储（生产环境应使用Neo4j或SQL数据库）
user_study_records_db = []
study_sessions_db = []
daily_practice_db = []

class StudyRecord(BaseModel):
    knowledge_point: str
    action: str  # view/practice/test
    score: Optional[float] = None
    time_spent: Optional[int] = None  # 秒

class StudySession(BaseModel):
    session_type: str  # practice/exam/daily
    questions: List[Dict]
    answers: Optional[List[Dict]] = None
    score: Optional[float] = None
    time_used: Optional[int] = None
    completed: bool = False

@app.post("/api/study/record")
def add_study_record(record: StudyRecord):
    """记录学习行为"""
    user_study_records_db.append({
        "id": len(user_study_records_db) + 1,
        "timestamp": get_current_time(),
        **record.dict()
    })
    # 同时更新Neo4j中的掌握度
    d = get_driver()
    if d is not None:
        try:
            with d.session() as session:
                if record.action == "practice" and record.score is not None:
                    session.run(
                        "MATCH (k:知识点 {name: $name}) SET k.mastery = COALESCE(k.mastery, 0.5) + $score * 0.1",
                        name=record.knowledge_point,
                        score=(record.score - 50) / 100 if record.score else 0
                    )
        except:
            pass
    return {"status": "success", "message": "学习记录已保存"}

@app.get("/api/study/records")
def get_study_records(limit: int = 20):
    """获取学习记录"""
    return {"data": user_study_records_db[-limit:]}

@app.delete("/api/study/record/{id}")
def delete_study_record(id: int):
    """删除单条学习记录"""
    global user_study_records_db
    original_len = len(user_study_records_db)
    user_study_records_db = [r for r in user_study_records_db if r.get("id") != id]
    if len(user_study_records_db) < original_len:
        return {"status": "success", "message": "学习记录已删除"}
    return {"status": "error", "message": "记录不存在"}

@app.post("/api/study/records/batch-delete")
def batch_delete_study_records(ids: List[int]):
    """批量删除学习记录"""
    global user_study_records_db
    original_len = len(user_study_records_db)
    user_study_records_db = [r for r in user_study_records_db if r.get("id") not in ids]
    deleted_count = original_len - len(user_study_records_db)
    return {"status": "success", "message": f"已删除 {deleted_count} 条学习记录", "deleted": deleted_count}

@app.delete("/api/study/records/all")
def delete_all_study_records():
    """清空所有学习记录"""
    global user_study_records_db
    count = len(user_study_records_db)
    user_study_records_db = []
    return {"status": "success", "message": f"已清空 {count} 条学习记录", "deleted": count}

@app.get("/api/study/stats")
def get_study_stats():
    """获取学习统计数据（累计做题/做对/做错/正确率）"""
    if not user_study_records_db:
        return {"data": {"total_questions": 0, "correct_count": 0, "wrong_count": 0, "accuracy": 0}}
    # 只统计 practice 类型的记录
    practice_records = [r for r in user_study_records_db if r.get("action") == "practice"]
    total_questions = len(practice_records)
    correct_count = len([r for r in practice_records if r.get("score", 0) >= 60])
    wrong_count = total_questions - correct_count
    accuracy = round((correct_count / total_questions) * 100, 1) if total_questions > 0 else 0
    return {"data": {
        "total_questions": total_questions,
        "correct_count": correct_count,
        "wrong_count": wrong_count,
        "accuracy": accuracy
    }}

# ============ 智能问答 ============
@app.post("/api/ai/chat")
def ai_chat(question: Dict):
    """智能问答 - 基于智谱GLM大模型"""
    try:
        user_question = question.get("question", "")
        if not user_question:
            return {"data": {"answer": "请输入您的问题", "source": "local"}}
        print(f"收到问题: {user_question}")
        
        # 优先尝试使用智谱GLM大模型
        if ZHIPU_API_KEY:
            print("使用智谱GLM大模型回答...")
            llm_answer = call_zhipu_api(user_question)
            if llm_answer:
                return {"data": {"answer": llm_answer, "source": "glm"}}
            print("智谱API调用失败，使用本地知识库")
        
        # 回退到本地知识库
        print("使用本地知识库回答...")
    except Exception as e:
        print(f"智能问答出错: {e}")
        import traceback
        traceback.print_exc()
        return {"data": {"answer": "抱歉，服务暂时不可用，请稍后再试。", "source": "error"}}
    
    knowledge_base = {
        # 极限相关
        "极限": "极限是描述函数或数列随变量趋近某一点或无穷大时的行为。常用计算方法：\n1. 直接代入\n2. 洛必达法则（适用于0/0或∞/∞型）\n3. 泰勒展开\n4. 等价无穷小替换\n5. 两个重要极限：lim(x→0)sinx/x=1, lim(1+1/n)^n=e",
        "洛必达": "洛必达法则用于计算0/0或∞/∞型极限。\n使用条件：分子分母同时趋近于0或∞，且导数比极限存在。\n注意：验证条件后再使用！",
        "泰勒": "泰勒公式：f(x)=f(a)+f'(a)(x-a)+f''(a)/2!(x-a)^2+...+f^(n)(a)/n!(x-a)^n\n\n常用泰勒展开（麦克劳林）：\ne^x = 1+x+x²/2!+x³/3!+...\nsinx = x-x³/3!+x⁵/5!-...\ncosx = 1-x²/2!+x⁴/4!-...\nln(1+x) = x-x²/2+x³/3-...",
        "等价无穷小": "当x→0时常用的等价无穷小：\nsinx ~ x, tanx ~ x, arcsinx ~ x\nln(1+x) ~ x, e^x-1 ~ x\n1-cosx ~ x²/2, (1+x)^α-1 ~ αx",
        # 导数相关
        "导数": "导数描述函数在某一点处的瞬时变化率。\n几何意义：切线斜率\n定义：f'(x)=lim(Δx→0)[f(x+Δx)-f(x)]/Δx\n\n基本求导公式：\n(x^n)'=nx^(n-1)\n(sinx)'=cosx, (cosx)'=-sinx\n(e^x)'=e^x, (a^x)'=a^x·lna\n(lnx)'=1/x, (logax)'=1/(x·lna)",
        "微分": "微分是函数改变量的线性主部。\ndy = f'(x)dx\n\n几何意义：在x处，用切线近似代替曲线。\n可微与可导等价。",
        # 中值定理
        "中值定理": "微分中值定理包括：\n1. 罗尔定理：f(a)=f(b)⇒存在ξ使f'(ξ)=0\n2. 拉格朗日：存在ξ使f(b)-f(a)=f'(ξ)(b-a)\n3. 柯西：存在ξ使f'(ξ)/g'(ξ)=[f(b)-f(a)]/[g(b)-g(a)]",
        "拉格朗日": "拉格朗日中值定理：\n若f(x)在[a,b]连续，(a,b)可导，则存在ξ∈(a,b)使\nf(b)-f(a)=f'(ξ)(b-a)\n\n几何意义：曲线上存在切线平行于割线。",
        # 积分相关
        "积分": "积分是导数的逆运算。\n不定积分：求原函数F(x)，满足F'(x)=f(x)\n∫f(x)dx = F(x)+C\n\n定积分：求曲线下面积\n∫[a,b]f(x)dx = F(b)-F(a)",
        "换元积分": "换元积分法：\n1. 第一类：∫f(ax+b)dx = (1/a)F(ax+b)\n2. 第二类：令u=g(x)，∫f(g(x))g'(x)dx = ∫f(u)du",
        "分部积分": "分部积分公式：∫udv = uv - ∫vdu\n\n适用：被积函数为幂函数×指数/三角/对数函数\n口诀：幂指三角反幂指\n顺序：指数/三角 → 幂 → 对数/反三角",
        # 微分方程
        "微分方程": "微分方程包含未知函数及其导数的方程。\n\n一阶方程：\n1. 可分离变量：dy/dx=f(x)g(y) → 分离积分\n2. 齐次方程：dy/dx=f(y/x)\n3. 一阶线性：y'+P(x)y=Q(x)\n通解：y=e^(-∫Pdx)[∫Q·e^(∫Pdx)dx+C]\n\n二阶：二阶常系数齐次方程y''+py'+qy=0",
        "特征方程": "二阶常系数齐次微分方程y''+py'+qy=0的通解：\n1. 特征方程r²+pr+q=0有两个不等实根r1,r2：y=C₁e^(r1x)+C₂e^(r2x)\n2. 有两个相等实根r：y=(C₁+C₂x)e^(rx)\n3. 有共轭复根r=α±iβ：y=e^(αx)(C₁cosβx+C₂sinβx)",
        # 线性代数
        "行列式": "行列式是一个数值。\n2阶：|a b; c d| = ad-bc\n3阶：对角线法则\n\n性质：|A^T|=|A|, |AB|=|A||B|\n行列式=0 ⇔ 矩阵奇异（不可逆）",
        "矩阵": "矩阵是数表。\n运算：加减乘转置\n\n特殊矩阵：\n- 单位矩阵E：对角线为1，其余为0\n- 对角矩阵：只有对角线有非零元素\n- 逆矩阵：A^(-1)=A*/|A|，满足AA^(-1)=E",
        "秩": "矩阵的秩r(A)：线性无关的行（列）最大个数。\n\n性质：\nr(A)=r(A^T)\nr(AB)≤min(r(A),r(B))\nr(A+B)≤r(A)+r(B)\n若A可逆，r(AB)=r(B)",
        "向量": "向量线性相关：存在不全为零的数k1,...,kn，使k1α1+...+knαn=0\n线性无关：仅当所有k=0时才成立\n\n极大线性无关组：向量组中最多线性无关的向量构成的组",
        "线性方程组": "Ax=b的解的情况：\n1. r(A)≠r(A,b)：无解\n2. r(A)=r(A,b)=n：唯一解\n3. r(A)=r(A,b)<n：无穷多解\n\n齐次方程Ax=0有非零解⇔r(A)<n",
        # 特征值与二次型
        "特征值": "特征值满足Ax=λx，x≠0\n特征多项式：|A-λE|=0\n\n性质：\n1. 特征值之和=矩阵对角线元素之和(trace)\n2. 特征值之积=|A|\n3. A可逆⇔所有特征值≠0",
        "特征向量": "特征向量：满足Ax=λx的非零向量x\n\n求法：\n1. 解(A-λE)x=0\n2. 基础解系即为特征向量\n3. 不同特征值的特征向量线性无关",
        "相似矩阵": "矩阵相似：B=P^(-1)AP\n\n性质：\n1. 相似矩阵有相同的特征值\n2. 行列式、秩、trace相同\n3. 若A相似于对角矩阵Λ，则A可对角化",
        "对角化": "n阶矩阵A可对角化⇔A有n个线性无关的特征向量\n\n步骤：\n1. 求特征值λ1,...,λn\n2. 求特征向量x1,...,xn\n3. 构造可逆矩阵P=[x1,x2,...,xn]\n4. P^(-1)AP=diag(λ1,...,λn)",
        "二次型": "二次型：f=x^TAx（对称矩阵A）\n\n化标准形方法：\n1. 正交变换法：求A的特征值λi和正交特征向量\n2. 配方法\n\n正惯性指数：正特征值个数\n负惯性指数：负特征值个数",
        "正定": "正定二次型：∀x≠0，x^TAx>0\n\n充要条件：\n1. 所有特征值>0\n2. 所有顺序主子式>0\n3. 正惯性指数=n",
    }

    # 匹配关键词
    matched = []
    for key, value in knowledge_base.items():
        if key in user_question:
            matched.append((key, value))

    if matched:
        answer = f"【{matched[0][0]}】\n\n{matched[0][1]}\n\n"
        if len(matched) > 1:
            answer += "---其他相关---\n"
            for key, value in matched[1:]:
                answer += f"• {key}\n"
        answer += "\n建议结合真题练习巩固理解！"
    else:
        # 没匹配到，给出通用建议
        answer = """您好！我是考研数学二智能助教。

考研数学二包括：
• 高等数学：函数极限、一元微分学、一元积分学、多元微分学、常微分方程
• 线性代数：行列式、矩阵、向量、线性方程组、特征值与二次型

请告诉我您想了解的具体知识点，比如：
- "什么是洛必达法则"
- "怎么求矩阵的秩"
- "特征值怎么求"

我会为您详细解答！"""

    print(f"回答: {answer[:100]}...")  # 调试日志
    return {"data": {"answer": answer, "matched_topics": [k for k, _ in matched]}}

# ============ 真题练习模式 ============
@app.post("/api/practice/submit")
def submit_practice(session: StudySession):
    """提交练习答案"""
    session_id = len(study_sessions_db) + 1
    current_time = get_current_time()
    result = {
        "id": session_id,
        "timestamp": current_time,
        "session_type": session.session_type,
        "questions": session.questions,
        "answers": session.answers,
        "completed": True
    }

    # 计算得分
    if session.answers:
        correct = 0
        total = len(session.questions)
        for i, ans in enumerate(session.answers):
            if i < len(session.questions):
                q = session.questions[i]
                user_ans = ans.get("answer", "").strip().lower()
                correct_ans = str(q.get("answer", "")).strip().lower()
                if user_ans == correct_ans or correct_ans in user_ans:
                    correct += 1
        score = round(correct / total * 100, 1) if total > 0 else 0
        result["score"] = score

        # 记录学习
        for q in session.questions:
            user_ans = next((a.get("answer") for a in session.answers if a.get("question_id") == q.get("id")), "")
            is_correct = str(q.get("answer", "")).strip().lower() in user_ans.strip().lower()
            user_study_records_db.append({
                "id": len(user_study_records_db) + 1,
                "timestamp": current_time,
                "knowledge_point": q.get("category", "未知"),
                "action": "practice",
                "score": 100 if is_correct else 0
            })

    study_sessions_db.append(result)
    return {"data": result}

@app.get("/api/practice/history")
def get_practice_history(limit: int = 10):
    """获取练习历史"""
    history = [s for s in study_sessions_db if s.get("completed")]
    return {"data": history[-limit:]}

# ============ 考前模拟测试 ============
@app.get("/api/exam/generate")
def generate_exam(year: int = None, chapter: str = None, count: int = 10):
    """生成模拟试卷 - 从 SQLite 数据库查询"""
    import random

    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 筛选真题
    sql = "SELECT * FROM exam_questions WHERE 1=1"
    params = []
    if year:
        sql += " AND year = ?"
        params.append(year)
    if chapter:
        sql += " AND (category LIKE ? OR knowledge_point LIKE ?)"
        params.extend([f'%{chapter}%', f'%{chapter}%'])

    cursor.execute(sql, params)
    available_questions = [dict(row) for row in cursor.fetchall()]
    conn.close()

    # 随机抽取
    if len(available_questions) < count:
        count = len(available_questions)
    selected = random.sample(available_questions, count)

    # 转换为试卷格式
    exam_paper = {
        "title": f"{year or '全'}年考研数学二模拟卷",
        "total_score": count * 10,
        "time_limit": count * 15,
        "questions": [
            {
                "id": i + 1,
                "type": q.get("question_type", "解答题"),
                "content": q.get("content", ""),
                "score": 10,
                "year": q.get("year"),
                "category": q.get("category")
            }
            for i, q in enumerate(selected)
        ]
    }
    return {"data": exam_paper}

# ============ 每日一练 ============
@app.get("/api/daily/practice")
def get_daily_practice():
    """获取每日一练 - 从 SQLite 数据库查询"""
    from datetime import datetime

    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 基于日期选择不同题目，实现每日不同
    today = datetime.now().day

    # 获取所有分类
    cursor.execute("SELECT DISTINCT category FROM exam_questions")
    categories = [row['category'] for row in cursor.fetchall()]

    selected = []
    for i, cat in enumerate(categories[:3]):
        cursor.execute('''
            SELECT * FROM exam_questions 
            WHERE category = ? 
            ORDER BY year DESC
        ''', (cat,))
        cat_questions = [dict(row) for row in cursor.fetchall()]
        if cat_questions:
            idx = (today + i) % len(cat_questions)
            selected.append(cat_questions[idx])

    conn.close()

    return {"data": {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "title": "每日一练",
        "questions": [
            {
                "id": i + 1,
                "type": q.get("question_type"),
                "content": q.get("content"),
                "category": q.get("category"),
                "year": q.get("year")
            }
            for i, q in enumerate(selected)
        ]
    }}

@app.post("/api/daily/submit")
def submit_daily_practice(answers: Dict):
    """提交每日一练"""
    daily = answers.get("answers", [])
    # 这里简化处理，实际应该存储并返回详细解析
    correct_count = 0
    for ans in daily:
        if ans.get("is_correct"):
            correct_count += 1

    return {"data": {
        "completed": True,
        "correct": correct_count,
        "total": len(daily),
        "score": round(correct_count / len(daily) * 100, 1) if daily else 0
    }}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=9999)
