import streamlit as st
import pandas as pd
import plotly.express as px
from scenario_generator import generate_cut_in_scenarios
from evaluator import evaluate_scenarios, compute_coverage
import numpy as np

st.set_page_config(page_title="Advanced Static V&V Dashboard", layout="wide")

st.title("Verification & Validation Dashboard ")
# st.caption("")

# ── Sidebar Controls ────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Controls")
    num_scenarios = st.slider("Number of Scenarios", 200, 8000, 2000, step=200)
    seed = st.number_input("Random Seed", 0, 9999, 42)
    
    st.subheader("ODD Filter (post-generation)")
    weather_filter = st.multiselect("Weather", ["sunny", "rain", "fog"], default=["sunny", "rain", "fog"])
    time_filter    = st.multiselect("Time of Day", ["day", "night"], default=["day", "night"])
    
    generate_button = st.button("Generate & Evaluate", type="primary")

# ── Pipeline ────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner="Generating high-quality scenarios...")
def run_pipeline(n, seed_val):
    # Seed for reproducibility
    np.random.seed(seed_val)
    scenarios = generate_cut_in_scenarios(n)
    results   = evaluate_scenarios(scenarios)
    coverage, gaps = compute_coverage(results)
    return scenarios, results, coverage, gaps

if generate_button or 'results' not in st.session_state:
    with st.spinner(f"Generating {num_scenarios:,} scenarios using LHS..."):
        _, results, coverage_pct, gaps = run_pipeline(num_scenarios, seed)
        st.session_state['results'] = results
        st.session_state['coverage'] = coverage_pct
        st.session_state['gaps'] = gaps

# Apply ODD filters
if 'results' in st.session_state:
    df = st.session_state['results'].copy()
    
    # Filter
    mask = (
        df['weather'].isin(weather_filter) &
        df['time_of_day'].isin(time_filter)
    )
    df_filtered = df[mask]
    
    if df_filtered.empty:
        st.warning("No scenarios match the selected ODD filters.")
        st.stop()
    
    # ── Main Dashboard ──────────────────────────────────────────────────────
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Scenarios", f"{len(df_filtered):,}")
    col2.metric("Coverage", f"{st.session_state['coverage']}%", help="2D parameter space coverage")
    col3.metric("Pass Rate", f"{df_filtered['pass'].mean():.1%}")
    col4.metric("Collisions", df_filtered['collision'].sum(), 
                delta=f"{df_filtered['near_miss'].sum()} near-misses")

    tab1, tab2, tab3, tab4 = st.tabs(["📊 Coverage", "🔗 Relationships", "📋 Results", "⚠️ Gaps"])

    with tab1:
        st.subheader("Parameter Space Coverage Heatmap")
        fig_heat = px.density_heatmap(
            df_filtered,
            x="ego_speed_kmh", y="cut_in_distance_m",
            color_continuous_scale="Viridis_r",
            title="Coverage Density (darker = better covered)",
            labels={"ego_speed_kmh": "Ego Speed (km/h)", "cut_in_distance_m": "Cut-in Distance (m)"}
        )
        st.plotly_chart(fig_heat, use_container_width=True)

    with tab2:
        st.subheader("Parallel Coordinates – Parameter Interactions")
        fig_para = px.parallel_coordinates(
            df_filtered.sample(min(3000, len(df_filtered))),  # sample for performance
            color="ttc",
            dimensions=['ego_speed_kmh', 'cut_in_distance_m', 'npc_speed_kmh', 'ttc', 'cut_in_angle_deg'],
            color_continuous_scale=px.colors.diverging.Tealrose_r,
            color_continuous_midpoint=1.5,
            labels={
                "ego_speed_kmh": "Ego Speed",
                "cut_in_distance_m": "Distance",
                "npc_speed_kmh": "NPC Speed",
                "ttc": "TTC (s)",
                "cut_in_angle_deg": "Angle"
            }
        )
        st.plotly_chart(fig_para, use_container_width=True)

    with tab3:
        st.subheader("Detailed Results (showing first 1,000 rows)")
        cols_show = ['scenario_id', 'ego_speed_kmh', 'cut_in_distance_m', 'npc_speed_kmh',
                     'weather', 'time_of_day', 'ttc', 'ttc_adjusted', 'pass', 'collision', 'near_miss']
        st.dataframe(df_filtered[cols_show].head(1000).style.format({
            'ttc': "{:.2f}", 'ttc_adjusted': "{:.2f}"
        }), use_container_width=True)

    with tab4:
        st.subheader("Detected Coverage Gaps")
        if not st.session_state['gaps'].empty:
            st.dataframe(st.session_state['gaps'])
        else:
            st.success("No major gaps detected in this sample!")

    # Download
    st.download_button(
        "⬇️ Download Full Results (CSV)",
        df_filtered.to_csv(index=False).encode('utf-8'),
        file_name=f"vnv_results_{len(df_filtered)}scen.csv",
        mime="text/csv",
        help="Contains all generated + evaluated data"
    )