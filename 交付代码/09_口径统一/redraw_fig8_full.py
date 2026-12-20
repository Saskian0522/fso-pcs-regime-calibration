# -*- coding: utf-8 -*-
"""重画完整图8：(a) 失败率移至横轴下方，(b) 判据偏差敏感性。"""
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
t = S4['trueTe'].ravel() + 5; mu = S4['muTe'].ravel() + 5; sg = S4['sigTe'].ravel()
GRID = np.arange(-6, 26.0001, 0.05)
FINE = np.vstack([np.interp(GRID, Sg, MI[i]) for i in range(len(Hh))])
feas = FINE >= RS[:, None]
RACH = np.where(feas, RS[:, None], 0.0).max(axis=0)
BEST = np.where(feas, RS[:, None], -np.inf).argmax(axis=0)

deltas = np.arange(-1.5, 1.51, 0.25)
bo = []; pt = []
for dl in deltas:
    vb = np.zeros_like(t); vp = np.zeros_like(t)
    for i in range(len(t)):
        jb = int(np.clip(round((mu[i]-R.MARGIN-R.KDEF*sg[i]+6)/0.05), 0, len(GRID)-1))
        jp = int(np.clip(round((mu[i]-R.MARGIN+6)/0.05), 0, len(GRID)-1))
        for j, out in ((jb, vb), (jp, vp)):
            if RACH[j] <= 0:
                continue
            c = BEST[j]
            if (t[i]-dl) >= R.HARD and np.interp(t[i]-dl, Sg, MI[c]) + 1e-9 >= RS[c]:
                out[i] = RS[c]
    bo.append(vb.mean()); pt.append(vp.mean())
bo = np.array(bo); pt = np.array(pt); gap = bo - pt

mt = pd.read_csv(os.path.join(OUT, 'table_matched.csv'))
pcs = mt.pcs.values; pcsf = mt.pcs_fail.values
cst = mt.const.values; cstf = mt.const_fail.values
gain = 100*(pcs/cst - 1)
NAMES = ['weak', 'mod.', 'strong', 'v. strong']

plt.rcParams.update({'font.family': 'Arial', 'font.size': 8.2, 'axes.labelsize': 8.8,
                     'axes.titlesize': 9.0, 'xtick.labelsize': 7.4, 'ytick.labelsize': 7.8,
                     'legend.fontsize': 6.6, 'axes.linewidth': 0.85,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 350, 'pdf.fonttype': 42})
fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.1))

# (a)
x = np.arange(4); w = 0.36
ax[0].bar(x-w/2, cst, w, color='#A6A6A6', edgecolor='black', lw=0.5,
          label='best fixed rate', zorder=3)
ax[0].bar(x+w/2, pcs, w, color='#C0392B', edgecolor='black', lw=0.5, label='GRU + back-off', zorder=3)
for i in range(4):
    ax[0].text(x[i], max(cst[i], pcs[i])+0.16, '%+.1f%%' % gain[i], ha='center',
               fontsize=7.0, color='#C0392B')
ax[0].set_xticks(x)
ax[0].set_xticklabels(['%s\n%.0f%% / %.0f%%' % (NAMES[i], cstf[i], pcsf[i]) for i in range(4)], fontsize=6.9)
ax[0].set_xlabel('Failure rate: fixed / GRU+back-off', fontsize=8.2, labelpad=1)
ax[0].set_ylabel('Goodput (bit/sym)')
ax[0].set_title('(a) Fixed rate vs per-frame adaptation')
ax[0].set_ylim(0, 7.7)
ax[0].legend(frameon=True, edgecolor='0.6', framealpha=0.95, loc='upper right', fontsize=6.4)
ax[0].yaxis.grid(True, color='0.92', lw=0.5); ax[0].set_axisbelow(True)

# (b)
ax[1].plot(deltas, bo, '-', color='#C0392B', lw=1.6, label='GRU + back-off', zorder=3)
ax[1].plot(deltas, pt, '-', color='#E2A33B', lw=1.6, label='GRU point', zorder=2)
ax2 = ax[1].twinx()
ax2.plot(deltas, gap, '--', color='0.45', lw=1.3, label='difference', zorder=4)
ax2.set_ylabel('Difference (bit/sym)', color='0.45')
ax2.tick_params(axis='y', colors='0.45', labelsize=7.4)
ax[1].axvspan(0.26, 0.67, color='#C0392B', alpha=0.10, zorder=0)
ax[1].text(0.47, 1.15, 'measured\n0.26–0.67 dB', ha='center', fontsize=6.2, color='#8E2B20')
ax[1].set_xlabel(r'Criterion bias $\delta$ (dB);  $\delta>0$: optimistic', fontsize=8.2)
ax[1].set_ylabel('Goodput (bit/sym)')
ax[1].set_title('(b) Sensitivity to criterion bias')
h1, l1 = ax[1].get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax[1].legend(h1+h2, l1+l2, frameon=True, edgecolor='0.6', framealpha=0.95,
             loc='upper left', fontsize=6.4)
ax[1].grid(True, color='0.92', lw=0.5); ax[1].set_axisbelow(True)

for a in ax:
    for sp in a.spines.values():
        sp.set_visible(True); sp.set_linewidth(0.85)
fig.tight_layout(w_pad=1.8)
F = os.path.join(OUT, 'figs', 'Fig8_matched_bias_v2.png')
fig.savefig(F, bbox_inches='tight', facecolor='white')
fig.savefig(F.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved', F)
