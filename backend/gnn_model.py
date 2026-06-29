"""
LightGCN 轻量化图神经网络模型
用于知识点掌握度预测和个性化习题推荐

注意：本模块在 PyTorch 不可用时使用 NumPy 实现简化版本
"""

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    from torch_geometric.nn import MessagePassing
    from torch_geometric.utils import add_self_loops, degree
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    import numpy as np

from typing import Dict, List, Tuple, Optional


if TORCH_AVAILABLE:
    # ==================== PyTorch 版本 ====================
    
    class LightGCNConv(MessagePassing):
        """LightGCN 卷积层"""
        def __init__(self):
            super(LightGCNConv, self).__init__(aggr='add')
        
        def forward(self, x, edge_index):
            edge_index, _ = add_self_loops(edge_index, num_nodes=x.size(0))
            row, col = edge_index
            deg = degree(col, x.size(0), dtype=x.dtype)
            deg_inv_sqrt = deg.pow(-0.5)
            deg_inv_sqrt[deg_inv_sqrt == float('inf')] = 0
            norm = deg_inv_sqrt[row] * deg_inv_sqrt[col]
            return self.propagate(edge_index, x=x, norm=norm)
        
        def message(self, x_j, norm):
            return norm.view(-1, 1) * x_j


    class LightGCNModel(nn.Module):
        """LightGCN 模型"""
        def __init__(self, num_nodes: int, embedding_dim: int = 32, num_layers: int = 2):
            super(LightGCNModel, self).__init__()
            
            self.num_nodes = num_nodes
            self.embedding_dim = embedding_dim
            
            self.node_embedding = nn.Embedding(num_nodes, embedding_dim)
            nn.init.normal_(self.node_embedding.weight, std=0.1)
            
            self.convs = nn.ModuleList([LightGCNConv() for _ in range(num_layers)])
            
            self.predict_layer = nn.Sequential(
                nn.Linear(embedding_dim * 2, embedding_dim),
                nn.ReLU(),
                nn.Dropout(0.2),
                nn.Linear(embedding_dim, 1),
                nn.Sigmoid()
            )
        
        def get_embedding(self, edge_index):
            x = self.node_embedding.weight
            embeddings = [x]
            for conv in self.convs:
                x = conv(x, edge_index)
                embeddings.append(x)
            return torch.mean(torch.stack(embeddings), dim=0)
        
        def forward(self, edge_index, user_node, item_nodes):
            embeddings = self.get_embedding(edge_index)
            user_embed = embeddings[user_node]
            item_embeds = embeddings[item_nodes]
            combined = torch.cat([
                user_embed.unsqueeze(0).expand(len(item_nodes), -1),
                item_embeds
            ], dim=1)
            return self.predict_layer(combined).squeeze()
        
        def predict_mastery(self, edge_index, node_id):
            embeddings = self.get_embedding(edge_index)
            return 0.5  # 默认值


    class GNNPredictor:
        """GNN 预测器"""
        def __init__(self, model_path: Optional[str] = None):
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
            self.model = None
            self.edge_index = None
            self.node_mapping = {}
        
        def load_graph_from_neo4j(self, nodes: List[Dict], edges: List[Dict]):
            self.node_mapping = {node['name']: idx for idx, node in enumerate(nodes)}
            num_nodes = len(nodes)
            
            edge_list = []
            for edge in edges:
                src = self.node_mapping.get(edge.get('source_name', ''))
                dst = self.node_mapping.get(edge.get('target_name', ''))
                if src is not None and dst is not None:
                    edge_list.append([src, dst])
            
            if edge_list:
                self.edge_index = torch.tensor(edge_list, dtype=torch.long).t().contiguous()
            else:
                self.edge_index = torch.zeros((2, 0), dtype=torch.long)
            
            self.model = LightGCNModel(num_nodes=num_nodes, embedding_dim=32, num_layers=2).to(self.device)
            
            if self.edge_index.size(1) > 0:
                self.edge_index = self.edge_index.to(self.device)
            
            return self.model
        
        def predict_knowledge_mastery(self, knowledge_point: str) -> Dict:
            node_id = self.node_mapping.get(knowledge_point)
            if node_id is None:
                return {"error": "知识点不存在"}
            
            return {
                "knowledge_point": knowledge_point,
                "mastery_level": 0.5,
                "recommendation": "建议加强练习"
            }
        
        def recommend_exercises(self, user_mastery: Dict[str, float], top_k: int = 5) -> List[Dict]:
            recommendations = []
            for kp, mastery in user_mastery.items():
                if mastery < 0.7:
                    recommendations.append({
                        "knowledge_point": kp,
                        "priority": round(1 - mastery, 2),
                        "reason": f"您对'{kp}'的掌握度为{int(mastery*100)}%"
                    })
            return sorted(recommendations, key=lambda x: x['priority'], reverse=True)[:top_k]

else:
    # ==================== NumPy 简化版本 ====================
    
    class LightGCNModel:
        """简化版 LightGCN (NumPy)"""
        def __init__(self, num_nodes: int, embedding_dim: int = 32, num_layers: int = 2):
            self.num_nodes = num_nodes
            self.embedding_dim = embedding_dim
            # 随机初始化嵌入
            np.random.seed(42)
            self.embeddings = np.random.randn(num_nodes, embedding_dim) * 0.1
        
        def get_embedding(self, edge_index):
            """简化的图卷积：使用邻域平均"""
            if edge_index is None or len(edge_index) == 0:
                return self.embeddings
            
            embeddings = [self.embeddings.copy()]
            
            for _ in range(2):  # 2层卷积
                new_embeddings = self.embeddings.copy()
                for src, dst in edge_index:
                    if src < self.num_nodes and dst < self.num_nodes:
                        new_embeddings[dst] += self.embeddings[src]
                
                # 归一化
                counts = np.bincount([e[1] for e in edge_index], minlength=self.num_nodes)
                counts = np.maximum(counts, 1)
                new_embeddings = new_embeddings / counts[:, np.newaxis]
                embeddings.append(new_embeddings)
                self.embeddings = new_embeddings
            
            return np.mean(embeddings, axis=0)
        
        def predict_mastery(self, edge_index, node_id):
            """预测掌握度"""
            if edge_index is None or len(edge_index) == 0:
                return 0.5
            
            # 基于节点度的简化预测
            out_degrees = np.bincount([e[0] for e in edge_index], minlength=self.num_nodes)
            in_degrees = np.bincount([e[1] for e in edge_index], minlength=self.num_nodes)
            
            total_degree = out_degrees[node_id] + in_degrees[node_id]
            # 度越高越重要，重要性越高需要越多学习
            mastery = 1.0 - min(total_degree / 20.0, 0.8)
            return max(0.1, mastery)


    class GNNPredictor:
        """简化版 GNN 预测器 (NumPy)"""
        def __init__(self, model_path: Optional[str] = None):
            self.model = None
            self.edge_index = None
            self.node_mapping = {}
        
        def load_graph_from_neo4j(self, nodes: List[Dict], edges: List[Dict]):
            self.node_mapping = {node['name']: idx for idx, node in enumerate(nodes)}
            
            edge_list = []
            for edge in edges:
                src = self.node_mapping.get(edge.get('source_name', ''))
                dst = self.node_mapping.get(edge.get('target_name', ''))
                if src is not None and dst is not None:
                    edge_list.append([src, dst])
            
            self.edge_index = edge_list
            self.model = LightGCNModel(num_nodes=len(nodes), embedding_dim=32)
            
            return self.model
        
        def predict_knowledge_mastery(self, knowledge_point: str) -> Dict:
            node_id = self.node_mapping.get(knowledge_point)
            if node_id is None:
                return {"error": "知识点不存在"}
            
            mastery = self.model.predict_mastery(self.edge_index, node_id)
            
            return {
                "knowledge_point": knowledge_point,
                "mastery_level": round(mastery, 3),
                "recommendation": "优先学习" if mastery < 0.5 else "巩固提升" if mastery < 0.8 else "已掌握"
            }
        
        def recommend_exercises(self, user_mastery: Dict[str, float], top_k: int = 5) -> List[Dict]:
            recommendations = []
            for kp, mastery in user_mastery.items():
                if mastery < 0.7:
                    recommendations.append({
                        "knowledge_point": kp,
                        "priority": round(1 - mastery, 2),
                        "reason": f"您对'{kp}'的掌握度为{int(mastery*100)}%，建议优先练习"
                    })
            return sorted(recommendations, key=lambda x: x['priority'], reverse=True)[:top_k]


# ==================== 共用函数 ====================

def simple_gnn_predict(edge_index: List[List[int]], 
                       node_features: List[List[float]],
                       node_names: List[str],
                       target_node: str) -> Dict:
    """
    简化版 GNN 预测（基于图结构特征）
    """
    if not TORCH_AVAILABLE:
        np = np
    
    num_nodes = len(node_names)
    
    # 构建邻接表
    adj = [[] for _ in range(num_nodes)]
    for src, dst in edge_index:
        if src < num_nodes and dst < num_nodes:
            adj[src].append(dst)
            adj[dst].append(src)
    
    # 找到目标节点
    try:
        target_idx = node_names.index(target_node)
    except ValueError:
        return {"error": "节点不存在"}
    
    # 计算图结构特征
    in_degree = len([e for e in edge_index if e[1] == target_idx])
    out_degree = len([e for e in edge_index if e[0] == target_idx])
    degree = in_degree + out_degree
    
    # 邻居节点平均特征
    neighbors = adj[target_idx]
    if neighbors and node_features:
        neighbor_features = [node_features[n] for n in neighbors if n < len(node_features)]
        avg_feature = np.mean(neighbor_features, axis=0).tolist() if neighbor_features else [0] * len(node_features[0])
    else:
        avg_feature = [0] * len(node_features[0]) if node_features else [0]
    
    # 预测
    difficulty = node_features[target_idx][0] if node_features else 0.5
    importance = degree / max(1, len(edge_index)) if edge_index else 0
    mastery = 1 - difficulty * 0.5 - importance * 0.3
    
    return {
        "node_name": target_node,
        "difficulty": round(difficulty, 2),
        "importance": round(importance, 2),
        "degree": degree,
        "in_degree": in_degree,
        "out_degree": out_degree,
        "predicted_mastery": round(max(0, min(1, mastery)), 2),
        "learning_time_estimate": int(10 + difficulty * 20),
        "neighbor_features": avg_feature[:3]
    }


def get_recommendation_reason(knowledge_point: str, 
                               mastery: float,
                               wrong_notes: List[Dict]) -> str:
    """生成推荐理由（可解释性）"""
    reasons = []
    
    if mastery < 0.4:
        reasons.append(f"您对'{knowledge_point}'的掌握程度较低")
    elif mastery < 0.7:
        reasons.append(f"'{knowledge_point}'还需要进一步巩固")
    else:
        reasons.append(f"您对'{knowledge_point}'已经基本掌握")
    
    related_wrong = [wn for wn in wrong_notes if knowledge_point in wn.get('knowledge_points', '')]
    if related_wrong:
        reasons.append(f"您在该知识点上有 {len(related_wrong)} 道错题")
    
    return "，".join(reasons) + "，建议优先学习。"
