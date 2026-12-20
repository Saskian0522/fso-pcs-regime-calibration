# -*- coding: utf-8 -*-
"""图3：插图移到左上、图例移右下；图8：新等失败率(a)+偏差敏感性(b)。"""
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

V3 = os.path.join(os.path.abspath(os.path.join(HERE, '..', '..')), '修改V3')
OUT = os.path.join(HERE, '结果_20dB')
FIG = os.path.join(OUT, 'figs')
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
S4 = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']
Hh = CFG.H_target.values; Mv = CFG.M.values
RS = Hh - (1 - 5/6) * np.log2(Mv)
t = S4['trueTe'].ravel() + 5; mu = S4['muTe'].ravel() + 5; sg = S4['sigTe'].ravel()
GRID = np.arange(-6, 26.0001, 0.05)
FINE = np.vstack([np.interp(GRID, Sg, MI[i]) for i in range(len(Hh))])
feas = FINE >= RS[:, None]
RACH = np.where(feas, RS[:, None], 0.0).max(axis=0)
BEST = np.where(feas, RS[:, None], -np.inf).argmax(axis=0)

plt.rcParams.update({'font.family': 'Arial', 'font.size': 8.4, 'axes.labelsize': 9.2,
                     'axes.titlesize': 9.4, 'xtick.labelsize': 8, 'ytick.labelsize': 8.2,
                     'legend.fontsize': 7.0, 'axes.linewidth': 0.9,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 350, 'pdf.fonttype': 42})

# ================= 图 3 =================
COL = {4: '#5B9BD5', 16: '#4C9A6A', 64: '#E8A33D', 256: '#C0392B'}
LBL = {4: '4-QAM', 16: '16-QAM', 64: '64-QAM', 256: '256-QAM'}
env = MI.max(axis=0)
gg = np.linspace(-6, 26, 400)
fig, ax = plt.subplots(figsize=(5.4, 3.9))
for Mx in (4, 16, 64, 256):
    idx = [i for i in range(len(Hh)) if Mv[i] == Mx]
    imax = max(idx, key=lambda i: Hh[i])
    ax.plot(Sg, MI[imax], '-', color=COL[Mx], lw=1.5, label=LBL[Mx], zorder=3)
ax.plot(Sg, env, 'k-', lw=2.6, label=r'envelope $h_{ach}$ (BMC-MC)', zorder=4)
ax.plot(gg, 0.92*np.log2(1+10**(gg/10)), '--', color='0.45', lw=1.3,
        label=r'Shannon $0.92\log_2(1+\gamma)$', zorder=2)
ax.plot(gg, 0.973*np.log2(1+10**(gg/10)), ':', color='#2E5E9E', lw=1.9,
        label=r'fitted $0.973\log_2(1+\gamma)$', zorder=2)
ax.axhline(2, color='#B8860B', lw=1.3, ls='-.', label=r'$H_{min}=2$ (4-QAM floor)', zorder=1)
ax.axvline(-2.15, color='#B8860B', lw=1.0, ls=':', zorder=1)
ax.annotate(r'$R_{ach}=0$ at $-2.15$ dB', xy=(-2.15, 2.0), xytext=(0.8, 3.1), fontsize=7,
            color='#8B6508', arrowprops=dict(arrowstyle='->', color='#B8860B', lw=0.8))
ax.set_xlabel(r'Effective SNR $\gamma$ (dB)')
ax.set_ylabel('Achievable entropy (bit/complex symbol)')
ax.set_xlim(-6, 26); ax.set_ylim(0, 8.2)
ax.legend(frameon=True, edgecolor='0.75', framealpha=0.92, loc='lower right',
          fontsize=6.8, handlelength=1.8, borderpad=0.3, labelspacing=0.25)
ax.grid(True, color='0.93', lw=0.45); ax.set_axisbelow(True)
ins = ax.inset_axes([0.055, 0.62, 0.33, 0.33])   # 左上
for Mx in (4, 16, 64, 256):
    idx = [i for i in range(len(Hh)) if Mv[i] == Mx]
    imax = max(idx, key=lambda i: Hh[i])
    m = (Sg >= 0) & (Sg <= 5)
    ins.plot(Sg[m], MI[imax][m], '-', marker='o', ms=2.4, lw=1.1, color=COL[Mx])
ins.set_xlim(0, 5); ins.set_ylim(0.85, 2.15)
ins.set_title('zoom: 0–5 dB', fontsize=6.6, pad=1.5)
ins.tick_params(labelsize=5.8, direction='in')
ins.grid(True, color='0.92', lw=0.4)
for sp in ax.spines.values():
    sp.set_visible(True); sp.set_linewidth(0.9)
fig.tight_layout()
F3 = os.path.join(FIG, 'Fig3_entropy_v3.png')
fig.savefig(F3, bbox_inches='tight', facecolor='white')
fig.savefig(F3.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved fig3')

# ================= 图 8 =================
ef = pd.read_csv(os.path.join(OUT, 'Table_matched_equal_fail.csv'))
NM = ['weak', 'mod.', 'strong', 'v. strong']
deltas = np.arange(-1.5, 1.51, 0.25)
bo = []; pt = []
for dl in deltas:
    vb = np.zeros_like(t); vp = np.zeros_like(t)
    for i in range(len(t)):
        jb = int(np.clip(round((mu[i]-R.MARGIN-1.5*sg[i]+6)/0.05), 0, len(GRID)-1))
        jp = int(np.clip(round((mu[i]-R.MARGIN+6)/0.05), 0, len(GRID)-1))
        for j, out in ((jb, vb), (jp, vp)):
            if RACH[j] <= 0:
                continue
            c = BEST[j]
            if (t[i]-dl) >= R.HARD and np.interp(t[i]-dl, Sg, MI[c]) + 1e-9 >= RS[c]:
                out[i] = RS[c]
    bo.append(vb.mean()); pt.append(vp.mean())
bo = np.array(bo); pt = np.array(pt); gap = bo - pt

fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.1))
x = np.arange(4); w = 0.36
ax[0].bar(x-w/2, ef.const_gp, w, color='#A6A6A6', edgecolor='black', lw=0.5,
          label='best fixed rate', zorder=3)
ax[0].bar(x+w/2, ef.pcs_gp, w, color='#C0392B', edgecolor='black', lw=0.5,
          label='GRU + back-off', zorder=3)
for i in range(4):
    ax[0].text(x[i], max(ef.const_gp[i], ef.pcs_gp[i])+0.16, '%+.1f%%' % ef.gain[i],
               ha='center', fontsize=7.0, color='#C0392B')
ax[0].set_xticks(x)
ax[0].set_xticklabels(['%s\n%.0f%%' % (NM[i], ef.fail[i]) for i in range(4)], fontsize=7.0)
ax[0].set_xlabel('Matched failure rate (identical for both bars)', fontsize=8.2, labelpad=1)
ax[0].set_ylabel('Goodput (bit/sym)')
ax[0].set_title('(a) Equal-failure comparison')
ax[0].set_ylim(0, 7.7)
ax[0].legend(frameon=True, edgecolor='0.6', framealpha=0.95, loc='upper right', fontsize=6.4)
ax[0].yaxis.grid(True, color='0.92', lw=0.5); ax[0].set_axisbelow(True)

ax[1].plot(deltas, bo, '-', color='#C0392B', lw=1.6, label='GRU + back-off', zorder=3)
ax[1].plot(deltas, pt, '-', color='#E2A33B', lw=1.6, label='GRU point', zorder=2)
ax2 = ax[1].twinx()
ax2.plot(deltas, gap, '--', color='0.45', lw=1.3, label='difference', zorder=4)
ax2.set_ylabel('Difference (bit/sym)', color='0.45')
ax2.tick_params(axis='y', colors='0.45', labelsize=7.4)
ax[1].axvspan(0.26, 0.67, color='#C0392B', alpha=0.10, zorder=0)
ax[1].text(0.47, 1.12, 'measured\n0.26–0.67 dB', ha='center', fontsize=6.2, color='#8E2B20')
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
F8 = os.path.join(FIG, 'Fig8_equal_fail_v3.png')
fig.savefig(F8, bbox_inches='tight', facecolor='white')
fig.savefig(F8.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved fig8')
