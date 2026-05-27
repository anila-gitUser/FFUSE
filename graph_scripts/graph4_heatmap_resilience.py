"""
graph4_heatmap_resilience.py  (REPLACES radar chart)
Heatmap: crash rate per phase per workload
LAMMPS=#2392b7  ResNet-50=#767879
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np

C_BG     = "#ffffff"
C_TEXT   = "#014156"
C_BORDER = "#014156"

# ── Data ────────────────────────────────────────────────────────
phases = [
    "Baseline",
    "Short I/O",
    "Cascading",
    "Delayed Inj.",
    "Error Codes",
    "Transient",
    "Silent Corrupt.",
]

#                  Base  ShortIO  Casc  Delay  Err  Trans  Silent
lammps_crash = [   0.0,   25.0,  66.7, 100.0, 100.0, 100.0,   0.0]
resnet_crash = [   0.0,  100.0, 100.0, 100.0, 100.0, 100.0,   0.0]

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
                      edgecolor="#2392b7",
                      linewidth=3.0,
                      zorder=5)
ax.add_patch(rect)
ax.text(1, 1.62,
        "← Key difference",
        fontsize=9, color="#2392b7",
        fontweight='bold', ha='center')

plt.tight_layout()
plt.savefig("graphs/graph4_heatmap_resilience.png",
            dpi=300, bbox_inches='tight',
            facecolor=C_BG)
plt.savefig("graphs/graph4_heatmap_resilience.pdf",
            bbox_inches='tight', facecolor=C_BG)
print("✓  graph4_heatmap_resilience  saved")
plt.close()
