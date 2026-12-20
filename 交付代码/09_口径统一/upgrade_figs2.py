# -*- coding: utf-8 -*-
"""重做图 6（口径统一为分档退避）与图 9（修文字重叠）。"""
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
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({'font.family': 'Arial', 'font.size': 8.5, 'axes.labelsize': 9,
                     'axes.titlesize': 9, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
                     'legend.fontsize': 7, 'axes.linewidth': 0.9,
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


def closure(gamma):
    n = len(tt)
    net = np.zeros(n); hard = np.zeros(n); flo = np.zeros(n); un = np.zeros(n); vio = np.zeros(n)
    sel = np.full(n, np.nan)
    for i in range(n):
        if tt[i] < R.HARD:
            hard[i] = 1; continue
        if R.IDX[R.jgrid(tt[i])] < 0:
            flo[i] = 1; continue
        i2 = R.IDX[R.jgrid(gamma[i])]
        if i2 < 0:
            un[i] = 1; continue
        Rr = R.RS[i2]; sel[i] = Rr
        if float(np.interp(tt[i], R.Sg, R.MI[i2], left=0, right=R.MI[i2, -1])) + 1e-9 >= Rr:
            net[i] = Rr
        else:
            vio[i] = 1
    return net, hard, flo, un, vio, sel


net, hard, flo, un, vio, sel = closure(gamB)
print('分档退避：地板 %.2f%% 未发 %.2f%% 报废 %.2f%% 合计 %.2f%%' %
      (100 * flo.mean(), 100 * un.mean(), 100 * vio.mean(),
       100 * (flo + hard + un + vio).mean()))

LEVELS = ['weak', 'moderate', 'strong', 'v. strong']
g = np.linspace(-8, 24, 400)
jg = np.array([R.RACH[R.jgrid(v)] if R.IDX[R.jgrid(v)] >= 0 else np.nan for v in g])

fig, axes = plt.subplots(2, 2, figsize=(7.0, 5.2))
for ax, L in zip(axes.ravel(), range(1, 5)):
    mk = lid == L
    ax.fill_between(g, jg, 7.6, color='#FBE9E7', lw=0, zorder=1)
    ax.plot(g, jg, 'k-', lw=1.3, zorder=3, label='Achievable envelope')
    okm = mk & (vio == 0) & (un == 0) & (flo == 0) & (hard == 0)
    wst = mk & (vio == 1)
    wth = mk & (un == 1)
    flr = mk & (flo == 1)
    ax.scatter(tt[okm], sel[okm], s=8, c=BLUE, alpha=0.45, lw=0, marker='o', zorder=4)
    ax.scatter(tt[wst], sel[wst], s=38, c=RED, alpha=1.0, lw=1.3, marker='x', zorder=6)
    # 未发与熵地板无净速率赋值，用底部刻度带表示
    ax.scatter(tt[wth], np.full(wth.sum(), 0.18), s=14, c=GREEN, alpha=0.9,
               lw=0, marker='v', zorder=5)
    ax.scatter(tt[flr], np.full(flr.sum(), 0.42), s=12, c=GREY, alpha=0.9,
               lw=0, marker='s', zorder=5)
    fail = 100 * (vio[mk].mean() + un[mk].mean() + flo[mk].mean() + hard[mk].mean())
    ax.set_xlim(-8, 24); ax.set_ylim(0, 7.6)
    ax.set_title('(%s) %s   failure %.1f%%' % ('abcd'[L - 1], LEVELS[L - 1], fail), fontsize=8, pad=3)
    ax.set_xlabel('True SNR (dB)', fontsize=7.4)
    ax.set_ylabel('Selected rate (bit/sym)', fontsize=7.4)
    ax.grid(True, color='0.94', lw=0.4); ax.set_axisbelow(True)
    ax.tick_params(labelsize=7)
    ax.text(23.4, 0.18, 'withheld', fontsize=5.6, va='center', ha='right', color=GREEN)
    ax.text(23.4, 0.45, 'floor', fontsize=5.6, va='center', ha='right', color='0.35')

h = [Line2D([], [], marker='o', ls='', color=BLUE, ms=5, label='Delivered'),
     Line2D([], [], marker='x', ls='', color=RED, ms=6, label='Wasted (over-selection)'),
     Line2D([], [], marker='v', ls='', color=GREEN, ms=6, label='Withheld (no feasible rate)'),
     Line2D([], [], marker='s', ls='', color=GREY, ms=5, label='Entropy floor'),
     Line2D([], [], ls='-', color='black', lw=1.2, label='Achievable envelope')]
fig.legend(handles=h, loc='lower center', ncol=5, frameon=True, edgecolor='0.7',
           fontsize=6.6, bbox_to_anchor=(0.5, -0.03))
fig.tight_layout(pad=0.4, w_pad=0.7, h_pad=0.9, rect=[0, 0.055, 1, 1])
fig.savefig(os.path.join(OUT, 'Fig6_upgrade.png'), bbox_inches='tight', facecolor='white')
plt.close(fig)
print('图6 ✓ 已按分档退避统一口径')

# ---------------- 图 9 ----------------
pts9 = [('Main, 52%', 2.251, 1.827, '+23.2%', 52.0, None),
        ('Main, 61%', 2.401, 2.047, '+17.3%', 61.1, None),
        ('Hold-out', 2.133, 1.784, '+19.6%', 49.8, None)]
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7), gridspec_kw={'width_ratios': [1.5, 1]})
ax = axes[0]
ys = np.arange(len(pts9))[::-1]
for k, (nm, pv, mv, gain, succ, _) in enumerate(pts9):
    ax.plot([mv, pv], [ys[k], ys[k]], '-', color='0.65', lw=1.2, zorder=2)
    ax.scatter(mv, ys[k], s=70, marker='s', color=ORANGE, edgecolors='black', lw=0.5, zorder=4)
    ax.scatter(pv, ys[k], s=70, marker='o', color=BLUE, edgecolors='black', lw=0.5, zorder=4)
    ax.text(max(pv, mv) + 0.06, ys[k], gain, va='center', fontsize=8, color=RED, fontweight='bold')
    ax.text(1.70, ys[k], 'success %.1f%%' % succ, va='center', fontsize=6.4, color='0.35')
ax.set_yticks(ys); ax.set_yticklabels([p[0] for p in pts9], fontsize=7.6)
ax.set_xlabel('Decoded goodput (bit/sym)')
ax.set_xlim(1.66, 2.62)
ax.set_title('(a) Paired comparison at matched reliability', pad=6)
ax.legend(handles=[Line2D([], [], marker='o', ls='', color=BLUE, ms=6, label='Continuous PCS'),
                   Line2D([], [], marker='s', ls='', color=ORANGE, ms=6, label='Rate-capped MCS')],
          frameon=True, edgecolor='0.7', loc='lower right', fontsize=6.6)
ax.xaxis.grid(True, color='0.94', lw=0.45); ax.set_axisbelow(True)

ax = axes[1]
ds = np.array([-0.44, -0.90, 0.00])
ax.axvline(0, color='black', ls='--', lw=0.9, zorder=1)
ax.plot([-7.43, 6.06], [ys[0], ys[0]], '-', color=GREEN, lw=1.4, zorder=3)
ax.plot([-7.43, 6.06], [ys[0], ys[0]], '|', color=GREEN, ms=8, mew=1.4)
for k in range(3):
    ax.scatter(ds[k], ys[k], s=60, color=GREEN, edgecolors='black', lw=0.5, zorder=4)
ax.text(0.5, ys[1], 'paired CI available\nonly for 52% point', fontsize=5.8, color='0.4', va='center')
ax.set_yticks(ys); ax.set_yticklabels([])
ax.set_xlabel('Success-rate difference PCS − MCS (pp)')
ax.set_xlim(-10, 9)
ax.set_title('(b) Reliability matching', pad=6)
ax.xaxis.grid(True, color='0.94', lw=0.45); ax.set_axisbelow(True)
fig.tight_layout(pad=0.4, w_pad=1.0)
fig.savefig(os.path.join(OUT, 'Fig9_upgrade.png'), bbox_inches='tight', facecolor='white')
plt.close(fig)
print('图9 ✓')
