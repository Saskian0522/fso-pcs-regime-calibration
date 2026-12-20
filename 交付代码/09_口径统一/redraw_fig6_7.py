# -*- coding: utf-8 -*-
"""重画图6（每子图独立刻度、waste 红色）与图7（差额构成百分比图）。"""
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
t = S4['trueTe'].ravel() + 5; mu = S4['muTe'].ravel() + 5
sg = S4['sigTe'].ravel(); lid = S4['lidTe'].ravel().astype(int)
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

plt.rcParams.update({'font.family': 'Arial', 'font.size': 7.4, 'axes.labelsize': 8,
                     'axes.titlesize': 8.2, 'xtick.labelsize': 7.2, 'ytick.labelsize': 7.2,
                     'legend.fontsize': 6.2, 'axes.linewidth': 0.7,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 300, 'pdf.fonttype': 42})
RED = '#C0392B'
# ================= 图 6 =================
NAMES = {1: '(a) weak ($r_0$ = 20 mm)', 2: '(b) moderate ($r_0$ = 5 mm)',
         3: '(c) strong ($r_0$ = 2 mm)', 4: '(d) very strong ($r_0$ = 1 mm)'}
fig, axes = plt.subplots(2, 2, figsize=(6.6, 4.5))
for k, ax in enumerate(axes.ravel()):
    L = k + 1; m = lid == L
    ax.fill_between(GRID, RACH, 7.0, color='#FBE9E7', zorder=0, linewidth=0)
    ax.plot(GRID, RACH, 'k-', lw=1.25, zorder=3, label=r'$R_{ach}(t)$' if k == 0 else None)
    ax.scatter(t[m & ok], Rstar[m & ok], s=7, c='#3C8F4E', marker='o',
               edgecolors='none', alpha=0.8, zorder=4, label='delivered' if k == 0 else None)
    ax.scatter(t[m & ~ok], Rstar[m & ~ok], s=10, c=RED, marker='x', lw=0.9,
               alpha=0.9, zorder=5, label='wasted' if k == 0 else None)
    wr = 100 * (1 - ok[m].mean())
    ax.text(0.035, 0.88, 'waste %.1f%%' % wr, transform=ax.transAxes, fontsize=6.8,
            color=RED, bbox=dict(boxstyle='round,pad=0.22', fc='white', ec='none', alpha=0.85))
    ax.set_title(NAMES[L], pad=2.5)
    ax.set_xlim(-6, 22); ax.set_ylim(0, 7.0); ax.set_yticks(np.arange(0, 7.1, 1))
    ax.set_xticks(np.arange(-5, 21, 5))
    ax.grid(True, color='0.93', lw=0.4); ax.set_axisbelow(True)
    for sp in ax.spines.values():
        sp.set_visible(True); sp.set_linewidth(0.7)
for ax in axes[1]:
    ax.set_xlabel('True SNR $t$ (dB)')
for ax in axes[:, 0]:
    ax.set_ylabel('Selected rate $R^*$ (bit/sym)')
axes[0, 0].legend(frameon=False, loc='lower right', fontsize=5.8,
                  handletextpad=0.3, borderpad=0.1, labelspacing=0.2)
fig.tight_layout(pad=0.4, w_pad=0.7, h_pad=0.6)
F6 = os.path.join(OUT, 'figs', 'Fig6_decision_compact.png')
fig.savefig(F6, bbox_inches='tight', facecolor='white')
fig.savefig(F6.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved fig6')

# ================= 图 7 =================
rows = [('weak', 6.026, 0.119, 0.000, 0.000, 6.145),
        ('moderate', 3.377, 0.564, 0.652, 0.000, 4.593),
        ('strong', 1.733, 0.349, 0.445, 0.080, 2.607),
        ('v. strong', 1.060, 0.140, 0.017, 0.044, 1.261),
        ('overall', 3.049, 0.293, 0.278, 0.031, 3.651)]
lab = [r[0] for r in rows]
cons = np.array([r[2] for r in rows]); wast = np.array([r[3] for r in rows])
unav = np.array([r[4] for r in rows]); gap = np.array([r[5] - r[1] for r in rows])
tot = cons + wast + unav
pc = 100*np.c_[cons, wast, unav]/tot[:, None]
fig, ax = plt.subplots(figsize=(5.2, 2.9))
y = np.arange(len(rows))[::-1]; h = 0.62
ax.barh(y, pc[:, 0], h, color='#F2C57C', edgecolor='black', lw=0.5, label='conservative')
ax.barh(y, pc[:, 1], h, left=pc[:, 0], color='#E8907B', edgecolor='black', lw=0.5, label='waste')
ax.barh(y, pc[:, 2], h, left=pc[:, 0]+pc[:, 1], color='#9E9E9E', edgecolor='black', lw=0.5, label='no-rate')
for i in range(len(rows)):
    for val, left, col in ((pc[i, 0], 0, '#5A3E12'), (pc[i, 1], pc[i, 0], '#5A1E12'),
                           (pc[i, 2], pc[i, 0]+pc[i, 1], 'white')):
        if val > 6:
            ax.text(left+val/2, y[i], '%.0f%%' % val, ha='center', va='center',
                    fontsize=6.6, color=col, fontweight='bold')
    ax.text(102, y[i], 'gap %.2f' % gap[i], va='center', fontsize=6.4, color='0.3')
ax.set_yticks(y); ax.set_yticklabels(lab, fontsize=7.6)
ax.set_xlim(0, 116); ax.set_xticks([0, 25, 50, 75, 100])
ax.set_xlabel('Share of the Genie gap (%)')
ax.set_title('Where the Genie gap goes (100% = total gap)')
ax.legend(frameon=False, ncol=3, loc='lower center', bbox_to_anchor=(0.45, -0.42), fontsize=6.4)
for sp in ax.spines.values():
    sp.set_visible(True); sp.set_linewidth(0.7)
ax.invert_yaxis()
fig.tight_layout()
F7 = os.path.join(OUT, 'figs', 'Fig7_gap_composition.png')
fig.savefig(F7, bbox_inches='tight', facecolor='white')
fig.savefig(F7.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved fig7')
for i, r in enumerate(rows):
    print(f'  {r[0]:10s} gap={gap[i]:.3f}  保守 {pc[i,0]:5.1f}%  报废 {pc[i,1]:5.1f}%  未发 {pc[i,2]:5.1f}%')
