from config.paths import get_test_results_dir, get_merged_results_path
"""
LAMMPS vs ResNet-50 Radar Chart - Resilience Profile
Fixed to show proper spider web visualization

Radar chart is not optimal for comparing overall resilience due to:
1. Inconsistent Data Methodology:

The radar chart calculates unweighted average of survival rates (each phase counts equally = 53.6% LAMMPS avg)
Other graphs use weighted overall crash rate (by test count = 53.8% LAMMPS crash)
These don't align because phases have different numbers of tests
2. Not Using data_loader Module:

This script directly loads JSON while all other graphs use the data_loader module
This creates a maintenance inconsistency
3. Radar Chart May Not Be Optimal:

Half the phases have identical values (0% survival for both workloads):
Error Codes: both 0%
Cascading: both 0%
Transient: both 0%
Only 2 phases show clear differentiation (Short I/O, Delayed Injection)
Radar charts work best when most axes show variation

Recommendation:
1. Refactor to use data_loader for consistency
2. Consider alternative visualizations (e.g., heatmap, grouped bar chart) that better show differences across all phases
3. If keeping radar, ensure data is weighted properly and consider adding

"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import json
from pathlib import Path

# Color scheme (from LaTeX paper - light shades)
C_LAMMPS  = "#CECBF6"      # Light purple for LAMMPS (HPC)
C_RESNET  = "#F7C1C1"      # Light red for ResNet-50 (AI)
C_BG      = "#FEFDFB"      # Very light background
C_GRID    = "#E8E5DC"      # Pale gray grid
C_TEXT    = "#444841"      # Dark gray text
C_BORDER  = "#5F5E5A"      # Dark gray border

# Load test results
results_file = Path(str(get_merged_results_path()))
with open(results_file, 'r') as f:
    data = json.load(f)

results = data.get('test_results', [])

# Phase mapping for radar chart
categories = [
    "Baseline",
    "Error Codes", 
    "Short I/O",
    "Transient",
    "Cascading",
    "Delayed Inj.",
    "Silent Detect.",
]

phase_mapping = {
    'baseline': 'Baseline',
    'errors': 'Error Codes', 
    'short_io': 'Short I/O',
    'transient': 'Transient',
    'cascading': 'Cascading',
    'delayed_injection': 'Delayed Inj.',
    'silent_corruption': 'Silent Detect.'
}

# Extract data for each workload
lammps_survival = []
resnet_survival = []

for phase_key, category in phase_mapping.items():
    # LAMMPS data
    lammps_phase = [r for r in results if r.get('workload_type') == 'lammps' and r.get('phase') == phase_key]
    lammps_count = len(lammps_phase)
    lammps_crashes = sum(1 for r in lammps_phase if r.get('application_crashed'))
    lammps_crash_rate = (lammps_crashes / lammps_count * 100) if lammps_count > 0 else 0
    lammps_survival.append(100 - lammps_crash_rate)
    
    # ResNet-50 data
    resnet_phase = [r for r in results if r.get('workload_type') == 'resnet50' and r.get('phase') == phase_key]
    resnet_count = len(resnet_phase)
    resnet_crashes = sum(1 for r in resnet_phase if r.get('application_crashed'))
    resnet_crash_rate = (resnet_crashes / resnet_count * 100) if resnet_count > 0 else 0
    resnet_survival.append(100 - resnet_crash_rate)

# Calculate radar chart angles
N = len(categories)
angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
angles += angles[:1]  # Complete the circle

# Add first element to close the loops
lammps_plot = lammps_survival + lammps_survival[:1]
resnet_plot = resnet_survival + resnet_survival[:1]

# Create radar chart
fig = plt.figure(figsize=(10, 10))
ax = fig.add_subplot(111, polar=True)

fig.patch.set_facecolor(C_BG)

# Plot LAMMPS
ax.plot(angles, lammps_plot,
        color=C_LAMMPS, linewidth=3.5,
        linestyle='solid', label="LAMMPS (HPC)", zorder=3)
ax.fill(angles, lammps_plot,
        color=C_LAMMPS, alpha=0.35, zorder=2)

# Plot ResNet-50
ax.plot(angles, resnet_plot,
        color=C_RESNET, linewidth=3.5,
        linestyle='solid', label="ResNet-50 (AI)", zorder=3)
ax.fill(angles, resnet_plot,
        color=C_RESNET, alpha=0.25, zorder=2)

# Add markers at data points
ax.scatter(angles[:-1], lammps_survival,
           color=C_LAMMPS, s=80, zorder=4, edgecolor='white', linewidth=1.5)
ax.scatter(angles[:-1], resnet_survival,
           color=C_RESNET, s=80, zorder=4, edgecolor='white', linewidth=1.5)

# Configure axes - Spider web grid
ax.set_xticks(angles[:-1])
ax.set_xticklabels(categories, fontsize=13,
                   color=C_TEXT, fontweight='bold')
ax.set_ylim(0, 110)

# Create concentration lines (spider web effect)
ax.set_yticks([20, 40, 60, 80, 100])
ax.set_yticklabels(["20%", "40%", "60%", "80%", "100%"],
                   fontsize=10, color=C_BORDER)

# Configure spider web grid
ax.grid(color=C_GRID, linestyle='--', linewidth=1.0, alpha=0.6)
ax.spines['polar'].set_visible(False)

# Configure outer circular spines manually for spider web effect
for i in range(20, 101, 20):
    ax.plot(angles, [i] * len(angles), color=C_GRID, linestyle='-', linewidth=0.8, alpha=0.4)

# Add title
ax.set_title(
    "Resilience Profile: LAMMPS vs ResNet-50\n"
    "Based on Fault Injection Testing Results\n"
    "(Survival Rate = 100 − Crash Rate)",
    fontsize=15, color=C_TEXT, fontweight='bold', pad=35, y=1.08)

# Configure legend
ax.legend(loc='upper right',
          bbox_to_anchor=(1.3, 1.15),
          fontsize=12, framealpha=1.0,
          facecolor=C_BG, edgecolor=C_BORDER,
          labelcolor=C_TEXT, fancybox=True, shadow=True)

# Add statistical summary text
lammps_avg_survival = np.mean(lammps_survival)
resnet_avg_survival = np.mean(resnet_survival)
winner = "LAMMPS" if lammps_avg_survival > resnet_avg_survival else "ResNet-50"
margin = abs(lammps_avg_survival - resnet_avg_survival)

stats_text = (
    f"{winner} more robust (+{margin:.1f}% margin)\n"
    f"LAMMPS avg survival: {lammps_avg_survival:.1f}%\n"
    f"ResNet-50 avg survival: {resnet_avg_survival:.1f}%"
)

# Place stats in x-y coordinates (not polar)
plt.figtext(0.5, 0.05, stats_text,
            ha='center', va='top',
            fontsize=11, color=C_TEXT,
            bbox=dict(boxstyle='round,pad=0.7', facecolor='#f0f8fb', 
                       edgecolor=C_GRID, alpha=0.9))

plt.tight_layout()

# Save in multiple formats
plt.savefig("graphs/graph4_radar_resilience.png",
            dpi=300, bbox_inches='tight', facecolor=C_BG)
plt.savefig("graphs/graph4_radar_resilience.pdf",
            bbox_inches='tight', facecolor=C_BG)

print("✓ LAMMPS vs ResNet-50 radar chart generated")
print(f"  LAMMPS survival rates: {lammps_survival}")
print(f"  ResNet-50 survival rates: {resnet_survival}")
print(f"  Winner: {winner} ({margin:.1f}% margin)")
print("  Files saved: graph4_radar_resilience.png and graph4_radar_resilience.pdf")

plt.close()