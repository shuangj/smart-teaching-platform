# 智能教学平台后端服务

## 简介
基于 FastAPI + Neo4j + PyTorch Geometric 的后端服务，提供知识图谱管理、GNN 模型推理等功能。

## 环境要求
- Python 3.8+
- Neo4j 4.4+

## 安装依赖
```bash
pip install -r requirements.txt
```

## 启动服务
```bash
# 方式一：直接运行
python main.py

# 方式二：使用 uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API 文档
启动后访问 http://localhost:8000/docs 查看 Swagger API 文档

## 主要功能模块
- 知识图谱节点和关系管理
- GNN 模型训练和推理
- 学习路径推荐
- 智能问答接口
