# -*- coding: utf-8 -*-
"""图7 的四种候选画法，供挑选。"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

LV = ['weak', 'moderate', 'strong', 'v. strong']
SUR = np.array([93.0, 88.4, 75.8, 43.9])   # 代理成功率 %
DEC = np.array([52.6, 67.6, 42.1, 17.0])   # 译码成功率 %
DIFF = SUR - DEC
T_SUR = np.array([5.448, 3.711, 2.332, 1.010])
T_DEC = np.array([2.977, 2.776, 1.320, 0.452])
OUT = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\09_口径统一\结果_20dB\figs"

plt.rcParams.update({'font.family': 'Arial', 'font.size': 8.5, 'axes.labelsize': 9,
                     'axes.titlesize': 9.5, 'xtick.labelsize': 8, 'ytick.labelsize': 8.2,
                     'legend.fontsize': 7.2, 'axes.linewidth': 0.85,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 300, 'pdf.fonttype': 42})
BLUE, RED = '#8FB8D8', '#E08A7D'
fig, ax = plt.subplots(2, 2, figsize=(7.8, 5.4))

# (a) 双柱（现状）
x = np.arange(4); w = 0.36
ax[0, 0].bar(x-w/2, SUR, w, color=BLUE, edgecolor='black', lw=0.5, label='surrogate')
ax[0, 0].bar(x+w/2, DEC, w, color=RED, edgecolor='black', lw=0.5, label='decoded')
ax[0, 0].set_xticks(x); ax[0, 0].set_xticklabels(LV, fontsize=7.6)
ax[0, 0].set_ylabel('Frame success (%)'); ax[0, 0].set_ylim(0, 108)
ax[0, 0].set_title('(a) Grouped bars (current)')
ax[0, 0].legend(frameon=False, loc='upper right')

# (b) 散点 + 对角线
ax[0, 1].plot([0, 100], [0, 100], 'k--', lw=1.0, label='$y=x$')
ax[0, 1].scatter(DEC, SUR, s=70, c=RED, edgecolors='black', lw=0.6, zorder=3, label='regime')
for i in range(4):
    ax[0, 1].annotate(LV[i], (DEC[i], SUR[i]), textcoords='offset points',
                      xytext=(7, -3), fontsize=7.2)
ax[0, 1].set_xlim(0, 100); ax[0, 1].set_ylim(0, 100)
ax[0, 1].set_xlabel('Decoded success (%)'); ax[0, 1].set_ylabel('Surrogate success (%)')
ax[0, 1].set_title('(b) Scatter against the identity line')
ax[0, 1].legend(frameon=False, loc='upper left')

# (c) 哑铃
y = np.arange(4)[::-1]
for i, yy in enumerate(y):
    ax[1, 0].plot([DEC[i], SUR[i]], [yy, yy], '-', color='0.55', lw=1.4, zorder=2)
ax[1, 0].scatter(DEC, y, s=60, c=RED, edgecolors='black', lw=0.6, zorder=3, label='decoded')
ax[1, 0].scatter(SUR, y, s=60, c=BLUE, edgecolors='black', lw=0.6, zorder=3, label='surrogate')
for i, yy in enumerate(y):
    ax[1, 0].text((DEC[i]+SUR[i])/2, yy+0.16, '%.0f pp' % DIFF[i], ha='center', fontsize=7.2)
ax[1, 0].set_yticks(y); ax[1, 0].set_yticklabels(LV, fontsize=7.6)
ax[1, 0].set_xlim(0, 100); ax[1, 0].set_xlabel('Frame success (%)')
ax[1, 0].set_title('(c) Dumbbell: gap per regime')
ax[1, 0].legend(frameon=False, loc='lower right', ncol=2)

# (d) 差值柱
ax[1, 1].bar(x, DIFF, 0.6, color='#C0392B', edgecolor='black', lw=0.5)
for i in range(4):
    ax[1, 1].text(x[i], DIFF[i]+0.8, '%.0f' % DIFF[i], ha='center', fontsize=7.6)
ax[1, 1].set_xticks(x); ax[1, 1].set_xticklabels(LV, fontsize=7.6)
ax[1, 1].set_ylabel('Surrogate - decoded (pp)'); ax[1, 1].set_ylim(0, 46)
ax[1, 1].set_title('(d) Difference only')

for a in ax.ravel():
    for sp in a.spines.values():
        sp.set_visible(True); sp.set_linewidth(0.85)
    a.grid(True, color='0.93', lw=0.45); a.set_axisbelow(True)
fig.tight_layout(pad=0.6, w_pad=1.4, h_pad=1.1)
F = os.path.join(OUT, 'Fig7_candidates.png')
fig.savefig(F, bbox_inches='tight', facecolor='white')
print('saved', F)
print('差值(pp):', np.round(DIFF, 1))
