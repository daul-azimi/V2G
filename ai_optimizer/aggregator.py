import numpy as np
from datetime import datetime, timedelta
from ai_optimizer.gnn_model import GNNChargerOptimizer
from ai_optimizer.drl_agent import DRLAgent
import json

class HierarchicalAggregator:
    def __init__(self, config):
        self.config = config
        self.num_chargers = config['aggregator']['num_chargers']
        self.max_total_power = config['aggregator']['max_total_power']
        
        self.gnn_optimizer = GNNChargerOptimizer(
            num_chargers=self.num_chargers,
            hidden_dim=config['ai_model']['gnn_hidden_dim']
        )
        
        state_dim = self.num_chargers * 3 + 3
        action_dim = self.num_chargers
        self.drl_agent = DRLAgent(
            state_dim=state_dim,
            action_dim=action_dim,
            hidden_dim=128,
            lr=config['ai_model']['learning_rate'],
            gamma=config['ai_model']['discount_factor']
        )
        
        self.current_state = None
        self.last_actions = None
        self.episode_rewards = []
        
    def prepare_charger_states(self, chargers, evs):
        charger_states = []
        for charger in chargers:
            ev = next((e for e in evs if e['charger_id'] == charger['id']), None)
            
            if ev:
                try:
                    departure = datetime.fromisoformat(ev['departure_time'])
                    time_to_departure = (departure - datetime.now()).total_seconds() / 60
                except:
                    time_to_departure = 480
                
                state = {
                    'power': charger['current_power'],
                    'soc': ev['current_soc'],
                    'time_to_departure': max(0, time_to_departure),
                    'grid_load': 0.5,
                    'pos_x': charger.get('grid_position_x', 0),
                    'pos_y': charger.get('grid_position_y', 0)
                }
            else:
                state = {
                    'power': 0,
                    'soc': 0,
                    'time_to_departure': 0,
                    'grid_load': 0.5,
                    'pos_x': charger.get('grid_position_x', 0),
                    'pos_y': charger.get('grid_position_y', 0)
                }
            
            charger_states.append(state)
        
        return charger_states
    
    def prepare_drl_state(self, chargers, evs):
        state = []
        total_power = 0
        
        for charger in chargers:
            ev = next((e for e in evs if e['charger_id'] == charger['id']), None)
            
            if ev:
                try:
                    departure = datetime.fromisoformat(ev['departure_time'])
                    time_to_departure = (departure - datetime.now()).total_seconds() / 60
                except:
                    time_to_departure = 480
                
                soc = ev['current_soc']
                target_soc = ev.get('target_soc', 80)
                energy_demand = (target_soc - soc) / 100.0 * ev['battery_capacity']
                
                state.extend([soc / 100.0, time_to_departure / 720.0, energy_demand / 100.0])
                total_power += charger['current_power']
            else:
                state.extend([0, 0, 0])
        
        grid_load = np.random.uniform(0.3, 0.8)
        grid_price = np.random.uniform(0.5, 1.5)
        normalized_total = total_power / self.max_total_power
        
        state.extend([grid_load, grid_price, normalized_total])
        
        return np.array(state)
    
    def optimize_charging(self, chargers, evs, training=True):
        charger_states = self.prepare_charger_states(chargers, evs)
        gnn_embeddings = self.gnn_optimizer.get_embeddings(charger_states)
        
        drl_state = self.prepare_drl_state(chargers, evs)
        action = self.drl_agent.select_action(drl_state, add_noise=training)
        
        power_setpoints = self.drl_agent.scale_action(
            action,
            min_power=self.config['charging']['min_power'],
            max_power=self.config['charging']['max_power']
        )
        
        for i, ev in enumerate(evs):
            if ev['current_soc'] < self.config['charging']['v2g_min_soc']:
                power_setpoints[i] = max(0, power_setpoints[i])
        
        total_requested = np.sum(np.abs(power_setpoints))
        if total_requested > self.max_total_power:
            power_setpoints = power_setpoints * (self.max_total_power / total_requested)
        
        if training and self.current_state is not None:
            reward = self.drl_agent.compute_reward(self.current_state, self.last_actions, drl_state)
            self.drl_agent.replay_buffer.push(
                self.current_state,
                self.last_actions,
                reward,
                drl_state,
                False
            )
            self.episode_rewards.append(reward)
            
            actor_loss, critic_loss = self.drl_agent.update(batch_size=32)
        
        self.current_state = drl_state
        self.last_actions = action
        
        return power_setpoints
    
    def get_optimization_status(self):
        avg_reward = np.mean(self.episode_rewards[-100:]) if self.episode_rewards else 0
        
        return {
            'avg_reward': float(avg_reward),
            'total_episodes': len(self.episode_rewards),
            'replay_buffer_size': len(self.drl_agent.replay_buffer),
            'exploration_noise': self.drl_agent.noise_scale
        }
    
    def generate_setpoints_dict(self, chargers, power_setpoints):
        setpoints = {}
        for i, charger in enumerate(chargers):
            mode = 'charging' if power_setpoints[i] >= 0 else 'v2g'
            setpoints[charger['charger_id']] = {
                'power': float(power_setpoints[i]),
                'current': float(power_setpoints[i] / 400),
                'mode': mode,
                'timestamp': datetime.now().isoformat()
            }
        return setpoints