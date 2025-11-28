import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
from collections import deque
import random

class DRLActor(nn.Module):
    def __init__(self, state_dim, action_dim, hidden_dim=128):
        super(DRLActor, self).__init__()
        self.fc1 = nn.Linear(state_dim, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        self.fc3 = nn.Linear(hidden_dim, action_dim)
        
    def forward(self, state):
        x = torch.relu(self.fc1(state))
        x = torch.relu(self.fc2(x))
        x = torch.tanh(self.fc3(x))
        return x

class DRLCritic(nn.Module):
    def __init__(self, state_dim, action_dim, hidden_dim=128):
        super(DRLCritic, self).__init__()
        self.fc1 = nn.Linear(state_dim + action_dim, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        self.fc3 = nn.Linear(hidden_dim, 1)
        
    def forward(self, state, action):
        x = torch.cat([state, action], dim=1)
        x = torch.relu(self.fc1(x))
        x = torch.relu(self.fc2(x))
        x = self.fc3(x)
        return x

class ReplayBuffer:
    def __init__(self, capacity=10000):
        self.buffer = deque(maxlen=capacity)
    
    def push(self, state, action, reward, next_state, done):
        self.buffer.append((state, action, reward, next_state, done))
    
    def sample(self, batch_size):
        batch = random.sample(self.buffer, batch_size)
        state, action, reward, next_state, done = zip(*batch)
        return (np.array(state), np.array(action), np.array(reward), 
                np.array(next_state), np.array(done))
    
    def __len__(self):
        return len(self.buffer)

class DRLAgent:
    def __init__(self, state_dim=12, action_dim=3, hidden_dim=128, lr=0.001, gamma=0.99):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.gamma = gamma
        self.tau = 0.005
        
        self.actor = DRLActor(state_dim, action_dim, hidden_dim).to(self.device)
        self.actor_target = DRLActor(state_dim, action_dim, hidden_dim).to(self.device)
        self.actor_target.load_state_dict(self.actor.state_dict())
        
        self.critic = DRLCritic(state_dim, action_dim, hidden_dim).to(self.device)
        self.critic_target = DRLCritic(state_dim, action_dim, hidden_dim).to(self.device)
        self.critic_target.load_state_dict(self.critic.state_dict())
        
        self.actor_optimizer = optim.Adam(self.actor.parameters(), lr=lr)
        self.critic_optimizer = optim.Adam(self.critic.parameters(), lr=lr*2)
        
        self.replay_buffer = ReplayBuffer(capacity=10000)
        self.noise_scale = 0.1
        
    def select_action(self, state, add_noise=True):
        state = torch.FloatTensor(state).unsqueeze(0).to(self.device)
        self.actor.eval()
        with torch.no_grad():
            action = self.actor(state).cpu().numpy()[0]
        self.actor.train()
        
        if add_noise:
            noise = np.random.normal(0, self.noise_scale, size=action.shape)
            action = action + noise
        
        action = np.clip(action, -1, 1)
        return action
    
    def scale_action(self, action, min_power=0, max_power=50):
        scaled = []
        for a in action:
            if a >= 0:
                power = min_power + (max_power - min_power) * a
            else:
                power = max_power * a
            scaled.append(power)
        return np.array(scaled)
    
    def compute_reward(self, state, action, next_state):
        socs = [next_state[i*3] for i in range(3)]
        times = [next_state[i*3 + 1] for i in range(3)]
        demands = [next_state[i*3 + 2] for i in range(3)]
        grid_price = next_state[10]
        
        soc_reward = sum([min(soc / 100.0, 1.0) for soc in socs]) / 3
        total_power = abs(action).sum()
        power_penalty = -0.01 * total_power
        
        v2g_reward = 0
        for i, act in enumerate(action):
            if act < 0 and socs[i] > 50:
                v2g_reward += abs(act) * grid_price * 0.1
        
        balance_reward = -0.05 * np.std(action)
        
        total_reward = soc_reward + power_penalty + v2g_reward + balance_reward
        return total_reward
    
    def update(self, batch_size=64):
        if len(self.replay_buffer) < batch_size:
            return 0, 0
        
        state, action, reward, next_state, done = self.replay_buffer.sample(batch_size)
        
        state = torch.FloatTensor(state).to(self.device)
        action = torch.FloatTensor(action).to(self.device)
        reward = torch.FloatTensor(reward).unsqueeze(1).to(self.device)
        next_state = torch.FloatTensor(next_state).to(self.device)
        done = torch.FloatTensor(done).unsqueeze(1).to(self.device)
        
        with torch.no_grad():
            next_action = self.actor_target(next_state)
            target_q = self.critic_target(next_state, next_action)
            target_q = reward + (1 - done) * self.gamma * target_q
        
        current_q = self.critic(state, action)
        critic_loss = nn.MSELoss()(current_q, target_q)
        
        self.critic_optimizer.zero_grad()
        critic_loss.backward()
        self.critic_optimizer.step()
        
        actor_action = self.actor(state)
        actor_loss = -self.critic(state, actor_action).mean()
        
        self.actor_optimizer.zero_grad()
        actor_loss.backward()
        self.actor_optimizer.step()
        
        self._soft_update(self.actor, self.actor_target)
        self._soft_update(self.critic, self.critic_target)
        
        return actor_loss.item(), critic_loss.item()
    
    def _soft_update(self, source, target):
        for target_param, param in zip(target.parameters(), source.parameters()):
            target_param.data.copy_(
                target_param.data * (1.0 - self.tau) + param.data * self.tau
            )