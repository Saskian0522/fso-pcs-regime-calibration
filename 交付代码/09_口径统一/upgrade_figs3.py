# -*- coding: utf-8 -*-
"""修图 7(a)：点位置用 890 帧池化值（与正文一致），逐实现散点作背景显示离散度。"""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\09_口径统一"
sys.path.insert(0, HERE)
import rerun_v4 as R

OUT = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\图升级_候选"
plt.rcParams.update({'font.family': 'Arial', 'font.size': 8.5, 'axes.labelsize': 9,
                     'axes.titlesize': 9, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
                     'legend.fontsize': 7, 'axes.linewidth': 0.9,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 400, 'pdf.fonttype': 42})
BLUE, ORANGE, GREEN, RED, GREY = '#2878B5', '#E68632', '#3A9D75', '#C94C4C', '#929292'

LEVELS = ['weak', 'moderate', 'strong', 'v. strong']

# ---- 890 帧池化值（与正文 40/18/28/27 一致）----
bl = pd.read_csv(r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\tables_V4\V3_A3_bylevel_v4.csv")
sur = bl.sur_ok_pct.values
dec = bl.dec_ok_pct.values

# ---- 逐实现散点（1080 帧，仅作离散度展示）----
S = R.S
lid = S['lidTe'].ravel().astype(int)
imp = S['impTe'].ravel().astype(int)
fr = pd.read_csv(r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\tables_V4\V3_A3_frames_v4.csv")
fr = fr[fr.codeRate.notna()].assign(lv=lid[fr.idx.values - 1], imp=imp[fr.idx.values - 1])

fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0))
ax = axes[0]
ax.fill_between([0, 100], [0, 100], [100, 100], color='#FBE9E7', lw=0, zorder=1)
ax.plot([0, 100], [0, 100], 'k--', lw=1.0, label='$y=x$ (ideal)', zorder=2)
for k, L in enumerate(range(1, 5)):
    s = fr[fr.lv == L]
    us = np.unique(s.imp)
    dp = np.array([s[s.imp == u].decodedOK.mean() for u in us]) * 100
    sp = np.array([s[s.imp == u].surrogateOK.mean() for u in us]) * 100
    ax.scatter(dp, sp, s=9, color='0.62', alpha=0.65, lw=0, zorder=3)
    ax.scatter(dec[k], sur[k], s=62, color=BLUE, edgecolors='black', lw=0.5, zorder=5)
    ax.annotate('%s (%+.0f pp)' % (LEVELS[k], sur[k] - dec[k]), (dec[k], sur[k]),
                textcoords='offset points', xytext=(9, 5), fontsize=6.8)
ax.set_xlim(0, 100); ax.set_ylim(0, 100)
ax.set_xlabel('Decoded frame success (%)'); ax.set_ylabel('Surrogate frame success (%)')
ax.set_title('(a) Calibration', pad=4)
ax.legend(handles=[Line2D([], [], ls='--', color='black', lw=1.0, label='$y=x$ (ideal)'),
                   Line2D([], [], marker='o', ls='', color=BLUE, ms=6, mec='black', label='Pooled (890 frames)'),
                   Line2D([], [], marker='o', ls='', color='0.62', ms=4, label='Per realization')],
          frameon=True, edgecolor='0.7', loc='lower right', fontsize=6.2)
ax.grid(True, color='0.94', lw=0.45); ax.set_axisbelow(True)

ax = axes[1]
tb = pd.read_csv(os.path.join(HERE, '结果_20dB', 'table_bias_perregime.csv'))
ax.axvspan(0.26, 0.67, color='#FBE9E7', lw=0, zorder=1)
ax.plot(tb.delta, tb.BO, '-', color=GREEN, lw=1.8, marker='o', ms=3.2, label='GRU + back-off', zorder=4)
ax.plot(tb.delta, tb.point, '-', color=ORANGE, lw=1.8, marker='s', ms=3.2, label='GRU point', zorder=3)
i0 = int(np.argmin(np.abs(tb.delta.values)))
ax.scatter([tb.delta.iloc[i0]], [tb.BO.iloc[i0]], s=110, marker='*', color=GREEN,
           edgecolors='black', lw=0.4, zorder=6)
ax.scatter([tb.delta.iloc[i0]], [tb.point.iloc[i0]], s=110, marker='*', color=ORANGE,
           edgecolors='black', lw=0.4, zorder=6)
ax.set_xlabel(r'Criterion bias $\delta$ (dB);  $\delta>0$: optimistic')
ax.set_ylabel('Goodput (bit/sym)')
ax.set_title('(b) Sensitivity to criterion bias', pad=4)
ax.legend(frameon=True, edgecolor='0.7', loc='lower left', fontsize=6.6)
ax.grid(True, color='0.94', lw=0.45); ax.set_axisbelow(True)
ax.text(0.465, ax.get_ylim()[0] + 0.06, 'measured\n0.26-0.67 dB', ha='center', fontsize=5.9, color='#8E3B20')
fig.tight_layout(pad=0.4, w_pad=1.5)
fig.savefig(os.path.join(OUT, 'Fig7_upgrade.png'), bbox_inches='tight', facecolor='white')
plt.close(fig)
print('图7 ✓ 池化位置: %s' % np.round(sur - dec, 1))
