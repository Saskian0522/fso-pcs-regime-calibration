# -*- coding: utf-8 -*-
"""重画图6（帧级决策图）：压缩留白、加大标记点、四联布局。"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R
R.KDEF = 1.5

V3 = os.path.join(os.path.abspath(os.path.join(HERE, '..', '..')), '修改V3')
OUT = os.path.join(HERE, '结果_20dB')
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
S4 = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']
Hh = CFG.H_target.values; RS = Hh - (1 - 5/6) * np.log2(CFG.M.values)
t = S4['trueTe'].ravel() + 5
mu = S4['muTe'].ravel() + 5
sg = S4['sigTe'].ravel()
lid = S4['lidTe'].ravel().astype(int)
GRID = np.arange(-6, 26.0001, 0.05)
FINE = np.vstack([np.interp(GRID, Sg, MI[i]) for i in range(len(Hh))])
feas = FINE >= RS[:, None]
RACH = np.where(feas, RS[:, None], 0.0).max(axis=0)
BEST = np.where(feas, RS[:, None], -np.inf).argmax(axis=0)

Rstar = np.zeros(len(t)); ok = np.zeros(len(t), bool)
for i in range(len(t)):
    j = int(np.clip(round((mu[i] - R.MARGIN - R.KDEF*sg[i] + 6)/0.05), 0, len(GRID)-1))
    if RACH[j] <= 0:
        continue
    c = BEST[j]; Rstar[i] = RS[c]
    ok[i] = t[i] >= R.HARD and np.interp(t[i], Sg, MI[c]) + 1e-9 >= RS[c]

NAMES = {1: '(a) weak ($r_0$ = 20 mm)', 2: '(b) moderate ($r_0$ = 5 mm)',
         3: '(c) strong ($r_0$ = 2 mm)', 4: '(d) very strong ($r_0$ = 1 mm)'}
plt.rcParams.update({'font.family': 'Arial', 'font.size': 7.4, 'axes.labelsize': 8,
                     'axes.titlesize': 8.2, 'xtick.labelsize': 6.8, 'ytick.labelsize': 7,
                     'legend.fontsize': 6.4, 'axes.linewidth': 0.7,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 300, 'pdf.fonttype': 42})
fig, axes = plt.subplots(2, 2, figsize=(6.4, 4.1), sharex=True, sharey=True)
for k, ax in enumerate(axes.ravel()):
    L = k + 1
    m = lid == L
    ax.fill_between(GRID, RACH, 7.0, color='#FBE9E7', zorder=0, linewidth=0)
    ax.plot(GRID, RACH, 'k-', lw=1.3, zorder=3, label=r'$R_{ach}(t)$' if k == 0 else None)
    ax.scatter(t[m & ok], Rstar[m & ok], s=7, c='#3C8F4E', marker='o',
               edgecolors='none', alpha=0.75, zorder=4,
               label='delivered' if k == 0 else None)
    ax.scatter(t[m & ~ok], Rstar[m & ~ok], s=9, c='#C0392B', marker='x', lw=0.8,
               alpha=0.85, zorder=5, label='wasted' if k == 0 else None)
    wr = 100 * (1 - ok[m].mean())
    ax.text(0.035, 0.88, 'waste %.1f%%' % wr, transform=ax.transAxes, fontsize=6.8,
            color='#C0392B' if wr > 1 else '0.45',
            bbox=dict(boxstyle='round,pad=0.22', fc='white', ec='none', alpha=0.85))
    ax.set_title(NAMES[L], pad=2.5)
    ax.set_xlim(-6, 22); ax.set_ylim(0, 7)
    ax.grid(True, color='0.93', lw=0.4); ax.set_axisbelow(True)
    for sp in ax.spines.values():
        sp.set_visible(True); sp.set_linewidth(0.7)
for ax in axes[1]:
    ax.set_xlabel('True SNR $t$ (dB)')
for ax in axes[:, 0]:
    ax.set_ylabel('Selected rate $R^*$ (bit/sym)')
axes[0, 0].legend(frameon=False, loc='lower right', fontsize=6.2,
                  handletextpad=0.3, borderpad=0.1, labelspacing=0.25)
fig.tight_layout(pad=0.4, w_pad=0.6, h_pad=0.5)
F = os.path.join(OUT, 'figs', 'Fig6_decision_compact.png')
fig.savefig(F, bbox_inches='tight', facecolor='white')
fig.savefig(F.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved', F)
for L in range(1, 5):
    m = lid == L
    print(f'  {NAMES[L][:14]:16s} n={m.sum():3d}  waste={100*(1-ok[m].mean()):5.1f}%')
