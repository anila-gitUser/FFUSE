from config.paths import get_test_results_dir, get_merged_results_path
"""
Graph 2: Overall Resilience Metrics - LAMMPS vs ResNet-50
Three metrics side-by-side: Crash Rate, Silent Failure, Data Integrity
Reads data from /home/anila/test_results folder
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from data_loader import (
    load_test_results, get_overall_crash_rate, 
    get_silent_failure_rate, get_data_integrity_rate
)

C_LAMMPS  = "#CECBF6"   # light purple (LAMMPS/HPC)
C_RESNET  = "#F7C1C1"   # light red (ResNet-50/AI)
C_BG      = "#FEFDFB"   # very light background
C_GRID    = "#E8E5DC"   # pale gray grid
C_TEXT    = "#444841"   # dark gray text
C_BORDER  = "#5F5E5A"   # dark gray border
C_WIN     = "#534AB7"   # accent (dark purple)

# ── Load data from test results ──────────────────────────────────
data = load_test_results()
lammps_crash, resnet_crash = get_overall_crash_rate(data)
lammps_silent, resnet_silent = get_silent_failure_rate(data)
lammps_integrity, resnet_integrity = get_data_integrity_rate(data)

metrics       = ["Crash Rate", "Silent Corruption\nDetection Rate",
                 "Data Integrity\nRate"]
lammps_vals   = [lammps_crash, lammps_silent, lammps_integrity]
resnet_vals   = [resnet_crash, resnet_silent, resnet_integrity]
winner_labels = ["LAMMPS\nwins ↓" if lammps_crash < resnet_crash else "ResNet\nwins ↓",
                 "Tie" if abs(lammps_silent - resnet_silent) < 1 else ("LAMMPS\nwins ↓" if lammps_silent < resnet_silent else "ResNet\nwins ↓"),
                 "LAMMPS\nwins ↑" if lammps_integrity > resnet_integrity else "ResNet\nwins ↑"]

x     = np.arange(len(metrics))
width = 0.32

fig, ax = plt.subplots(figsize=(11, 7))
fig.patch.set_facecolor(C_BG)
ax.set_facecolor(C_BG)

bars1 = ax.bar(x - width / 2, lammps_vals, width,
               label="LAMMPS (HPC)",
               color=C_LAMMPS, edgecolor=C_BORDER,
               linewidth=0.8, zorder=3)
bars2 = ax.bar(x + width / 2, resnet_vals, width,
               label="ResNet-50 (AI)",
               color=C_RESNET, edgecolor=C_BORDER,
               linewidth=0.8, zorder=3)

for bar in list(bars1) + list(bars2):
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width() / 2.0,
            h + 0.9, f"{h:.1f}%",
            ha='center', va='bottom',
            fontsize=11, color=C_TEXT, fontweight='bold')

# winner annotations
win_colors = [C_LAMMPS, C_WIN, C_LAMMPS]
for i, (label, color) in enumerate(
        zip(winner_labels, win_colors)):
    ax.text(i, max(lammps_vals[i], resnet_vals[i]) + 7.5,
            label, ha='center', va='bottom',
            fontsize=9, color=color, fontweight='bold')

ax.set_xlabel("Resilience Metric",
              fontsize=13, color=C_TEXT, labelpad=10)
ax.set_ylabel("Rate (%)",
              fontsize=13, color=C_TEXT, labelpad=10)
# ax.set_title(
#     "Overall Resilience Comparison: LAMMPS vs ResNet-50",
#     fontsize=15, color=C_TEXT, fontweight='bold', pad=14)
ax.set_xticks(x)
ax.set_xticklabels(metrics, fontsize=12, color=C_TEXT)
ax.set_ylim(0, 110)
ax.yaxis.set_major_formatter(
    mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax.tick_params(colors=C_TEXT)
ax.grid(axis='y', color=C_GRID, linestyle='--',
        linewidth=0.9, zorder=0)
ax.set_axisbelow(True)
for sp in ax.spines.values():
    sp.set_edgecolor(C_BORDER)

ax.legend(fontsize=12, framealpha=1.0,
          facecolor=C_BG, edgecolor=C_BORDER,
          labelcolor=C_TEXT)

plt.tight_layout()
plt.savefig("graphs/graph2_overall_comparison.png",
            dpi=300, bbox_inches='tight', facecolor=C_BG)
plt.savefig("graphs/graph2_overall_comparison.pdf",
            bbox_inches='tight', facecolor=C_BG)
print("✓  graph2_overall_comparison  saved")
plt.close()
