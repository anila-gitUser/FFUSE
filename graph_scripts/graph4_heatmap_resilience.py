from config.paths import get_test_results_dir, get_merged_results_path
"""
graph4_heatmap_resilience.py  (REPLACES radar chart)
Heatmap: crash rate per phase per workload
Reads data from /home/anila/test_results folder
Colors: Light purple (LAMMPS/HPC), Light red (ResNet-50/AI)
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np
from data_loader import load_test_results, get_crash_rates_by_phase

C_BG     = "#FEFDFB"   # very light background
C_TEXT   = "#444841"   # dark gray text
C_BORDER = "#5F5E5A"   # dark gray border

# ── Color scheme for heatmap ────────────────────────────────────────────────
C_LAMMPS_DATA = "#CECBF6"   # light purple (LAMMPS/HPC)
C_RESNET_DATA = "#F7C1C1"   # light red (ResNet-50/AI)

# ── Load data from test results ──────────────────────────────────
data_json = load_test_results()
phases_keys, lammps_crash, resnet_crash = get_crash_rates_by_phase(data_json)

phases = [
    "Baseline",
    "Short I/O",
    "Cascading",
    "Delayed Inj.",
    "Errors",
    "Transient",
    "Silent Corrupt.",
]

# Matrix: rows = workloads, cols = phases
data = np.array([lammps_crash, resnet_crash])

workloads = ["LAMMPS\n(HPC)", "ResNet-50\n(AI)"]

# ── Custom colormap: white → blue → dark red ────────────────────
# 0% = white (safe), 50% = amber, 100% = dark red (critical)
cmap = mcolors.LinearSegmentedColormap.from_list(
    "resilience",
    [
        "#ffffff",   # 0%   - safe
        "#a7d0de",   # 25%  - low risk
        "#f4b942",   # 50%  - moderate
        "#e06c2a",   # 75%  - high risk
        "#c0392b",   # 100% - critical
    ]
)

fig, ax = plt.subplots(figsize=(14, 5))
fig.patch.set_facecolor(C_BG)
ax.set_facecolor(C_BG)

im = ax.imshow(data, cmap=cmap, vmin=0, vmax=100,
               aspect='auto')

# ── Cell annotations ─────────────────────────────────────────────
for row in range(len(workloads)):
    for col in range(len(phases)):
        val = data[row, col]
        # choose white or dark text based on cell brightness
        text_color = C_TEXT if val < 55 else "white"
        label = f"{val:.0f}%"

        # special label for silent corruption
        if phases[col] == "Silent Corrupt." and val == 0.0:
            label = "0%\n(corrupted)"
            text_color = C_TEXT

        ax.text(col, row, label,
                ha='center', va='center',
                fontsize=11, fontweight='bold',
                color=text_color)

# ── Axes ─────────────────────────────────────────────────────────
ax.set_xticks(np.arange(len(phases)))
ax.set_xticklabels(phases, fontsize=11,
                   color=C_TEXT, fontweight='bold')
ax.set_yticks(np.arange(len(workloads)))
ax.set_yticklabels(workloads, fontsize=12,
                   color=C_TEXT, fontweight='bold')
ax.tick_params(length=0)

# ── Colorbar ─────────────────────────────────────────────────────
cbar = fig.colorbar(im, ax=ax, orientation='vertical',
                    fraction=0.03, pad=0.02)
cbar.set_label("Crash Rate (%)",
               fontsize=11, color=C_TEXT)
cbar.ax.yaxis.set_tick_params(color=C_TEXT,
                               labelcolor=C_TEXT)
cbar.set_ticks([0, 25, 50, 75, 100])
cbar.set_ticklabels(["0% Safe", "25%", "50%",
                     "75%", "100% Critical"])

# ── Title and border ─────────────────────────────────────────────
ax.set_title(
    "Crash Rate Heatmap: LAMMPS vs ResNet-50 by Fault Phase\n"
    "(darker = more crashes = less resilient)",
    fontsize=14, color=C_TEXT,
    fontweight='bold', pad=14)

for sp in ax.spines.values():
    sp.set_edgecolor(C_BORDER)
    sp.set_linewidth(1.2)

# grid lines between cells
ax.set_xticks(np.arange(len(phases)) - 0.5,
              minor=True)
ax.set_yticks(np.arange(len(workloads)) - 0.5,
              minor=True)
ax.grid(which='minor', color=C_BORDER,
        linewidth=1.2)
ax.tick_params(which='minor', length=0)

# highlight the one cell where LAMMPS clearly beats ResNet-50
# Short I/O: LAMMPS=25%, ResNet=100%
rect = plt.Rectangle((0.5, -0.5), 1, 2,
                      fill=False,
                      edgecolor=C_BORDER,
                      linewidth=3.0,
                      zorder=5)
ax.add_patch(rect)
ax.text(1, 1.62,
        "← Key difference",
        fontsize=9, color=C_BORDER,
        fontweight='bold', ha='center')

plt.tight_layout()
plt.savefig("graphs/graph4_heatmap_resilience.png",
            dpi=300, bbox_inches='tight',
            facecolor=C_BG)
plt.savefig("graphs/graph4_heatmap_resilience.pdf",
            bbox_inches='tight', facecolor=C_BG)
print("✓  graph4_heatmap_resilience  saved")
plt.close()
