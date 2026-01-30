from scenario_generator import generate_cut_in_scenarios, save_scenarios
from evaluator import evaluate_scenarios, compute_coverage

if __name__ == "__main__":
    print("Static V&V Pipeline - Console Mode")
    n = int(input("Enter number of scenarios (default 1000): ") or 1000)
    
    scenarios = generate_cut_in_scenarios(n)
    save_scenarios(scenarios)
    
    results = evaluate_scenarios(scenarios)
    coverage, gaps = compute_coverage(results)
    
    print(f"\nCoverage: {coverage:.2f}%")
    print(f"Collisions: {results['collision'].sum()}")
    print("\nTop Gaps:")
    print(gaps.head(10))
    
    print("\nRun 'streamlit run dashboard.py' for UI dashboard!")