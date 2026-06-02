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
from data_loader import load_test_results, calculate_fiore_score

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
lammps_fiore = calculate_fiore_score(data, 'lammps')
resnet_fiore = calculate_fiore_score(data, 'resnet50')

x     = np.arange(len(workloads))
width = 0.6

fig, ax = plt.subplots(figsize=(8, 6))
fig.patch.set_facecolor(C_BG)
ax.set_facecolor(C_BG)

# background severity bands
ax.axhspan(-0.5, 0.05,  alpha=0.08, color='green',
           zorder=0, label='_nolegend_')
ax.axhspan(0.05,  0.12, alpha=0.08, color='orange',
           zorder=0, label='_nolegend_')
ax.axhspan(0.12,  0.25, alpha=0.08, color='red',
           zorder=0, label='_nolegend_')

ax.text(0.5, -0.0, "OPTIMAL", fontsize=10,
     color='green',  fontstyle='italic', ha='center', fontweight='bold')
ax.text(0.5, 0.09, "MODERATE", fontsize=10,
     color='darkorange', fontstyle='italic', ha='center', fontweight='bold')
ax.text(0.5, 0.20, "CRITICAL", fontsize=10,
     color='red',    fontstyle='italic', ha='center', fontweight='bold')

fiore_values = [lammps_fiore, resnet_fiore]
colors = [C_LAMMPS, C_RESNET]

bars = ax.bar(x, fiore_values, width,
              color=colors, edgecolor=C_BORDER,
              linewidth=1.2, zorder=3)

for bar, value in zip(bars, fiore_values):
    ax.text(bar.get_x() + bar.get_width() / 2.0,
            value + 0.008,
            f"{value:.3f}",
            ha='center', va='bottom',
            fontsize=12, color=C_TEXT, fontweight='bold')

ax.set_xlabel("",
              fontsize=12, color=C_TEXT, labelpad=10)
ax.set_ylabel("FIORE Score  (0 = perfect)",
              fontsize=13, color=C_TEXT, labelpad=10)
ax.set_title(
    "LAMMPS vs ResNet-50: Overall Resilience Comparison\n"
    "(Lower FIORE Score = More Fault-Tolerant)",
    fontsize=14, color=C_TEXT, fontweight='bold', pad=15)
ax.set_xticks(x)
ax.set_xticklabels(workloads, fontsize=13, color=C_TEXT,
                   fontweight='bold')
ax.set_ylim(0, 0.25)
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
