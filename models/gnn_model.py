import torch
import torch.nn.functional as F
from torch_geometric.nn import GCNConv
from torch_geometric.data import Data

class KnowledgeGraphGNN(torch.nn.Module):
    """知识图谱图神经网络模型"""
    
    def __init__(self, num_node_features, hidden_channels=64, num_classes=10):
        super(KnowledgeGraphGNN, self).__init__()
        self.conv1 = GCNConv(num_node_features, hidden_channels)
        self.conv2 = GCNConv(hidden_channels, num_classes)
        
    def forward(self, data):
        x, edge_index = data.x, data.edge_index
        
        # 第一层卷积 + ReLU + Dropout
        x = self.conv1(x, edge_index)
        x = F.relu(x)
        x = F.dropout(x, p=0.5, training=self.training)
        
        # 第二层卷积
        x = self.conv2(x, edge_index)
        
        return F.log_softmax(x, dim=1)

if __name__ == "__main__":
    # 模型测试
    model = KnowledgeGraphGNN(num_node_features=10, hidden_channels=64, num_classes=5)
    print("知识图谱GNN模型创建成功！")
    print(model)
