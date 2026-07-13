from config.paths import get_test_results_dir, get_merged_results_path
"""
Graph 1: Crash Rate by Fault Phase - LAMMPS vs ResNet-50
LAMMPS  = #2392b7 (blue)
ResNet-50 = #767879 (dark grey)
Reads data from /home/anila/test_results folder
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from data_loader import load_test_results, get_crash_rates_by_phase, get_phase_display_labels

# ── Color palette (from LaTeX paper - light shades) ──────────────────────────────────────────────────
C_LAMMPS    = "#CECBF6"   # light purple (LAMMPS/HPC)
C_RESNET    = "#F7C1C1"   # light red (ResNet-50/AI)
C_BG        = "#FEFDFB"   # very light background
C_GRID      = "#E8E5DC"   # pale gray grid
C_TEXT      = "#444841"   # dark gray text
C_BORDER    = "#5F5E5A"   # dark gray border
C_HIGHLIGHT = "#534AB7"   # accent (dark purple)

# ── Load data from test results ──────────────────────────────────
data = load_test_results()
_, lammps_crash, resnet_crash = get_crash_rates_by_phase(data)
phases = get_phase_display_labels()

x     = np.arange(len(phases))
width = 0.35

# ── Figure ──────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(14, 8))
fig.patch.set_facecolor(C_BG)
ax.set_facecolor(C_BG)

bars1 = ax.bar(x - width / 2, lammps_crash, width,
               label="LAMMPS (HPC)",
               color=C_LAMMPS,
               edgecolor=C_BORDER, linewidth=0.8, zorder=3)
bars2 = ax.bar(x + width / 2, resnet_crash, width,
               label="ResNet-50 (AI)",
               color=C_RESNET,
               edgecolor=C_BORDER, linewidth=0.8, zorder=3)

# value labels
for bar in list(bars1) + list(bars2):
    h = bar.get_height()
    if h > 0:
        ax.text(bar.get_x() + bar.get_width() / 2.0,
                h + 1.5,
                f"{h:.0f}%",
                ha='center', va='bottom',
                fontsize=9, color=C_TEXT, fontweight='bold')

# average dashed lines
lammps_avg = np.mean(lammps_crash)
resnet_avg = np.mean(resnet_crash)

ax.axhline(lammps_avg, color=C_LAMMPS, linestyle='--',
           linewidth=1.8, zorder=2, alpha=0.85)
ax.axhline(resnet_avg, color=C_RESNET,  linestyle='--',
           linewidth=1.8, zorder=2, alpha=0.85)
ax.text(6.55, lammps_avg + 2, f"LAMMPS avg {lammps_avg:.1f}%",
        fontsize=8.5, color=C_LAMMPS,
        fontstyle='italic', fontweight='bold')
ax.text(6.55, resnet_avg + 2, f"ResNet avg {resnet_avg:.1f}%",
        fontsize=8.5, color=C_RESNET,
        fontstyle='italic', fontweight='bold')

# styling
ax.set_xlabel("Fault Injection Phase",
              fontsize=13, color=C_TEXT, labelpad=10)
ax.set_ylabel("Crash Rate (%)",
              fontsize=13, color=C_TEXT, labelpad=10)
#ax.set_title(
#    "Crash Rate by Fault Phase: LAMMPS vs ResNet-50",
#    fontsize=15, color=C_TEXT, fontweight='bold', pad=14)
ax.set_xticks(x)
ax.set_xticklabels(phases, fontsize=10.5, color=C_TEXT)
ax.set_ylim(0, 125)
ax.yaxis.set_major_formatter(
    mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax.tick_params(colors=C_TEXT)
ax.grid(axis='y', color=C_GRID, linestyle='--',
        linewidth=0.9, zorder=0)
ax.set_axisbelow(True)
for sp in ax.spines.values():
    sp.set_edgecolor(C_BORDER)

legend = ax.legend(fontsize=12, framealpha=1.0,
                   facecolor=C_BG, edgecolor=C_BORDER,
                   labelcolor=C_TEXT, loc='upper right')
legend.get_frame().set_linewidth(1.0)

plt.tight_layout()
plt.savefig("graphs/graph1_crash_rate_by_phase.png",
            dpi=300, bbox_inches='tight', facecolor=C_BG)
plt.savefig("graphs/graph1_crash_rate_by_phase.pdf",
            bbox_inches='tight', facecolor=C_BG)
print("✓  graph1_crash_rate_by_phase  saved")
plt.close()
