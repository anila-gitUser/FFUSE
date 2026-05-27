"""
Graph 1: Crash Rate by Fault Phase - LAMMPS vs ResNet-50
LAMMPS  = #2392b7 (blue)
ResNet-50 = #767879 (dark grey)
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

# ── Color palette ──────────────────────────────────────────────
C_LAMMPS    = "#2392b7"   # blue  (from palette)
C_RESNET    = "#767879"   # dark grey (from palette)
C_BG        = "#ffffff"   # white background for clarity
C_GRID      = "#a7d0de"   # pale blue grid
C_TEXT      = "#014156"   # dark teal text
C_BORDER    = "#014156"   # dark teal border
C_HIGHLIGHT = "#0283ad"   # accent for annotations

# ── Data ────────────────────────────────────────────────────────
phases = [
    "Baseline",
    "Short\nI/O",
    "Cascading",
    "Delayed\nInj.",
    "Errors",
    "Transient",
    "Silent\nCorrupt.",
]

lammps_crash = [0.0,  25.0,  66.7, 100.0, 100.0, 100.0,  0.0]
resnet_crash = [0.0, 100.0, 100.0, 100.0, 100.0, 100.0,  0.0]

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
ax.axhline(65.4, color=C_LAMMPS, linestyle='--',
           linewidth=1.8, zorder=2, alpha=0.85)
ax.axhline(80.8, color=C_RESNET,  linestyle='--',
           linewidth=1.8, zorder=2, alpha=0.85)
ax.text(6.55, 67.0, "LAMMPS avg 65.4%",
        fontsize=8.5, color=C_LAMMPS,
        fontstyle='italic', fontweight='bold')
ax.text(6.55, 82.5, "ResNet avg 80.8%",
        fontsize=8.5, color=C_RESNET,
        fontstyle='italic', fontweight='bold')

# styling
ax.set_xlabel("Fault Injection Phase",
              fontsize=13, color=C_TEXT, labelpad=10)
ax.set_ylabel("Crash Rate (%)",
              fontsize=13, color=C_TEXT, labelpad=10)
ax.set_title(
    "Crash Rate by Fault Phase: LAMMPS vs ResNet-50",
    fontsize=15, color=C_TEXT, fontweight='bold', pad=14)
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
