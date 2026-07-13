from config.paths import get_test_results_dir, get_merged_results_path
"""
Graph 3: FIORE Scores - LAMMPS vs ResNet-50 (Overall Workload Scores)
Horizontal bar for easy reading on poster
Reads data from /home/anila/test_results folder
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from data_loader import load_test_results, get_fiore_stats

C_LAMMPS  = "#CECBF6"   # light purple (LAMMPS/HPC)
C_RESNET  = "#F7C1C1"   # light red (ResNet-50/AI)
C_BG      = "#FEFDFB"   # very light background
C_GRID    = "#E8E5DC"   # pale gray grid
C_TEXT    = "#444841"   # dark gray text
C_BORDER  = "#5F5E5A"   # dark gray border

# ── Load data from test results ──────────────────────────────────
data = load_test_results()

# Only overall workload FIORE scores
workloads = ["LAMMPS (HPC)", "ResNet-50 (AI)"]
lammps_stats = get_fiore_stats(data, 'lammps')
resnet_stats = get_fiore_stats(data, 'resnet50')
lammps_fiore = lammps_stats['fiore_score']
resnet_fiore = resnet_stats['fiore_score']

x     = np.arange(len(workloads))
width = 0.6

fig, ax = plt.subplots(figsize=(8, 6))
fig.patch.set_facecolor(C_BG)
ax.set_facecolor(C_BG)

fiore_values = [lammps_fiore, resnet_fiore]
colors = [C_LAMMPS, C_RESNET]
max_fiore = max(fiore_values) * 1.15
if max_fiore < 0.25:
    max_fiore = 0.25

# background severity bands on a 0-1 style scale
optimal_threshold = 0.33
moderate_threshold = 0.66
ax.axhspan(0.0, optimal_threshold, alpha=0.08, color='green',
           zorder=0, label='_nolegend_')
ax.axhspan(optimal_threshold, moderate_threshold, alpha=0.08, color='orange',
           zorder=0, label='_nolegend_')
ax.axhspan(moderate_threshold, max_fiore, alpha=0.08, color='red',
           zorder=0, label='_nolegend_')

ax.text(0.5, optimal_threshold * 0.45, "OPTIMAL", fontsize=10,
     color='green',  fontstyle='italic', ha='center', fontweight='bold')
ax.text(0.5, (optimal_threshold + moderate_threshold) / 2.0, "MODERATE",
     fontsize=10, color='darkorange', fontstyle='italic', ha='center', fontweight='bold')
ax.text(0.5, moderate_threshold + (max_fiore - moderate_threshold) * 0.35,
     "CRITICAL", fontsize=10, color='red', fontstyle='italic', ha='center', fontweight='bold')

bars = ax.bar(x, fiore_values, width,
              color=colors, edgecolor=C_BORDER,
              linewidth=1.2, zorder=3)

for bar, value, stats in zip(bars, fiore_values, [lammps_stats, resnet_stats]):
    label_offset = max_fiore * 0.02
    ax.text(bar.get_x() + bar.get_width() / 2.0,
            value + label_offset,
            f"{value:.3f}\n({stats['failures_without_info']}/{stats['total_tests']})\n95% CI [{stats['ci_lower']:.3f}, {stats['ci_upper']:.3f}]",
            ha='center', va='bottom',
            fontsize=9, color=C_TEXT, fontweight='bold', linespacing=1.15)

ax.set_xlabel("",
              fontsize=12, color=C_TEXT, labelpad=10)
ax.set_ylabel("FIORE Score  (0 = perfect)",
              fontsize=13, color=C_TEXT, labelpad=10)
ax.set_title(
#     "LAMMPS vs ResNet-50: Overall Resilience Comparison\n"
    "Lower FIORE Score = More Fault-Tolerant",
    fontsize=14, color=C_TEXT, fontweight='bold', pad=15)
ax.set_xticks(x)
ax.set_xticklabels(workloads, fontsize=13, color=C_TEXT,
                   fontweight='bold')
ax.set_ylim(0, max_fiore)
ax.tick_params(colors=C_TEXT, labelsize=11)
ax.grid(axis='y', color=C_GRID, linestyle='--',
        linewidth=0.8, zorder=0)
ax.set_axisbelow(True)
for sp in ax.spines.values():
    sp.set_edgecolor(C_BORDER)

ax.set_xlim(-0.6, 1.6)

plt.tight_layout()
plt.savefig("graphs/graph3_fiore_scores.png",
            dpi=300, bbox_inches='tight', facecolor=C_BG)
plt.savefig("graphs/graph3_fiore_scores.pdf",
            bbox_inches='tight', facecolor=C_BG)
print("✓  graph3_fiore_scores  saved")
plt.close()
