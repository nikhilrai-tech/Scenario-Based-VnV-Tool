from scipy.stats import qmc
import numpy as np
import pandas as pd

def generate_cut_in_scenarios(num_scenarios=1000):
    """
    High-tech version: Latin Hypercube Sampling for better coverage
    """
    np.random.seed(42)
    
    if num_scenarios < 2:
        num_scenarios = 2  # LHS ke liye kam se kam 2 samples chahiye

    # Latin Hypercube – 4 continuous parameters
    sampler = qmc.LatinHypercube(d=4)
    sample = sampler.random(n=num_scenarios)          # shape: (n, 4)

    # Scale har column separately (2D array pass kar rahe hain)
    ego_speed_kmh     = qmc.scale(sample[:, [0]],  40, 120)[:, 0]
    cut_in_distance_m = qmc.scale(sample[:, [1]],   5,  30)[:, 0]
    cut_in_angle_deg  = qmc.scale(sample[:, [2]], -45,  45)[:, 0]
    npc_rel_speed     = qmc.scale(sample[:, [3]], -25,  15)[:, 0]

    data = {
        'scenario_id': range(1, num_scenarios + 1),
        'ego_speed_kmh': ego_speed_kmh,
        'cut_in_distance_m': cut_in_distance_m,
        'cut_in_angle_deg': cut_in_angle_deg,
        'npc_speed_kmh': ego_speed_kmh + npc_rel_speed,
        'weather': np.random.choice(['sunny', 'rain', 'fog'], num_scenarios, p=[0.6, 0.3, 0.1]),
        'time_of_day': np.random.choice(['day', 'night'], num_scenarios, p=[0.7, 0.3]),
    }
    
    df = pd.DataFrame(data)
    df['npc_speed_kmh'] = df['npc_speed_kmh'].clip(lower=0, upper=140)
    
    # Realistic constraint
    df = df[df['cut_in_distance_m'] > (df['ego_speed_kmh'] * 0.08)]
    
    return df.round(2)