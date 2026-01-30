import numpy as np
import pandas as pd

def simulate_run(row):
    """More realistic surrogate TTC with noise"""
    ego_ms = row['ego_speed_kmh'] / 3.6
    npc_ms = row['npc_speed_kmh'] / 3.6
    dist_m = row['cut_in_distance_m']
    
    # Relative speed + perception noise
    rel_speed_ms = (ego_ms - npc_ms) + np.random.normal(0, 0.8)
    
    if rel_speed_ms <= 0.3:
        ttc = 999.0
        ttc_adjusted = 999.0
        collision = False
        near_miss = False
    else:
        ttc = dist_m / rel_speed_ms
        ttc_adjusted = ttc + np.random.normal(0.4, 0.25)
        collision = ttc_adjusted < 1.2 and np.random.random() < 0.6
        near_miss = 1.2 <= ttc_adjusted < 1.8
    
    return {
        'ttc': round(max(0.1, ttc), 2),
        'ttc_adjusted': round(ttc_adjusted, 2),
        'collision': collision,
        'near_miss': near_miss,
        'pass': not collision and ttc >= 1.5
    }

def evaluate_scenarios(scenarios_df):
    results = [simulate_run(row) for _, row in scenarios_df.iterrows()]
    df_results = pd.DataFrame(results)
    df_results = pd.concat([scenarios_df.reset_index(drop=True), df_results], axis=1)
    
    df_results['speed_bin'] = pd.cut(df_results['ego_speed_kmh'], bins=15)
    df_results['dist_bin']  = pd.cut(df_results['cut_in_distance_m'], bins=12)
    
    return df_results

def compute_coverage(df_results):
    hist, x_edges, y_edges = np.histogram2d(
        df_results['ego_speed_kmh'],
        df_results['cut_in_distance_m'],
        bins=(20, 20)
    )
    coverage_pct = (hist > 0).mean() * 100
    
    gaps = []
    for i in range(len(x_edges)-1):
        for j in range(len(y_edges)-1):
            if hist[i,j] == 0:
                gaps.append({
                    'speed_range': f"{x_edges[i]:.0f}–{x_edges[i+1]:.0f} km/h",
                    'dist_range': f"{y_edges[j]:.0f}–{y_edges[j+1]:.0f} m",
                    'count': 0
                })
    
    return round(coverage_pct, 1), pd.DataFrame(gaps)