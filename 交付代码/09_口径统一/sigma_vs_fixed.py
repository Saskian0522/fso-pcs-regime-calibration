# -*- coding: utf-8 -*-
"""关键对照：σ 自适应裕量 vs 固定裕量（等失败率下比较吞吐）。"""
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
S4 = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
t = S4['trueTe'].ravel() + 5
mu = S4['muTe'].ravel() + 5
sg = S4['sigTe'].ravel()
SBAR = float(np.median(sg))
print(f'σ 中位数 = {SBAR:.4f} dB, 均值 = {sg.mean():.4f}, 范围 [{sg.min():.3f}, {sg.max():.3f}]')

KS = np.arange(0.0, 5.01, 0.1)


def curve(mode):
    fp, gp, ks = [], [], []
    for k in KS:
        if mode == 'adaptive':
            gam = mu - R.MARGIN - k*sg
        else:
            gam = mu - R.MARGIN - k*SBAR
        v = R.closure_v4(gam, t)[0]
        fp.append(100*(v == 0).mean()); gp.append(v.mean()); ks.append(k)
    return np.array(ks), np.array(fp), np.array(gp)


kA, fA, gA = curve('adaptive')
kB, fB, gB = curve('fixed')
print('\n=== 两条前沿（部分点）===')
for kk in [0, 0.5, 1.0, 1.5, 2.0, 3.0]:
    i = int(np.argmin(np.abs(KS-kk)))
    print(f'  k={kk:3.1f}  自适应: 失败 {fA[i]:5.1f}% 吞吐 {gA[i]:.3f} | 固定: 失败 {fB[i]:5.1f}% 吞吐 {gB[i]:.3f}')

print('\n=== 等失败率下比较 ===')
levels = [20, 22, 24, 26, 28, 32, 40]
rows = []
for L in levels:
    if L < min(fA.min(), fB.min()) or L > min(fA.max(), fB.max()):
        continue
    ia = np.argsort(fA); ib = np.argsort(fB)
    ga = np.interp(L, fA[ia], gA[ia])
    gb = np.interp(L, fB[ib], gB[ib])
    rows.append([L, ga, gb, 100*(ga/gb-1)])
    print(f'  失败率 {L:2d}%:  自适应 {ga:.4f}  固定 {gb:.4f}  差异 {100*(ga/gb-1):+.2f}%')
df = pd.DataFrame(rows, columns=['failPct', 'adaptive', 'fixed', 'gainPct'])
df.to_csv(os.path.join(OUT, 'Table_sigma_vs_fixed.csv'), index=False, encoding='utf-8-sig')

# 作图
plt.rcParams.update({'font.family': 'Arial', 'font.size': 8.4, 'axes.labelsize': 9.2,
                     'axes.titlesize': 9.2, 'xtick.labelsize': 8, 'ytick.labelsize': 8.2,
                     'legend.fontsize': 7, 'axes.linewidth': 0.9,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 350, 'pdf.fonttype': 42})
fig, ax = plt.subplots(figsize=(4.6, 3.5))
ax.plot(fA, gA, 'o-', ms=3.2, lw=1.5, color='#C0392B', label=r'$\sigma$-adaptive margin $m_0+k\sigma(t)$')
ax.plot(fB, gB, 's--', ms=3.2, lw=1.5, color='#2E5E9E', label=r'fixed margin $m_0+k\bar{\sigma}$')
for L in [22, 26, 32]:
    if L < min(fA.min(), fB.min()) or L > min(fA.max(), fB.max()):
        continue
    ia = np.argsort(fA); ib = np.argsort(fB)
    ax.plot([L], [np.interp(L, fA[ia], gA[ia])], 'o', ms=6, mfc='none', mec='#C0392B', mew=1.2)
    ax.plot([L], [np.interp(L, fB[ib], gB[ib])], 's', ms=6, mfc='none', mec='#2E5E9E', mew=1.2)
ax.set_xlabel('Frame failure rate (%)'); ax.set_ylabel('Goodput (bit/sym)')
ax.set_title('Adaptive vs fixed back-off margin at matched failure')
ax.legend(frameon=True, edgecolor='0.65', framealpha=0.95, loc='lower left')
ax.grid(True, color='0.93', lw=0.5); ax.set_axisbelow(True)
for sp in ax.spines.values():
    sp.set_visible(True); sp.set_linewidth(0.9)
fig.tight_layout()
F = os.path.join(OUT, 'figs', 'Fig_sigma_vs_fixed.png')
fig.savefig(F, bbox_inches='tight', facecolor='white')
fig.savefig(F.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('\nsaved', F)
