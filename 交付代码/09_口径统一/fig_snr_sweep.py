# -*- coding: utf-8 -*-
"""标称 SNR 扫描图：吞吐 vs 标称 SNR，以及效率/相对增益随标称的变化。"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '结果_V4_30dB', 'figs_final')
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 9,
    'axes.titlesize': 9.5, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
    'legend.fontsize': 7.2, 'axes.linewidth': 0.8,
    'xtick.direction': 'in', 'ytick.direction': 'in',
    'xtick.major.size': 3, 'ytick.major.size': 3,
    'savefig.dpi': 300, 'pdf.fonttype': 42,
})

d = pd.read_csv(os.path.join(HERE, '结果_V4_30dB', 'Table_snr_sweep.csv'))
o = d[d.level == 'overall'].sort_values('nominal')
C = {'Fixed': '#8FBF95', 'Persistence': '#A8CFE2', 'GRU': '#E99489',
     'GRU-BO': '#C0392B', 'Genie': '#2E2E2E'}
LAB = {'Fixed': 'Fixed rate', 'Persistence': 'Persistence', 'GRU': 'GRU point',
       'GRU-BO': 'GRU + back-off', 'Genie': 'Genie (bound)'}
MK = {'Fixed': 'o', 'Persistence': 's', 'GRU': '^', 'GRU-BO': 'D', 'Genie': '*'}

fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0))
ax = axes[0]
for m in ['Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie']:
    ax.plot(o.nominal, o[m], '-', marker=MK[m], ms=4.5, lw=1.5, color=C[m], label=LAB[m])
ax.set_xlabel('Nominal SNR (dB)')
ax.set_ylabel('Goodput (bit/sym)')
ax.set_xticks([15, 20, 25, 30])
ax.set_title('(a) Goodput vs nominal SNR')
ax.legend(frameon=False, loc='upper left')
ax.grid(True, color='0.9', lw=0.5); ax.set_axisbelow(True)
for s in ax.spines.values():
    s.set_linewidth(0.8)

ax = axes[1]
ax.plot(o.nominal, o.eff, '-D', color='#2E5FA3', ms=4.5, lw=1.6, label='BO / Genie')
ax.set_xlabel('Nominal SNR (dB)')
ax.set_ylabel('Efficiency (%)', color='#2E5FA3')
ax.tick_params(axis='y', colors='#2E5FA3')
ax.set_ylim(75, 95)
ax.set_xticks([15, 20, 25, 30])
ax2 = ax.twinx()
ax2.plot(o.nominal, o.gain_vs_fixed, '--s', color='#C0392B', ms=4.5, lw=1.4, label='vs fixed rate')
ax2.set_ylabel('Gain over fixed rate (%)', color='#C0392B')
ax2.tick_params(axis='y', colors='#C0392B')
ax2.set_ylim(35, 55)
ax.set_title('(b) Efficiency and relative gain')
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, frameon=False, loc='lower right')
ax.grid(True, color='0.9', lw=0.5); ax.set_axisbelow(True)
for s in ax.spines.values():
    s.set_linewidth(0.8)

fig.tight_layout(w_pad=2.0)
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(OUT, f'FigSNRsweep_V4.{ext}'), bbox_inches='tight', facecolor='white')
plt.close(fig)
print('saved FigSNRsweep_V4')
