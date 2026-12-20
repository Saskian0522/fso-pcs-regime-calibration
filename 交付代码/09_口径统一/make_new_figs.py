# -*- coding: utf-8 -*-
"""生成：图4(去c)、留出验证图、失败构成图。"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

B = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准"
FIG = os.path.join(B, r"交付代码\09_口径统一\结果_20dB\figs")
plt.rcParams.update({'font.family': 'Arial', 'font.size': 9, 'axes.labelsize': 10,
                     'axes.titlesize': 10, 'xtick.labelsize': 8.5, 'ytick.labelsize': 9,
                     'legend.fontsize': 8, 'axes.linewidth': 0.9, 'xtick.direction': 'in',
                     'ytick.direction': 'in', 'savefig.dpi': 400, 'pdf.fonttype': 42})

# ============ 图4：仅 (a)(b) ============
abl = pd.read_csv(os.path.join(B, r"交付代码\07_数据与结果\03_闭环与统计\ablation_18.csv"))
pred = [('KF', 2.816), ('Persistence', 2.816), ('AR-KF', 2.547), ('Linear AR', 2.545), ('GRU', 2.214)]
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9))
ax = axes[0]
names = [p[0] for p in pred]; vals = [p[1] for p in pred]
colors = ['#999999', '#999999', '#7FB3D5', '#7FB3D5', '#C0392B']
ax.bar(range(5), vals, 0.62, color=colors, edgecolor='black', lw=0.5, zorder=3)
for i, v in enumerate(vals):
    ax.text(i, v+0.03, '%.3f' % v, ha='center', fontsize=7.6)
ax.set_xticks(range(5)); ax.set_xticklabels(names, rotation=18, fontsize=7.6)
ax.set_ylabel('RMSE (dB)'); ax.set_ylim(2.0, 2.95)
ax.set_title('(a) One-step prediction RMSE', pad=3)
ax.yaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)

ax = axes[1]
ax.scatter(abl.params, abl.rmse, s=26, c='#7FB3D5', edgecolors='black', lw=0.5, zorder=3)
sel = abl[abl.config == 'L2-H8'].iloc[0]
ax.scatter([sel.params], [sel.rmse], s=95, marker='*', c='#C0392B', edgecolors='black', lw=0.5, zorder=4)
ax.annotate('L2-H8 (657)', (sel.params, sel.rmse), textcoords='offset points', xytext=(8, 8), fontsize=7.4, color='#C0392B')
ax.set_xscale('log'); ax.set_xlabel('Parameters'); ax.set_ylabel('RMSE (dB)')
ax.set_title('(b) 18-config architecture ablation', pad=3)
ax.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
fig.tight_layout(pad=0.4, w_pad=1.2)
F4 = os.path.join(FIG, 'Fig4_v2.png')
fig.savefig(F4, bbox_inches='tight', facecolor='white')

# ============ 留出验证图 ============
fig, ax = plt.subplots(figsize=(3.6, 3.1))
groups = ['Main test set\n(post-hoc matched)', 'Independent hold-out\n(10 realizations)']
pcs = [2.220, 2.418]; mcs = [1.807, 2.116]
x = np.arange(2); w = 0.34
ax.bar(x-w/2, pcs, w, color='#F0A868', edgecolor='black', lw=0.5, label='Continuous PCS', zorder=3)
ax.bar(x+w/2, mcs, w, color='#2E5E9E', edgecolor='black', lw=0.5, label='Rate-capped MCS', zorder=3)
for i in range(2):
    ax.text(x[i]-w/2, pcs[i]+0.05, '%.3f' % pcs[i], ha='center', fontsize=7.6)
    ax.text(x[i]+w/2, mcs[i]+0.05, '%.3f' % mcs[i], ha='center', fontsize=7.6)
    g = 100*(pcs[i]/mcs[i]-1)
    ax.text(x[i], max(pcs[i], mcs[i])+0.28, '+%.1f%%' % g, ha='center', fontsize=9, color='#C0392B', fontweight='bold')
ax.set_xticks(x); ax.set_xticklabels(groups, fontsize=7.4)
ax.set_ylabel('Decoded goodput (bit/sym)'); ax.set_ylim(0, 3.1)
ax.legend(frameon=True, edgecolor='0.65', fontsize=7.2, loc='lower right')
ax.yaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
for sp in ax.spines.values():
    sp.set_visible(True); sp.set_linewidth(0.9)
fig.tight_layout(pad=0.3)
FRH = os.path.join(FIG, 'Fig_holdout.png')
fig.savefig(FRH, bbox_inches='tight', facecolor='white')

# ============ 失败构成图 ============
fig, ax = plt.subplots(figsize=(3.4, 2.9))
labels = ['GRU point', 'GRU+back-off\n(calibrated)']
waste = [17.5, 3.6]; withheld = [8.6, 12.2]
x = np.arange(2)
ax.bar(x, waste, 0.5, label='Over-selection (wasted)', color='#C0392B', edgecolor='black', lw=0.5, zorder=3)
ax.bar(x, withheld, 0.5, bottom=waste, label='Withheld (no feasible rate)', color='#7FB3D5', edgecolor='black', lw=0.5, zorder=3)
for i in range(2):
    ax.text(x[i], waste[i]/2, '%.1f' % waste[i], ha='center', va='center', fontsize=7.6, color='white')
    ax.text(x[i], waste[i]+withheld[i]/2, '%.1f' % withheld[i], ha='center', va='center', fontsize=7.6)
    ax.text(x[i], waste[i]+withheld[i]+0.6, 'Total %.1f%%' % (waste[i]+withheld[i]), ha='center', fontsize=7.6)
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=7.6)
ax.set_ylabel('Frame failure rate (%)'); ax.set_ylim(0, 30)
ax.legend(frameon=True, edgecolor='0.65', fontsize=6.8, loc='upper right')
ax.yaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
for sp in ax.spines.values():
    sp.set_visible(True); sp.set_linewidth(0.9)
fig.tight_layout(pad=0.3)
FF = os.path.join(FIG, 'Fig_failcomp.png')
fig.savefig(FF, bbox_inches='tight', facecolor='white')

print('saved:', 'Fig4_v2.png / Fig_holdout.png / Fig_failcomp.png')
