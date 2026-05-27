"""
Graph 2: Overall Resilience Metrics - LAMMPS vs ResNet-50
Three metrics side-by-side: Crash Rate, Silent Failure, Data Integrity
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

C_LAMMPS  = "#2392b7"
C_RESNET  = "#767879"
C_BG      = "#ffffff"
C_GRID    = "#a7d0de"
C_TEXT    = "#014156"
C_BORDER  = "#014156"
C_WIN     = "#44a3c2"   # accent for "winner" annotation

metrics       = ["Crash Rate", "Silent\nFailure Rate",
                 "Data Integrity\nRate"]
lammps_vals   = [65.4, 15.4, 19.2]
resnet_vals   = [80.8, 15.4,  3.8]
winner_labels = ["LAMMPS\nwins ↓", "Tie", "LAMMPS\nwins ↑"]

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
ax.set_title(
    "Overall Resilience Comparison: LAMMPS vs ResNet-50",
    fontsize=15, color=C_TEXT, fontweight='bold', pad=14)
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
