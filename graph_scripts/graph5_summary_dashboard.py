"""
Graph 5: 2×2 Summary Dashboard
Four panels combining key findings
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.ticker as mticker
import numpy as np

C_LAMMPS = "#2392b7"
C_RESNET = "#767879"
C_BG     = "#ffffff"
C_GRID   = "#a7d0de"
C_TEXT   = "#014156"
C_BORDER = "#014156"
C_WIN    = "#44a3c2"

def style(ax, grid_axis='y'):
    ax.set_facecolor(C_BG)
    ax.grid(axis=grid_axis, color=C_GRID,
            linestyle='--', linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)
    for sp in ax.spines.values():
        sp.set_edgecolor(C_BORDER)
    ax.tick_params(colors=C_TEXT)
    ax.yaxis.label.set_color(C_TEXT)
    ax.xaxis.label.set_color(C_TEXT)
    ax.title.set_color(C_TEXT)

fig = plt.figure(figsize=(16, 12))
fig.patch.set_facecolor(C_BG)
gs  = gridspec.GridSpec(2, 2, figure=fig,
                         hspace=0.45, wspace=0.35)

# ── Panel A: Overall crash rate (horizontal) ────────────────────
ax1 = fig.add_subplot(gs[0, 0])
style(ax1, grid_axis='x')
ax1.grid(axis='y', color='none')

labels = ["LAMMPS\n(HPC)", "ResNet-50\n(AI)"]
vals   = [65.4, 80.8]
colors = [C_LAMMPS, C_RESNET]
hb = ax1.barh(labels, vals,
              color=colors, edgecolor=C_BORDER,
              linewidth=0.9, height=0.45, zorder=3)
for bar, v in zip(hb, vals):
    ax1.text(v + 1.2,
             bar.get_y() + bar.get_height() / 2.,
             f"{v}%",
             va='center', ha='left',
             fontsize=13, fontweight='bold',
             color=C_TEXT)

ax1.set_xlim(0, 105)
ax1.set_xlabel("Overall Crash Rate (%)", fontsize=11)
ax1.set_title("(A)  Overall Crash Rate",
              fontsize=12, fontweight='bold')
ax1.xaxis.set_major_formatter(
    mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax1.tick_params(axis='y', labelsize=12)
# delta annotation
ax1.annotate(
    "Δ 15.4 pp\nLAMMPS more robust",
    xy=(65.4, 0), xytext=(30, 0.55),
    textcoords='data',
    fontsize=9, color=C_LAMMPS, fontweight='bold',
    arrowprops=dict(arrowstyle='->', color=C_LAMMPS,
                    lw=1.5))

# ── Panel B: Crash rate by phase ────────────────────────────────
ax2 = fig.add_subplot(gs[0, 1])
style(ax2)

phases_s  = ["Base.", "Short\nI/O", "Casc.",
             "Delay.", "Err.", "Trans.", "Silent"]
lc = [0.0,  25.0, 66.7, 100.0, 100.0, 100.0, 0.0]
rc = [0.0, 100.0, 100.0, 100.0, 100.0, 100.0, 0.0]
x  = np.arange(len(phases_s))
w  = 0.35
ax2.bar(x - w / 2, lc, w, color=C_LAMMPS,
        edgecolor=C_BORDER, linewidth=0.7,
        zorder=3, label="LAMMPS")
ax2.bar(x + w / 2, rc, w, color=C_RESNET,
        edgecolor=C_BORDER, linewidth=0.7,
        zorder=3, label="ResNet-50")
ax2.set_xticks(x)
ax2.set_xticklabels(phases_s, fontsize=9.5, color=C_TEXT)
ax2.set_ylim(0, 125)
ax2.set_ylabel("Crash Rate (%)", fontsize=11)
ax2.set_title("(B)  Crash Rate by Phase",
              fontsize=12, fontweight='bold')
ax2.yaxis.set_major_formatter(
    mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax2.legend(fontsize=10, facecolor=C_BG,
           edgecolor=C_BORDER, labelcolor=C_TEXT)

# ── Panel C: Key metrics ─────────────────────────────────────────
ax3 = fig.add_subplot(gs[1, 0])
style(ax3)

met  = ["Crash\nRate", "Silent\nFailure", "Data\nIntegrity"]
lv   = [65.4, 15.4, 19.2]
rv   = [80.8, 15.4,  3.8]
x3   = np.arange(len(met))
w3   = 0.32
b1   = ax3.bar(x3 - w3 / 2, lv, w3, color=C_LAMMPS,
               edgecolor=C_BORDER, linewidth=0.7,
               zorder=3, label="LAMMPS")
b2   = ax3.bar(x3 + w3 / 2, rv, w3, color=C_RESNET,
               edgecolor=C_BORDER, linewidth=0.7,
               zorder=3, label="ResNet-50")
for bar in list(b1) + list(b2):
    h = bar.get_height()
    ax3.text(bar.get_x() + bar.get_width() / 2.,
             h + 0.9, f"{h:.1f}%",
             ha='center', va='bottom',
             fontsize=9, color=C_TEXT, fontweight='bold')
ax3.set_xticks(x3)
ax3.set_xticklabels(met, fontsize=11, color=C_TEXT)
ax3.set_ylim(0, 100)
ax3.set_ylabel("Rate (%)", fontsize=11)
ax3.set_title("(C)  Key Resilience Metrics",
              fontsize=12, fontweight='bold')
ax3.yaxis.set_major_formatter(
    mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax3.legend(fontsize=10, facecolor=C_BG,
           edgecolor=C_BORDER, labelcolor=C_TEXT)

# ── Panel D: FIORE horizontal bar ───────────────────────────────
ax4 = fig.add_subplot(gs[1, 1])
style(ax4, grid_axis='x')
ax4.grid(axis='y', color='none')

fiore_labels = ["LAMMPS\n(HPC)", "ResNet-50\n(AI)"]
fiore_vals   = [0.04, 0.15]
fiore_colors = [C_LAMMPS, C_RESNET]

# severity background
ax4.axvspan(0.00, 0.10, alpha=0.10, color='green',  zorder=0)
ax4.axvspan(0.10, 0.30, alpha=0.10, color='orange', zorder=0)
ax4.axvspan(0.30, 0.25, alpha=0.10, color='red',    zorder=0)

hb2 = ax4.barh(fiore_labels, fiore_vals,
               color=fiore_colors,
               edgecolor=C_BORDER, linewidth=0.9,
               height=0.40, zorder=3)
for bar, v in zip(hb2, fiore_vals):
    ax4.text(v + 0.004,
             bar.get_y() + bar.get_height() / 2.,
             f"{v:.2f}",
             va='center', ha='left',
             fontsize=13, fontweight='bold',
             color=C_TEXT)

ax4.text(0.05,  -0.7, "Good",     fontsize=8,
         color='green',      ha='center')
ax4.text(0.18,  -0.7, "Moderate", fontsize=8,
         color='darkorange', ha='center')

ax4.set_xlim(0, 0.26)
ax4.set_xlabel("FIORE Score  (lower = better)",
               fontsize=11)
ax4.set_title("(D)  FIORE Score\n(lower = more resilient)",
              fontsize=12, fontweight='bold')
ax4.tick_params(axis='y', labelsize=12)

fig.suptitle(
    "FFUSE Fault Injection — LAMMPS vs ResNet-50 Summary",
    fontsize=17, fontweight='bold', color=C_TEXT, y=1.01)

plt.savefig("graphs/graph5_summary_dashboard.png",
            dpi=300, bbox_inches='tight', facecolor=C_BG)
plt.savefig("graphs/graph5_summary_dashboard.pdf",
            bbox_inches='tight', facecolor=C_BG)
print("✓  graph5_summary_dashboard  saved")
plt.close()
