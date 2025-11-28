import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GCNConv, global_mean_pool
from torch_geometric.data import Data, Batch
import numpy as np

class ChargingGNN(nn.Module):
    """
    Graph Neural Network for modeling spatial dependencies between EV chargers
    """
    def __init__(self, input_dim=4, hidden_dim=64, output_dim=32, num_layers=3):
        super(ChargingGNN, self).__init__()
        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.output_dim = output_dim
        
        self.conv1 = GCNConv(input_dim, hidden_dim)
        self.conv_layers = nn.ModuleList([
            GCNConv(hidden_dim, hidden_dim) for _ in range(num_layers - 1)
        ])
        self.conv_out = GCNConv(hidden_dim, output_dim)
        
        self.batch_norms = nn.ModuleList([
            nn.BatchNorm1d(hidden_dim) for _ in range(num_layers)
        ])
    
    def forward(self, data):
        x, edge_index, batch = data.x, data.edge_index, data.batch
        
        x = self.conv1(x, edge_index)
        x = self.batch_norms[0](x)
        x = F.relu(x)
        x = F.dropout(x, p=0.2, training=self.training)
        
        for i, conv in enumerate(self.conv_layers):
            x = conv(x, edge_index)
            x = self.batch_norms[i + 1](x)
            x = F.relu(x)
            x = F.dropout(x, p=0.2, training=self.training)
        
        x = self.conv_out(x, edge_index)
        return x

class GNNChargerOptimizer:
    def __init__(self, num_chargers=3, hidden_dim=64):
        self.num_chargers = num_chargers
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        self.model = ChargingGNN(
            input_dim=4,
            hidden_dim=hidden_dim,
            output_dim=32,
            num_layers=3
        ).to(self.device)
        
        self.optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001)
    
    def create_graph_data(self, charger_states):
        node_features = []
        positions = []
        
        for state in charger_states:
            features = [
                state.get('power', 0) / 50.0,
                state.get('soc', 50) / 100.0,
                state.get('time_to_departure', 480) / 720.0,
                state.get('grid_load', 0.5)
            ]
            node_features.append(features)
            positions.append([state.get('pos_x', 0), state.get('pos_y', 0)])
        
        x = torch.tensor(node_features, dtype=torch.float)
        
        edge_index = []
        for i in range(len(charger_states)):
            for j in range(len(charger_states)):
                if i != j:
                    edge_index.append([i, j])
        
        edge_index = torch.tensor(edge_index, dtype=torch.long).t().contiguous()
        batch = torch.zeros(len(charger_states), dtype=torch.long)
        
        data = Data(x=x, edge_index=edge_index, batch=batch)
        return data.to(self.device)
    
    def get_embeddings(self, charger_states):
        self.model.eval()
        with torch.no_grad():
            graph_data = self.create_graph_data(charger_states)
            embeddings = self.model(graph_data)
        return embeddings.cpu().numpy()