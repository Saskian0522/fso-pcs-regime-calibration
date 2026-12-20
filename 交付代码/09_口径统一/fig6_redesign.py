# -*- coding: utf-8 -*-
"""图 6 重设计：干净的可达边界决策图 + 底部状态带。"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

HERE = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\09_口径统一"
sys.path.insert(0, HERE)
import rerun_v4 as R

OUT = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\图升级_候选"
plt.rcParams.update({'font.family': 'Arial', 'font.size': 8.5, 'axes.labelsize': 9,
                     'axes.titlesize': 9, 'xtick.labelsize': 7.8, 'ytick.labelsize': 7.8,
                     'legend.fontsize': 6.8, 'axes.linewidth': 0.9,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 400, 'pdf.fonttype': 42})
BLUE, ORANGE, GREEN, RED, GREY = '#2878B5', '#E68632', '#3A9D75', '#C94C4C', '#929292'

S = R.S
mu = S['muTe'].ravel() + 5
tt = S['trueTe'].ravel() + 5
lid = S['lidTe'].ravel().astype(int)
muV = S['muVa'].ravel() + 5
ttV = S['trueVa'].ravel() + 5
lidV = S['lidVa'].ravel().astype(int)
sV = muV - ttV
m90 = {k: float(np.quantile(sV[lidV == k], 0.90)) for k in range(1, 5)}
gamB = np.array([mu[i] - m90[lid[i]] for i in range(len(mu))])

n = len(tt)
flo = np.zeros(n, bool); un = np.zeros(n, bool); vio = np.zeros(n, bool)
sel = np.full(n, np.nan)
for i in range(n):
    if tt[i] < R.HARD:
        continue
    if R.IDX[R.jgrid(tt[i])] < 0:
        flo[i] = True; continue
    i2 = R.IDX[R.jgrid(gamB[i])]
    if i2 < 0:
        un[i] = True; continue
    Rr = R.RS[i2]; sel[i] = Rr
    if float(np.interp(tt[i], R.Sg, R.MI[i2], left=0, right=R.MI[i2, -1])) + 1e-9 < Rr:
        vio[i] = True

LEVELS = ['weak', 'moderate', 'strong', 'v. strong']
g = np.linspace(-8, 24, 500)
jg = np.array([R.RACH[R.jgrid(v)] if R.IDX[R.jgrid(v)] >= 0 else np.nan for v in g])

fig, axes = plt.subplots(2, 2, figsize=(7.0, 5.4))
for ax, L in zip(axes.ravel(), range(1, 5)):
    mk = lid == L
    ymax = 7.2
    # 不可达区：极浅灰，仅在边界之上
    ax.fill_between(g, jg, ymax, color='#F4F4F4', lw=0, zorder=0)
    ax.plot(g, jg, '-', color='black', lw=1.4, zorder=4, solid_capstyle='round')

    okm = mk & (vio == 0) & (un == 0) & (flo == 0)
    wst = mk & vio
    wth = mk & un
    flr = mk & flo

    ax.scatter(tt[okm], sel[okm], s=12, color=BLUE, alpha=0.6, lw=0, zorder=5)
    ax.scatter(tt[wst], sel[wst], s=26, facecolors='none', edgecolors=RED,
               lw=0.9, zorder=6)

    # 底部状态带：无速率赋值的帧画成 rug
    band_h = 0.55
    ax.add_patch(Rectangle((-8, 0), 32, band_h, facecolor='#FAFAFA',
                           edgecolor='0.8', lw=0.4, zorder=1))
    ax.vlines(tt[flr], 0, band_h * 0.55, color=GREY, lw=0.9, alpha=0.9, zorder=3)
    ax.vlines(tt[wth], 0, band_h, color=GREEN, lw=1.2, alpha=0.95, zorder=3)

    fail = 100 * (vio[mk].mean() + un[mk].mean() + flo[mk].mean())
    ax.set_xlim(-8, 24); ax.set_ylim(0, ymax)
    ax.set_title('(%s) %s — %d frames, failure %.1f%%' % ('abcd'[L - 1], LEVELS[L - 1],
                 mk.sum(), fail), fontsize=8.0, pad=4)
    if L >= 3:
        ax.set_xlabel('True SNR (dB)', fontsize=7.8)
    if L in (1, 3):
        ax.set_ylabel('Selected rate (bit/sym)', fontsize=7.8)
    ax.grid(True, axis='y', color='0.95', lw=0.4); ax.set_axisbelow(True)
    ax.set_yticks([0, 2, 4, 6])
    ax.text(-7.4, band_h + 0.14, 'no rate assigned', fontsize=5.4, color='0.45')

h = [Line2D([], [], marker='o', ls='', color=BLUE, ms=5, label='Delivered'),
     Line2D([], [], marker='o', ls='', mfc='none', mec=RED, mew=1.0, ms=6, label='Wasted (over-selection)'),
     Line2D([], [], color=GREEN, lw=1.4, label='Withheld (no feasible rate)'),
     Line2D([], [], color=GREY, lw=1.2, label='Entropy floor'),
     Line2D([], [], color='black', lw=1.3, label='Achievable envelope')]
fig.legend(handles=h, loc='lower center', ncol=5, frameon=True, edgecolor='0.75',
           fontsize=6.5, bbox_to_anchor=(0.5, -0.035), handletextpad=0.5, columnspacing=1.4)
fig.tight_layout(pad=0.5, w_pad=0.8, h_pad=1.0, rect=[0, 0.06, 1, 1])
fig.savefig(os.path.join(OUT, 'Fig6_upgrade.png'), bbox_inches='tight', facecolor='white')
plt.close(fig)
print('图6 ✓ 重设计完成')
print('  地板 %.1f%% 未发 %.1f%% 报废 %.1f%%' % (100*flo.mean(), 100*un.mean(), 100*vio.mean()))
