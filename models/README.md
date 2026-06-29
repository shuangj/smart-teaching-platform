# 图神经网络模型

## 简介
基于 PyTorch Geometric 的知识图谱神经网络模型，用于学习路径推荐和知识点关联分析。

## 模型类型
- GCN（图卷积网络）
- GAT（图注意力网络）
- GraphSAGE

## 模型使用
```python
from models.gnn_model import KnowledgeGraphGNN

# 创建模型
model = KnowledgeGraphGNN(num_node_features=10, hidden_channels=64, num_classes=5)

# 训练和推理
# ... 具体实现
```

## 依赖
- torch
- torch-geometric
