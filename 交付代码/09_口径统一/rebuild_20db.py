# -*- coding: utf-8 -*-
"""20 dB 主结果：重算配对检验、离散化消融、等失败率对照、损失分解，并重画图 5/6/7。"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R
R.KDEF = 1.5          # 20 dB 下由锚定 0.75 dB 定出的退避系数

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
V3 = os.path.join(ROOT, '修改V3')
OUT = os.path.join(HERE, '结果_20dB')
FIG = os.path.join(OUT, 'figs')
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 9,
    'axes.titlesize': 9.5, 'xtick.labelsize': 7.5, 'ytick.labelsize': 8,
    'legend.fontsize': 7.2, 'axes.linewidth': 0.8,
    'xtick.direction': 'in', 'ytick.direction': 'in',
    'savefig.dpi': 300, 'pdf.fonttype': 42,
})
GREEN, SKY, SALMON, ORANGE, DARK = '#8FBF95', '#A8CFE2', '#E99489', '#F2BF8B', '#2E2E2E'
LEVELS = ['weak', 'moderate', 'strong', 'very_strong']
TITLES = {'weak': '(a) weak  ($r_0$ = 20 mm)', 'moderate': '(b) moderate  ($r_0$ = 5 mm)',
          'strong': '(c) strong  ($r_0$ = 2 mm)', 'very_strong': '(d) very strong  ($r_0$ = 1 mm)'}
XLAB = ['Fixed', 'Persistence', 'GRU point', 'GRU+back-off\n(k = 1.5)', 'Genie']
METHODS = ['Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie']

d = pd.read_csv(os.path.join(OUT, 'frames_20dB.csv'))
ci = pd.read_csv(os.path.join(OUT, 'table_ci.csv')).set_index('method')
t, mu, sg, pe = d.t.values, d.mu.values, d.sg.values, d.pe.values
lid, imp = d.lid.values, d.imp.values


def box(ax):
    for s in ax.spines.values():
        s.set_visible(True); s.set_linewidth(0.8)
    ax.yaxis.grid(True, color='0.9', lw=0.5); ax.set_axisbelow(True)


def save(fig, name):
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(FIG, f'{name}.{ext}'), bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('  ->', name)


# ---------- 配对检验（实现级） ----------
def paired(a, b):
    diffs = []
    for p in np.unique(imp):
        s = imp == p
        diffs.append(a[s].mean() - b[s].mean())
    diffs = np.array(diffs)
    npos = int((diffs > 0).sum())
    from math import comb
    n = len(diffs)
    k = max(npos, n - npos)
    pval = min(1.0, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n)
    return diffs.mean(), npos, n, pval


print('配对检验（20 dB）:')
for a, b in [('GRU-BO', 'GRU'), ('GRU-BO', 'Fixed'), ('GRU-BO', 'MCS-BO'), ('GRU', 'Fixed')]:
    m, npos, n, p = paired(d[a].values, d[b].values)
    print(f'  {a} vs {b}: {m:+.4f} ({npos}/{n}, p={p:.3f})')

# ---------- 图 5：分档吞吐 ----------
fig, axes = plt.subplots(2, 2, figsize=(7.6, 7.6))
for k, L in enumerate(LEVELS):
    ax = axes.flat[k]
    s = lid == k + 1
    v, lo, hi = [], [], []
    rng = np.random.default_rng(3)
    imps = np.unique(imp[s])
    for m in METHODS:
        v.append(d[m].values[s].mean())
        bs = np.array([d[m].values[s & (imp == p)].mean() for p in imps])
        idx = rng.integers(0, len(bs), (2000, len(bs)))
        mm = bs[idx].mean(axis=1)
        lo.append(np.percentile(mm, 2.5)); hi.append(np.percentile(mm, 97.5))
    v, lo, hi = map(np.array, (v, lo, hi))
    x = np.arange(5)
    err = [np.maximum(v - lo, 0), np.maximum(hi - v, 0)]
    ax.bar(x, v, 0.62, color=[GREEN, SKY, SALMON, ORANGE, DARK], edgecolor='black',
           linewidth=0.5, yerr=err, capsize=2.5, error_kw=dict(elinewidth=0.8, ecolor='0.25'), zorder=3)
    for i, val in enumerate(v):
        ax.text(x[i], v[i] + err[1][i] + 0.04 * max(v), '%.2f' % val, ha='center', fontsize=6.8)
    ax.set_xticks(x); ax.set_xticklabels(XLAB, fontsize=6.5)
    ax.set_title(TITLES[L], pad=3)
    if k % 2 == 0:
        ax.set_ylabel('Goodput (bit/sym)')
    ax.set_ylim(0, max(hi) * 1.22)
    box(ax)
fig.tight_layout(h_pad=1.4, w_pad=1.0)
save(fig, 'Fig5_goodput_20dB')

# ---------- 图 6：决策图 ----------
fig, axes = plt.subplots(2, 2, figsize=(8.4, 6.0))
for k, L in enumerate(LEVELS):
    ax = axes.flat[k]
    s = lid == k + 1
    ax.fill_between(R.GRID, R.RACH, 7.2, color='#F7E4E1', lw=0, zorder=1)
    ax.plot(R.GRID, R.RACH, '-', color='black', lw=1.5, zorder=3, label='$R_{ach}(t)$')
    g = mu[s] - R.MARGIN - R.KDEF * sg[s]
    Rstar = np.array([R.RS[R.IDX[R.jgrid(x)]] if R.IDX[R.jgrid(x)] >= 0 else 0 for x in g])
    ok = d['GRU-BO'].values[s] > 0
    ax.scatter(t[s][ok], Rstar[ok], s=14, c='#2E7D32', alpha=0.55, edgecolors='white',
               linewidths=0.25, zorder=4, label='delivered')
    ax.scatter(t[s][~ok], Rstar[~ok], s=16, c='#C0392B', alpha=0.85, edgecolors='none',
               zorder=5, label='wasted')
    ax.text(0.035, 0.06, 'waste %.1f%%' % (100 * (~ok).mean()), transform=ax.transAxes,
            fontsize=8, color='#C0392B', va='bottom',
            bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='none', alpha=0.85))
    ax.set_xlim(-6, 32); ax.set_ylim(0, 7.2)
    ax.set_xticks(range(-5, 31, 5)); ax.set_yticks(range(0, 8, 2))
    ax.set_title(TITLES[L], pad=3)
    if k % 2 == 0:
        ax.set_ylabel('Selected net rate $R^{*}$ (bit/sym)')
    if k >= 2:
        ax.set_xlabel('True SNR $t$ (dB)')
    ax.xaxis.grid(True, color='0.9', lw=0.5); ax.yaxis.grid(True, color='0.9', lw=0.5)
    ax.set_axisbelow(True); box(ax)
h, l = axes.flat[0].get_legend_handles_labels()
fig.legend(h, l, ncol=3, frameon=False, loc='upper center', bbox_to_anchor=(0.5, 1.02),
           handlelength=1.6, columnspacing=1.8)
fig.tight_layout(rect=[0, 0, 1, 0.95], h_pad=1.4, w_pad=1.0)
save(fig, 'Fig6_decision_map_20dB')

# ---------- 图 7：损失分解 ----------
g = mu - R.MARGIN - R.KDEF * sg
jg = np.array([R.jgrid(x) for x in g]); i = R.IDX[jg]
okk = i >= 0
Rs = np.zeros_like(t); Rs[okk] = R.RS[i[okk]]
mi = np.array([np.interp(t[k], R.Sg, R.MI[i[k]]) if okk[k] else 0 for k in range(len(t))])
deliv = okk & (t >= R.HARD) & (mi + 1e-9 >= Rs)
waste = okk & (t >= R.HARD) & (~deliv)
genie = np.array([float(np.interp(x, R.GRID, R.RACH)) for x in t])
used = np.where(deliv, Rs, 0.0)
consv = np.where(deliv, genie - Rs, 0.0)
wloss = np.where(waste, genie, 0.0)
uloss = np.where(~okk, genie, 0.0)
rows = []
for i2 in range(1, 5):
    s = lid == i2
    rows.append([LEVELS[i2 - 1], used[s].mean(), consv[s].mean(), wloss[s].mean(), uloss[s].mean(), genie[s].mean()])
rows.append(['overall', used.mean(), consv.mean(), wloss.mean(), uloss.mean(), genie.mean()])
dd = pd.DataFrame(rows, columns=['level', 'used', 'conserv', 'waste', 'unav', 'genie'])
dd.to_csv(os.path.join(OUT, 'table_loss.csv'), index=False, encoding='utf-8-sig')
print(dd.round(3).to_string(index=False))
fig, ax = plt.subplots(figsize=(6.2, 2.9))
x = np.arange(len(dd))
ax.bar(x, dd.used, 0.6, color='#8FBF95', edgecolor='black', linewidth=0.5, label='delivered', zorder=3)
ax.bar(x, dd.conserv, 0.6, bottom=dd.used, color='#F2C57C', edgecolor='black', linewidth=0.5,
       label='conservative loss', zorder=3)
ax.bar(x, dd.waste, 0.6, bottom=dd.used + dd.conserv, color='#E8907B', edgecolor='black',
       linewidth=0.5, label='waste loss', zorder=3)
for i2 in range(len(dd)):
    ax.text(x[i2], dd.genie[i2] + 0.04, '%.2f' % dd.genie[i2], ha='center', fontsize=6.8)
ax.set_xticks(x); ax.set_xticklabels(['weak', 'moderate', 'strong', 'v. strong', 'overall'], fontsize=7.5)
ax.set_ylabel('Goodput (bit/sym)')
ax.set_title('Where the Genie gap goes  (20 dB nominal)')
ax.legend(frameon=False, ncol=2, loc='upper left', fontsize=6.6)
ax.set_ylim(0, dd.genie.max() * 1.25)
box(ax)
save(fig, 'Fig7_loss_20dB')
print('done')
