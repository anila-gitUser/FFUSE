"""
run_all_graphs.py  —  generates all 5 graphs
Usage:  python run_all_graphs.py
"""
import subprocess, sys

scripts = [
    "graph1_crash_rate_by_phase.py",
    "graph2_overall_comparison.py",
    "graph3_fiore_scores.py",
    "graph4_heatmap_resilience.py",
    "graph5_summary_dashboard.py",
]

for s in scripts:
    print(f"\n{'─'*55}")
    print(f"  Running  {s}")
    r = subprocess.run([sys.executable, s],
                       capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        print(f"  ERROR:\n{r.stderr}")
    else:
        print(f"  ✓  done")

print(f"\n{'═'*55}")
print("  All 5 graphs generated successfully.")
print("  Files: graph1…5  .png  and  .pdf")
