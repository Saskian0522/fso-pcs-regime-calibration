# -*- coding: utf-8 -*-
"""真正等失败率：逐档调 k，使 PCS 失败率等于常数速率臂，再比吞吐。"""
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


def evaluate(k, m):
    n = m.sum(); good = 0.0; nf = 0
    for i in np.where(m)[0]:
        j = int(np.clip(round((mu[i]-R.MARGIN-k*sg[i]+6)/0.05), 0, len(GRID)-1))
        if RACH[j] <= 0:
            nf += 1; continue
        c = BEST[j]
        if t[i] >= R.HARD and np.interp(t[i], Sg, MI[c]) + 1e-9 >= RS[c]:
            good += RS[c]
        else:
            nf += 1
    return good/n, 100*nf/n


mt = pd.read_csv(os.path.join(OUT, 'table_matched.csv'))
NAMES = ['weak', 'moderate', 'strong', 'very_strong']
KGRID = np.arange(0, 6.01, 0.05)
print(f"{'档':12s}{'常速率失败%':>10s}{'常速率吞吐':>10s}{'PCS匹配k':>9s}{'PCS失败%':>9s}{'PCS吞吐':>9s}{'增益':>8s}")
rows = []
for L, N in zip(range(1, 5), NAMES):
    m = lid == L
    tgt = float(mt.const_fail.iloc[L-1])
    gs = np.array([evaluate(k, m) for k in KGRID])
    fail = gs[:, 1]; good = gs[:, 0]
    order = np.argsort(fail)
    k_star = float(np.interp(tgt, fail[order], KGRID[order]))
    gp = float(np.interp(tgt, fail[order], good[order]))
    const_gp = float(mt.const.iloc[L-1])
    rows.append([N, tgt, const_gp, k_star, tgt, gp, 100*(gp/const_gp-1)])
    print(f'{N:12s}{tgt:10.1f}{const_gp:10.2f}{k_star:9.2f}{tgt:9.1f}{gp:9.2f}{100*(gp/const_gp-1):+7.1f}%')
df = pd.DataFrame(rows, columns=['regime', 'fail', 'const_gp', 'k_star', 'pcs_fail', 'pcs_gp', 'gain'])
df.to_csv(os.path.join(OUT, 'Table_matched_equal_fail.csv'), index=False, encoding='utf-8-sig')

# 画图
plt.rcParams.update({'font.family': 'Arial', 'font.size': 8.2, 'axes.labelsize': 8.8,
                     'axes.titlesize': 9.0, 'xtick.labelsize': 7.4, 'ytick.labelsize': 7.8,
                     'legend.fontsize': 6.6, 'axes.linewidth': 0.85,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 350, 'pdf.fonttype': 42})
fig, ax = plt.subplots(figsize=(4.5, 3.4))
x = np.arange(4); w = 0.36
ax.bar(x-w/2, df.const_gp, w, color='#A6A6A6', edgecolor='black', lw=0.5,
       label='best fixed rate', zorder=3)
ax.bar(x+w/2, df.pcs_gp, w, color='#C0392B', edgecolor='black', lw=0.5,
       label='GRU + back-off', zorder=3)
for i in range(4):
    ax.text(x[i], max(df.const_gp[i], df.pcs_gp[i])+0.16, '%+.1f%%' % df.gain[i],
            ha='center', fontsize=7.0, color='#C0392B')
ax.set_xticks(x)
ax.set_xticklabels(['%s\n%.0f%%' % (NAMES[i].replace('_', ' '), df.fail[i]) for i in range(4)], fontsize=7.0)
ax.set_xlabel('Matched failure rate (identical for both bars)', fontsize=8.2, labelpad=1)
ax.set_ylabel('Goodput (bit/sym)')
ax.set_title('(a) Fixed rate vs per-frame adaptation')
ax.set_ylim(0, 7.7)
ax.legend(frameon=True, edgecolor='0.6', framealpha=0.95, loc='upper right', fontsize=6.4)
ax.yaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
for sp in ax.spines.values():
    sp.set_visible(True); sp.set_linewidth(0.9)
fig.tight_layout()
F = os.path.join(OUT, 'figs', 'Fig8a_equal_fail.png')
fig.savefig(F, bbox_inches='tight', facecolor='white')
fig.savefig(F.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved', F)
