# 基于知识图谱和图神经网络的智能教学平台

## 项目简介
本系统基于知识图谱和图神经网络技术，构建智能化教学平台，提供知识点关联分析、学习路径推荐、智能问答等功能。

## 技术栈
- **图数据库**: Neo4j
- **GNN 框架**: PyTorch Geometric (PyG)
- **后端**: Python + FastAPI
- **前端**: Vue3 + Element Plus

## 项目结构
```
.
├── backend/           # 后端服务
├── frontend/          # 前端界面
├── models/            # GNN 模型
└── data/              # 数据文件
```

## 快速开始

### 后端启动
```bash
cd backend
pip install -r requirements.txt
python main.py
```

### 前端启动
```bash
cd frontend
npm install
npm run dev
```

## 环境要求
- Python 3.8+
- Node.js 16+
- Neo4j 4.4+
