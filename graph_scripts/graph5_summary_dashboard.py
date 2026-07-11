"""
Graph 5: Summary Dashboard - 3 Vertical Panels
Three key panels combining key findings
Reads data from $FAULT_INJECTION_RESULTS_DIR folder
"""

import sys
from pathlib import Path

# Add project root to path
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.ticker as mticker
import numpy as np
from data_loader import (
    load_test_results, get_overall_crash_rate,
    get_crash_rates_by_phase, get_silent_failure_rate,
    get_data_integrity_rate, calculate_fiore_score, get_fiore_stats,
    get_phase_display_labels
)
from config.paths import get_test_results_dir, get_merged_results_path
import matplotlib.gridspec as gridspec
import matplotlib.ticker as mticker
import numpy as np
from data_loader import (
    load_test_results, get_overall_crash_rate,
    get_crash_rates_by_phase, get_silent_failure_rate,
    get_data_integrity_rate, calculate_fiore_score, get_fiore_stats,
    get_phase_display_labels
)

C_LAMMPS = "#CECBF6"   # light purple (LAMMPS/HPC)
C_RESNET = "#F7C1C1"   # light red (ResNet-50/AI)
C_BG     = "#FEFDFB"   # very light background
C_GRID   = "#E8E5DC"   # pale gray grid
C_TEXT   = "#444841"   # dark gray text
C_BORDER = "#5F5E5A"   # dark gray border
C_WIN    = "#534AB7"   # accent (dark purple)

# ── Load data from test results ──────────────────────────────────
data = load_test_results()
lammps_crash_overall, resnet_crash_overall = get_overall_crash_rate(data)
lammps_silent, resnet_silent = get_silent_failure_rate(data)
lammps_integrity, resnet_integrity = get_data_integrity_rate(data)
lammps_fiore = calculate_fiore_score(data, 'lammps')
resnet_fiore = calculate_fiore_score(data, 'resnet50')
lammps_fiore_stats = get_fiore_stats(data, 'lammps')
resnet_fiore_stats = get_fiore_stats(data, 'resnet50')

# For crash rate by phase
_, lammps_crash_phase, resnet_crash_phase = get_crash_rates_by_phase(data)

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

fig = plt.figure(figsize=(14, 14))
fig.patch.set_facecolor(C_BG)
gs  = gridspec.GridSpec(3, 1, figure=fig,
                         hspace=0.35, wspace=0.35)

# ── Panel B: Crash rate by phase ────────────────────────────────
ax2 = fig.add_subplot(gs[0])
style(ax2)

phases_s = get_phase_display_labels()
lc = lammps_crash_phase
rc = resnet_crash_phase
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
ax2.set_title("(a) Crash Rate by Phase",
              fontsize=13, fontweight='bold')
ax2.yaxis.set_major_formatter(
    mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax2.legend(fontsize=10, facecolor=C_BG,
           edgecolor=C_BORDER, labelcolor=C_TEXT)

# ── Panel C: Key metrics ─────────────────────────────────────────
ax3 = fig.add_subplot(gs[1])
style(ax3)

met  = ["Crash\nRate", "Silent\nFailure", "Data\nIntegrity"]
lv   = [lammps_crash_overall, lammps_silent, lammps_integrity]
rv   = [resnet_crash_overall, resnet_silent, resnet_integrity]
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
ax3.set_title("(b) Key Resilience Metrics",
              fontsize=13, fontweight='bold')
ax3.yaxis.set_major_formatter(
    mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax3.legend(fontsize=10, facecolor=C_BG,
           edgecolor=C_BORDER, labelcolor=C_TEXT)

# ── Panel D: FIORE horizontal bar ───────────────────────────────
ax4 = fig.add_subplot(gs[2])
style(ax4, grid_axis='x')
ax4.grid(axis='y', color='none')

fiore_labels = ["LAMMPS\n(HPC)", "ResNet-50\n(AI)"]
fiore_vals   = [lammps_fiore, resnet_fiore]
fiore_colors = [C_LAMMPS, C_RESNET]

# severity background
ax4.axvspan(0.00, 0.10, alpha=0.10, color='green',  zorder=0)
ax4.axvspan(0.10, 0.30, alpha=0.10, color='orange', zorder=0)
ax4.axvspan(0.30, 0.25, alpha=0.10, color='red',    zorder=0)

hb2 = ax4.barh(fiore_labels, fiore_vals,
               color=fiore_colors,
               edgecolor=C_BORDER, linewidth=0.9,
               height=0.40, zorder=3)
for bar, v, stats in zip(hb2, fiore_vals, [lammps_fiore_stats, resnet_fiore_stats]):
    ax4.text(v + 0.004,
             bar.get_y() + bar.get_height() / 2.,
             f"{v:.3f}\n({stats['failures_without_info']}/{stats['total_tests']})\nCI [{stats['ci_lower']:.3f}, {stats['ci_upper']:.3f}]",
             va='center', ha='left',
             fontsize=10, fontweight='bold',
             color=C_TEXT, linespacing=1.1)

ax4.text(0.05,  -0.7, "Good",     fontsize=8,
         color='green',      ha='center')
ax4.text(0.18,  -0.7, "Moderate", fontsize=8,
         color='darkorange', ha='center')

max_fiore = max(fiore_vals) * 1.5
ax4.set_xlim(0, max_fiore)
ax4.set_xlabel("FIORE Score  (lower = better)",
               fontsize=11)
ax4.set_title("(c) FIORE Score\n(lower = more resilient)",
              fontsize=13, fontweight='bold')
ax4.tick_params(axis='y', labelsize=12)

#fig.suptitle(
    #"FFUSE Fault Injection — LAMMPS vs ResNet-50 Summary",
    #fontsize=17, fontweight='bold', color=C_TEXT, y=1.01)

plt.savefig("graphs/graph5_summary_dashboard.png",
            dpi=300, bbox_inches='tight', facecolor=C_BG)
plt.savefig("graphs/graph5_summary_dashboard.pdf",
            bbox_inches='tight', facecolor=C_BG)
print("✓  graph5_summary_dashboard  saved")
plt.close()
