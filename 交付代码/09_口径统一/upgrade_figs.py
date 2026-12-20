# -*- coding: utf-8 -*-
"""按审稿建议生成论文级升级版图（候选，不替换文档）。

图 3  精度—复杂度权衡
图 4  分面森林图
图 5  失败构成 + 变化量双面板
图 6  帧级决策二维密度图
图 7  校准图 + 偏差敏感性
图 9  PCS/MCS 配对效应图
"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

HERE = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\09_口径统一"
sys.path.insert(0, HERE)
import rerun_v4 as R

OUT = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\图升级_候选"
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    'font.family': 'Arial', 'font.size': 8.5,
    'axes.labelsize': 9, 'axes.titlesize': 9,
    'xtick.labelsize': 8, 'ytick.labelsize': 8,
    'legend.fontsize': 7, 'axes.linewidth': 0.9,
    'xtick.direction': 'in', 'ytick.direction': 'in',
    'savefig.dpi': 400, 'pdf.fonttype': 42,
})
# 统一学术配色
BLUE, ORANGE, GREEN, RED, GREY = '#2878B5', '#E68632', '#3A9D75', '#C94C4C', '#929292'

S = R.S
mu = S['muTe'].ravel() + 5
tt = S['trueTe'].ravel() + 5
lid = S['lidTe'].ravel().astype(int)
imp = S['impTe'].ravel().astype(int)
muV = S['muVa'].ravel() + 5
ttV = S['trueVa'].ravel() + 5
lidV = S['lidVa'].ravel().astype(int)
sV = muV - ttV
m90 = {k: float(np.quantile(sV[lidV == k], 0.90)) for k in range(1, 5)}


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


gamB = np.array([mu[i] - m90[lid[i]] for i in range(len(mu))])
gamG = mu - R.MARGIN
gamP = S['persTe'].ravel() + 5 - R.MARGIN
T55 = R.RS[int(np.argmin(np.abs(R.RS - (5.5 - (1 - R.R_FEC) * 8))))]


def closure_fixed(i2):
    n = len(tt)
    net = np.zeros(n); hard = np.zeros(n); flo = np.zeros(n); vio = np.zeros(n)
    tgt = R.RS[i2]
    for i in range(n):
        if tt[i] < R.HARD:
            hard[i] = 1; continue
        if R.IDX[R.jgrid(tt[i])] < 0:
            flo[i] = 1; continue
        if float(np.interp(tt[i], R.Sg, R.MI[i2], left=0, right=R.MI[i2, -1])) + 1e-9 >= tgt:
            net[i] = tgt
        else:
            vio[i] = 1
    return net, hard, flo, np.zeros(n), vio, np.full(n, tgt)


STRATS = [('Fixed', None, int(np.argmin(np.abs(R.RS - T55)))),
          ('Persistence', gamP, None), ('GRU', gamG, None),
          ('GRU+Back-off', gamB, None), ('Genie', tt - R.MARGIN, None)]
LEVELS = ['weak', 'moderate', 'strong', 'v. strong']

# ==================== 图 3 ====================
abl = pd.read_csv(os.path.join(HERE, '..', '..', '修改V3', 'tables', 'ablation_18.csv')) \
    if os.path.exists(os.path.join(HERE, '..', '..', '修改V3', 'tables', 'ablation_18.csv')) else None
if abl is None:
    for cand in [r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\tables\ablation_18.csv",
                 r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step07_窗口与结构消融\ablation_18.csv"]:
        if os.path.exists(cand):
            abl = pd.read_csv(cand); break
if abl is not None:
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9))
    ax = axes[0]
    names = ['KF(1st)', 'Linear-AR', 'AR-KF', 'Persistence', 'GRU']
    rmse = [2.816, 2.545, 2.547, 2.816, 2.214]
    mae = [1.891, 1.683, 1.690, 1.890, 1.368]
    cols = [GREY, GREY, GREY, GREY, BLUE]
    b = ax.bar(range(5), rmse, 0.62, color=cols, edgecolor='black', lw=0.5, zorder=3)
    for j, v in enumerate(rmse):
        ax.text(j, v + 0.05, '%.2f' % v, ha='center', fontsize=6.8)
    ax.set_xticks(range(5)); ax.set_xticklabels(names, fontsize=6.6, rotation=16, ha='right')
    ax.set_ylabel('Test RMSE (dB)'); ax.set_ylim(0, 3.2)
    ax.set_title('(a) Predictor comparison', pad=4)
    ax.grid(True, axis='y', color='0.93', lw=0.45); ax.set_axisbelow(True)

    ax = axes[1]
    Ls = sorted(abl.L.unique())
    mk = {1: 'o', 2: 's', 3: '^'}
    for L in Ls:
        s = abl[abl.L == L]
        ax.scatter(s.params, s.rmse, s=s.H * 2.6, marker=mk.get(L, 'o'), alpha=0.75,
                   color=BLUE if L == 2 else (ORANGE if L == 1 else GREEN),
                   edgecolors='black', lw=0.5, label='L=%d' % L, zorder=4)
    ax.errorbar(abl.params, abl.rmse, yerr=abl.se, fmt='none', ecolor='0.6', lw=0.6, capsize=1.5, zorder=2)
    best = abl[abl.rmse == abl.rmse.min()]
    ax.scatter(best.params, best.rmse, s=110, marker='*', color='#B8860B',
               edgecolors='black', lw=0.4, zorder=6)
    ax.annotate('best RMSE', (best.params.iloc[0], best.rmse.iloc[0]),
                textcoords='offset points', xytext=(10, -14), fontsize=6.2, color='#B8860B')
    sel = abl[(abl.L == 2) & (abl.H == 8)]
    if len(sel):
        ax.scatter(sel.params, sel.rmse, s=200, facecolors='none', edgecolors=RED, lw=1.8, zorder=5)
        ax.annotate('selected L2-H8\n657 params, %.3f dB' % sel.rmse.iloc[0],
                    (sel.params.iloc[0], sel.rmse.iloc[0]),
                    textcoords='offset points', xytext=(-96, 26), fontsize=6.4, color=RED,
                    arrowprops=dict(arrowstyle='->', color=RED, lw=0.9))
    ax.set_xscale('log'); ax.set_xlabel('Trainable parameters'); ax.set_ylabel('RMSE (dB)')
    ax.set_title('(b) Accuracy-complexity trade-off', pad=4)
    ax.grid(True, which='both', color='0.93', lw=0.45); ax.set_axisbelow(True)
    ax.legend(frameon=True, edgecolor='0.7', title='GRU layers', title_fontsize=6.4)
    fig.tight_layout(pad=0.4, w_pad=1.2)
    fig.savefig(os.path.join(OUT, 'Fig3_upgrade.png'), bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('图3 ✓')

# ==================== 图 4 ====================
res = {}
for lv_i, (nm, g, fx) in enumerate(STRATS):
    net = closure_fixed(fx)[0] if fx is not None else closure(g)[0]
    for L in range(1, 5):
        mk = lid == L
        us = np.unique(imp[mk])
        per = np.array([net[mk & (imp == u)].mean() for u in us])
        res[(nm, L)] = (per.mean(), 1.96 * per.std(ddof=1) / np.sqrt(len(per)))

fig, axes = plt.subplots(1, 4, figsize=(7.4, 2.7), sharey=False)
COL = {'Fixed': GREY, 'Persistence': ORANGE, 'GRU': BLUE, 'GRU+Back-off': GREEN, 'Genie': '#555555'}
for ax, L in zip(axes, range(1, 5)):
    ys = np.arange(len(STRATS))[::-1]
    for ni, (nm, _, _) in enumerate(STRATS):
        m, e = res[(nm, L)]
        ax.errorbar(m, ys[ni], xerr=e, fmt='o', ms=5, color=COL[nm],
                    ecolor=COL[nm], elinewidth=0.9, capsize=2.2, zorder=4)
    gx = res[('Genie', L)][0]
    ax.axvline(gx, ls='--', color='0.55', lw=0.9, zorder=1)
    ax.set_yticks(np.arange(len(STRATS))[::-1])
    ax.set_yticklabels([s[0] for s in STRATS] if ax is axes[0] else [], fontsize=6.6)
    ax.set_xlabel('Goodput (bit/sym)', fontsize=7.6)
    ax.set_title('(%s) %s' % ('abcd'[L - 1], LEVELS[L - 1]), fontsize=8, pad=3)
    ax.grid(True, axis='x', color='0.93', lw=0.45); ax.set_axisbelow(True)
    ax.tick_params(labelsize=6.8)
fig.tight_layout(pad=0.3, w_pad=0.5)
fig.savefig(os.path.join(OUT, 'Fig4_upgrade.png'), bbox_inches='tight', facecolor='white')
plt.close(fig)
print('图4 ✓')

# ==================== 图 5 ====================
netG, hG, flG, unG, vioG, _ = closure(gamG)
netB, hB, flB, unB, vioB, _ = closure(gamB)
comp = pd.DataFrame({
    'GRU point': [100 * flG.mean(), 100 * vioG.mean(), 100 * unG.mean()],
    'GRU+Back-off': [100 * flB.mean(), 100 * vioB.mean(), 100 * unB.mean()],
}, index=['Entropy floor', 'Over-selection (wasted)', 'Withheld (no feasible rate)'])
tot = comp.sum()

fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.9), gridspec_kw={'width_ratios': [1, 1.15]})
ax = axes[0]
x = np.arange(2); labels = list(comp.columns)
C5 = [GREY, RED, BLUE]
bot = np.zeros(2)
for k, name in enumerate(comp.index):
    ax.bar(x, comp.loc[name].values, 0.5, bottom=bot, color=C5[k], edgecolor='black',
           lw=0.5, label=name, zorder=3)
    for j in range(2):
        if comp.loc[name].values[j] > 1.2:
            ax.text(x[j], bot[j] + comp.loc[name].values[j] / 2, '%.1f' % comp.loc[name].values[j],
                    ha='center', va='center', fontsize=7, color='white' if k else 'black')
    bot += comp.loc[name].values
for j in range(2):
    ax.text(x[j], bot[j] + 0.7, 'Total %.1f%%' % tot.iloc[j], ha='center', fontsize=7.5)
ax.set_xticks(x); ax.set_xticklabels(['GRU\npoint', 'GRU+back-off\n(calibrated)'], fontsize=7.4)
ax.set_ylabel('Failure composition (%)'); ax.set_ylim(0, max(tot) * 1.25)
ax.legend(frameon=True, edgecolor='0.7', fontsize=6.2, loc='upper right')
ax.yaxis.grid(True, color='0.93', lw=0.45); ax.set_axisbelow(True)
ax.set_title('(a) Composition', pad=4)

ax = axes[1]
delta = comp['GRU+Back-off'].values - comp['GRU point'].values
ys = np.arange(3)[::-1]
for k in range(3):
    ax.barh(ys[k], delta[k], 0.5, color=(GREEN if delta[k] < 0 else RED), edgecolor='black', lw=0.4, zorder=3)
    ax.text(delta[k] + (0.4 if delta[k] >= 0 else -0.4), ys[k], '%+.1f pp' % delta[k],
            va='center', ha='left' if delta[k] >= 0 else 'right', fontsize=7)
ax.axvline(0, color='black', lw=0.9)
ax.set_yticks(ys); ax.set_yticklabels(comp.index, fontsize=7)
ax.set_xlabel('Change in failure share (pp)'); ax.set_xlim(delta.min() - 5, delta.max() + 5)
ax.set_title('(b) Shift induced by back-off', pad=4)
ax.xaxis.grid(True, color='0.93', lw=0.45); ax.set_axisbelow(True)
fig.tight_layout(pad=0.4, w_pad=1.4)
fig.savefig(os.path.join(OUT, 'Fig5_upgrade.png'), bbox_inches='tight', facecolor='white')
plt.close(fig)
print('图5 ✓')

# ==================== 图 6 ====================
fig, axes = plt.subplots(2, 2, figsize=(7.0, 5.0))
g = np.linspace(-8, 24, 400)
jg = np.array([R.RACH[R.jgrid(v)] if R.IDX[R.jgrid(v)] >= 0 else 0 for v in g])
for ax, L in zip(axes.ravel(), range(1, 5)):
    mk = lid == L
    ax.fill_between(g, jg, 7.6, color='#FBE9E7', lw=0, zorder=1)
    ax.plot(g, jg, 'k-', lw=1.3, zorder=3)
    okm = mk & (vioG == 0) & (flG == 0) & (unG == 0)
    wst = mk & (vioG == 1)
    wth = mk & (unG == 1)
    flr = mk & (flG == 1)
    # 用实际选定速率
    _, _, _, _, _, selB = closure(gamB)
    ax.scatter(tt[okm], selB[okm], s=7, c=BLUE, alpha=0.55, lw=0, marker='o', zorder=4, label='Delivered')
    ax.scatter(tt[wst], selB[wst], s=16, c=RED, alpha=0.85, lw=0, marker='x', zorder=5, label='Wasted')
    ax.scatter(tt[wth], selB[wth], s=20, c=GREEN, alpha=0.9, lw=0, marker='v', zorder=5, label='Withheld')
    ax.set_xlim(-8, 24); ax.set_ylim(0, 7.6)
    ax.set_title('(%s) %s   failure %.1f%%' % ('abcd'[L - 1], LEVELS[L - 1],
                100 * (vioG[mk].mean() + flG[mk].mean() + unG[mk].mean())), fontsize=8, pad=3)
    ax.set_xlabel('True SNR (dB)', fontsize=7.4); ax.set_ylabel('Selected rate (bit/sym)', fontsize=7.4)
    ax.grid(True, color='0.94', lw=0.4); ax.set_axisbelow(True)
    ax.tick_params(labelsize=7)
h = [Line2D([], [], marker='o', ls='', color=BLUE, ms=5, label='Delivered'),
     Line2D([], [], marker='x', ls='', color=RED, ms=6, label='Wasted (over-selection)'),
     Line2D([], [], marker='v', ls='', color=GREEN, ms=6, label='Withheld (no feasible rate)'),
     Line2D([], [], ls='-', color='black', lw=1.2, label='Achievable envelope')]
fig.legend(handles=h, loc='lower center', ncol=4, frameon=True, edgecolor='0.7', fontsize=7, bbox_to_anchor=(0.5, -0.02))
fig.tight_layout(pad=0.4, w_pad=0.7, h_pad=0.9, rect=[0, 0.05, 1, 1])
fig.savefig(os.path.join(OUT, 'Fig6_upgrade.png'), bbox_inches='tight', facecolor='white')
plt.close(fig)
print('图6 ✓')

# ==================== 图 7 ====================
fr = pd.read_csv(r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\tables_V4\V3_A3_frames_v4.csv")
fr = fr[fr.codeRate.notna()]
lvl = lid[fr.idx.values - 1]
imf = imp[fr.idx.values - 1]
fr = fr.assign(lv=lvl, imp=imf)
pts = []
for L in [1, 2, 3, 4]:
    s = fr[fr.lv == L]
    us = np.unique(s.imp)
    sp = np.array([s[s.imp == u].surrogateOK.mean() for u in us])
    dp = np.array([s[s.imp == u].decodedOK.mean() for u in us])
    pts.append((dp.mean() * 100, sp.mean() * 100,
                1.96 * dp.std(ddof=1) / np.sqrt(len(us)) * 100,
                1.96 * sp.std(ddof=1) / np.sqrt(len(us)) * 100))
pts = np.array(pts)

fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0))
ax = axes[0]
ax.fill_between([0, 100], [0, 100], [100, 100], color='#FBE9E7', lw=0, zorder=1)
ax.plot([0, 100], [0, 100], 'k--', lw=1.0, label='$y=x$ (ideal)', zorder=2)
for k, nm in enumerate(LEVELS):
    ax.errorbar(pts[k, 0], pts[k, 1], xerr=pts[k, 2], yerr=pts[k, 3], fmt='o', ms=6,
                color=BLUE, ecolor='0.55', capsize=2.2, lw=1.0, zorder=4)
    ax.annotate('%s (%+.0f pp)' % (nm, pts[k, 1] - pts[k, 0]), (pts[k, 0], pts[k, 1]),
                textcoords='offset points', xytext=(8, 6), fontsize=6.8)
ax.set_xlim(0, 100); ax.set_ylim(0, 100)
ax.set_xlabel('Decoded frame success (%)'); ax.set_ylabel('Surrogate frame success (%)')
ax.set_title('(a) Calibration', pad=4)
ax.legend(frameon=True, edgecolor='0.7', loc='lower right', fontsize=6.6)
ax.grid(True, color='0.94', lw=0.45); ax.set_axisbelow(True)

ax = axes[1]
tb = pd.read_csv(os.path.join(HERE, '结果_20dB', 'table_bias_perregime.csv'))
ax.axvspan(0.26, 0.67, color='#FBE9E7', lw=0, zorder=1)
ax.plot(tb.delta, tb.BO, '-', color=GREEN, lw=1.8, marker='o', ms=3.2, label='GRU + back-off', zorder=4)
ax.plot(tb.delta, tb.point, '-', color=ORANGE, lw=1.8, marker='s', ms=3.2, label='GRU point', zorder=3)
i0 = int(np.argmin(np.abs(tb.delta.values)))
ax.scatter([tb.delta.iloc[i0]], [tb.BO.iloc[i0]], s=90, marker='*', color=GREEN, edgecolors='black', lw=0.4, zorder=6)
ax.scatter([tb.delta.iloc[i0]], [tb.point.iloc[i0]], s=90, marker='*', color=ORANGE, edgecolors='black', lw=0.4, zorder=6)
ax.set_xlabel(r'Criterion bias $\delta$ (dB);  $\delta>0$: optimistic')
ax.set_ylabel('Goodput (bit/sym)')
ax.set_title('(b) Sensitivity to criterion bias', pad=4)
ax.legend(frameon=True, edgecolor='0.7', loc='lower left', fontsize=6.6)
ax.grid(True, color='0.94', lw=0.45); ax.set_axisbelow(True)
ax.text(0.465, ax.get_ylim()[0] + 0.06, 'measured\n0.26-0.67 dB', ha='center', fontsize=5.9, color='#8E3B20')
fig.tight_layout(pad=0.4, w_pad=1.5)
fig.savefig(os.path.join(OUT, 'Fig7_upgrade.png'), bbox_inches='tight', facecolor='white')
plt.close(fig)
print('图7 ✓')

# ==================== 图 9 ====================
pts9 = [
    ('Main, 52%', 2.251, 1.827, '+23.2%', '52.0 / 51.9', 23.2),
    ('Main, 61%', 2.401, 2.047, '+17.3%', '61.1 / 61.1', 17.3),
    ('Hold-out', 2.133, 1.784, '+19.6%', '49.8 / 49.8', 19.6),
]
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7), gridspec_kw={'width_ratios': [1.5, 1]})
ax = axes[0]
ys = np.arange(len(pts9))[::-1]
for k, (nm, pv, mv, gain, succ, g) in enumerate(pts9):
    ax.plot([mv, pv], [ys[k], ys[k]], '-', color='0.65', lw=1.2, zorder=2)
    ax.scatter(mv, ys[k], s=70, marker='s', color=ORANGE, edgecolors='black', lw=0.5, zorder=4)
    ax.scatter(pv, ys[k], s=70, marker='o', color=BLUE, edgecolors='black', lw=0.5, zorder=4)
    ax.text(max(pv, mv) + 0.06, ys[k], gain, va='center', fontsize=8, color=RED, fontweight='bold')
    ax.text(1.70, ys[k] + 0.22, 'success %.1f%%' % float(succ.split(' / ')[0]), fontsize=6.2, color='0.35')
ax.set_yticks(ys); ax.set_yticklabels([p[0] for p in pts9], fontsize=7.6)
ax.set_xlabel('Decoded goodput (bit/sym)')
ax.set_xlim(1.68, 2.60)
ax.set_title('(a) Paired comparison at matched reliability', pad=4)
ax.legend(handles=[Line2D([], [], marker='o', ls='', color=BLUE, ms=6, label='Continuous PCS'),
                   Line2D([], [], marker='s', ls='', color=ORANGE, ms=6, label='Rate-capped MCS')],
          frameon=True, edgecolor='0.7', loc='lower right', fontsize=6.6)
ax.xaxis.grid(True, color='0.94', lw=0.45); ax.set_axisbelow(True)

ax = axes[1]
ds = [-0.44, -0.90, 0.00]
cis = [(-7.43, 6.06), None, None]
for k in range(3):
    ax.scatter(ds[k], ys[k], s=60, color=GREEN, edgecolors='black', lw=0.5, zorder=4)
    if cis[k]:
        ax.plot(cis[k], [ys[k], ys[k]], '-', color=GREEN, lw=1.4, zorder=3)
        ax.plot(cis[k], [ys[k], ys[k]], '|', color=GREEN, ms=8, mew=1.4)
ax.axvline(0, color='black', ls='--', lw=0.9)
ax.set_yticks(ys); ax.set_yticklabels([])
ax.set_xlabel('Success-rate difference\nPCS - MCS (pp)')
ax.set_xlim(-10, 8)
ax.set_title('(b) Reliability matching', pad=4)
ax.xaxis.grid(True, color='0.94', lw=0.45); ax.set_axisbelow(True)
fig.tight_layout(pad=0.4, w_pad=1.0)
fig.savefig(os.path.join(OUT, 'Fig9_upgrade.png'), bbox_inches='tight', facecolor='white')
plt.close(fig)
print('图9 ✓')

print('\n全部输出目录:', OUT)
