# -*- coding: utf-8 -*-
"""重画：图3（插图位置/清晰度）、图7（正方形+图例框）、图8(a)（失败率标注位置）。"""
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
Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']
Hh = CFG.H_target.values; Mv = CFG.M.values

plt.rcParams.update({'font.family': 'Arial', 'font.size': 8.4, 'axes.labelsize': 9.2,
                     'axes.titlesize': 9.4, 'xtick.labelsize': 8, 'ytick.labelsize': 8.2,
                     'legend.fontsize': 7.2, 'axes.linewidth': 0.9,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 350, 'pdf.fonttype': 42})

# ---------------- 图 3 ----------------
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
ax.plot(gg, 0.92*np.log2(1+10**(gg/10)), '--', color='0.45', lw=1.3, label=r'Shannon $0.92\log_2(1+\gamma)$', zorder=2)
ax.plot(gg, 0.973*np.log2(1+10**(gg/10)), ':', color='#2E5E9E', lw=1.9, label=r'fitted $0.973\log_2(1+\gamma)$', zorder=2)
ax.axhline(2, color='#B8860B', lw=1.3, ls='-.', label=r'$H_{min}$ = 2 (4-QAM floor)', zorder=1)
ax.axvline(-2.15, color='#B8860B', lw=1.0, ls=':', zorder=1)
ax.text(-2.0, 2.55, r'$R_{ach}=0$' + '\n' + r'$-2.15$ dB', fontsize=7, color='#8B6508', va='bottom')
ax.set_xlabel(r'Effective SNR $\gamma$ (dB)')
ax.set_ylabel('Achievable entropy (bit/complex symbol)')
ax.set_xlim(-6, 26); ax.set_ylim(0, 8.2)
ax.legend(frameon=True, edgecolor='0.75', framealpha=0.92, loc='upper left',
          fontsize=6.8, handlelength=1.8, borderpad=0.3, labelspacing=0.25)
ax.grid(True, color='0.93', lw=0.45); ax.set_axisbelow(True)
# 插图：放到右下空白区
ins = ax.inset_axes([0.56, 0.10, 0.38, 0.34])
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
F3 = os.path.join(FIG, 'Fig3_entropy_hi.png')
fig.savefig(F3, bbox_inches='tight', facecolor='white')
fig.savefig(F3.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved fig3')

# ---------------- 图 7 散点：正方形 + 图例框 ----------------
LV = ['weak', 'moderate', 'strong', 'v. strong']
SUR = np.array([93.0, 88.4, 75.8, 43.9]); DEC = np.array([52.6, 67.6, 42.1, 17.0])
POS = {'weak': (-13, 2, 'right'), 'moderate': (8, -16, 'left'),
       'strong': (-13, -2, 'right'), 'v. strong': (13, -2, 'left')}
fig, ax = plt.subplots(figsize=(4.5, 4.5))
ax.plot([0, 100], [0, 100], 'k--', lw=1.0, zorder=2, label=r'$y=x$ (no bias)')
ax.fill_between([0, 100], [0, 100], [100, 100], color='#FBE9E7', alpha=0.8, zorder=0, linewidth=0)
for i in range(4):
    ax.plot([DEC[i], DEC[i]], [DEC[i], SUR[i]], ':', color='0.55', lw=0.9, zorder=1)
ax.scatter(DEC, SUR, s=76, c='#C0392B', edgecolors='black', lw=0.6, zorder=3, label='regime')
for i in range(4):
    dx, dy, ha = POS[LV[i]]
    ax.annotate('%s (%+.0f pp)' % (LV[i], SUR[i]-DEC[i]), (DEC[i], SUR[i]),
                textcoords='offset points', xytext=(dx, dy), fontsize=7.2, ha=ha)
ax.set_xlim(0, 100); ax.set_ylim(0, 100)
ax.set_aspect('equal', adjustable='box')
ax.set_xlabel('Decoded frame success (%)'); ax.set_ylabel('Surrogate frame success (%)')
ax.set_title('Surrogate vs decoded: all regimes lie above $y=x$', fontsize=9.0)
ax.legend(frameon=True, edgecolor='0.6', framealpha=0.95, loc='lower right', fontsize=7.2)
ax.grid(True, color='0.94', lw=0.45); ax.set_axisbelow(True)
for sp in ax.spines.values():
    sp.set_visible(True); sp.set_linewidth(0.9)
fig.tight_layout()
F7 = os.path.join(FIG, 'Fig7_LDPC_scatter_sq.png')
fig.savefig(F7, bbox_inches='tight', facecolor='white')
fig.savefig(F7.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved fig7')

# ---------------- 图 8(a)：失败率移出柱子 ----------------
mt = pd.read_csv(os.path.join(OUT, 'table_matched.csv'))
pcs = mt.pcs.values; pcsf = mt.pcs_fail.values
cst = mt.const.values; cstf = mt.const_fail.values
gain = 100*(pcs/cst - 1)
NAMES = ['weak', 'mod.', 'strong', 'v. strong']
fig, ax = plt.subplots(figsize=(4.4, 3.4))
x = np.arange(4); w = 0.36
ax.bar(x-w/2, cst, w, color='#A6A6A6', edgecolor='black', lw=0.5,
       label='best fixed rate per regime', zorder=3)
ax.bar(x+w/2, pcs, w, color='#C0392B', edgecolor='black', lw=0.5, label='GRU + back-off', zorder=3)
for i in range(4):
    ax.text(x[i], max(cst[i], pcs[i])+0.14, '%+.1f%%' % gain[i], ha='center', fontsize=7.2, color='#C0392B')
ax.set_xticks(x)
ax.set_xticklabels(['%s\n%.0f%% / %.0f%%' % (NAMES[i], cstf[i], pcsf[i]) for i in range(4)], fontsize=7.4)
ax.set_xlabel('Failure rate: fixed / GRU+back-off', fontsize=8.6, labelpad=1)
ax.set_ylabel('Goodput (bit/sym)')
ax.set_title('(a) Fixed rate vs per-frame adaptation', fontsize=9.2)
ax.set_ylim(0, 7.6)
ax.legend(frameon=True, edgecolor='0.6', framealpha=0.95, loc='upper right', fontsize=6.8)
ax.yaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
for sp in ax.spines.values():
    sp.set_visible(True); sp.set_linewidth(0.9)
fig.tight_layout()
F8 = os.path.join(FIG, 'Fig8a_matched.png')
fig.savefig(F8, bbox_inches='tight', facecolor='white')
fig.savefig(F8.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved fig8a')
