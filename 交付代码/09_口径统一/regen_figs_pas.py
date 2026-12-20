# -*- coding: utf-8 -*-
"""修正 PAS 约束后重画图 4/5/6/10。"""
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

plt.rcParams.update({'font.family': 'Arial', 'font.size': 8.5, 'axes.labelsize': 9,
                     'xtick.labelsize': 7.5, 'ytick.labelsize': 8, 'legend.fontsize': 7,
                     'axes.linewidth': 0.8, 'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 400})
FIG = os.path.join(HERE, '结果_20dB', 'figs')
os.makedirs(FIG, exist_ok=True)

S = R.S
mu = S['muTe'].ravel() + 5; tt = S['trueTe'].ravel() + 5
pe = S['persTe'].ravel() + 5; lid = S['lidTe'].ravel().astype(int)
muV = S['muVa'].ravel() + 5; ttV = S['trueVa'].ravel() + 5
lidV = S['lidVa'].ravel().astype(int)
sV = muV - ttV
m_lv = {k: float(np.quantile(sV[lidV == k], 0.90)) for k in range(1, 5)}

TGT55 = R.RS[int(np.argmin(np.abs(R.RS - (5.5 - (1 - R.R_FEC) * 8))))]


def run(gamma, fixed_cfg=None):
    n = len(tt)
    net = np.zeros(n); hard = np.zeros(n); flo = np.zeros(n); un = np.zeros(n); vio = np.zeros(n)
    sel = np.zeros(n)
    for i in range(n):
        if tt[i] < R.HARD:
            hard[i] = 1; continue
        jt = R.jgrid(tt[i])
        if R.IDX[jt] < 0:
            flo[i] = 1; continue
        if fixed_cfg is not None:
            i2 = fixed_cfg
        else:
            i2 = R.IDX[R.jgrid(gamma[i])]
        if i2 < 0:
            un[i] = 1; continue
        Rr = R.RS[i2]
        if float(np.interp(tt[i], R.Sg, R.MI[i2], left=0, right=R.MI[i2, -1])) + 1e-9 >= Rr:
            net[i] = Rr; sel[i] = Rr
        else:
            vio[i] = 1; sel[i] = Rr
    return net, hard + flo + un + vio, hard, flo, un, vio, sel


gamP = pe - R.MARGIN
gamG = mu - R.MARGIN
gamB = np.array([mu[i] - m_lv[lid[i]] for i in range(len(mu))])
gamGen = tt - R.MARGIN
STRATS = [('Fixed', np.zeros(len(tt)), int(np.argmin(np.abs(R.RS - TGT55)))),
          ('Persistence', gamP, None), ('GRU point', gamG, None),
          ('Calibrated', gamB, None), ('Genie', gamGen, None)]

# ---------- 图4：四档吞吐 ----------
LV = ['weak', 'moderate', 'strong', 'v.strong']
fig, axes = plt.subplots(2, 2, figsize=(6.6, 4.4))
COL = ['#4C9F70', '#7FB3D5', '#F0A868', '#C0392B', '#555555']
res = {}
for ax, lv, k in zip(axes.ravel(), LV, range(1, 5)):
    vals = []
    for name, g, fx in STRATS:
        net = run(g, fx)[0]
        vals.append(net[lid == k].mean())
    res[lv] = vals
    ax.bar(range(5), vals, 0.62, color=COL, edgecolor='black', lw=0.4, zorder=3)
    for j, v in enumerate(vals):
        ax.text(j, v + 0.05, '%.2f' % v, ha='center', fontsize=6.2)
    ax.set_title('(%s) %s' % ('abcd'[k - 1], lv), fontsize=8, pad=2)
    ax.set_xticks(range(5))
    ax.set_xticklabels(['Fixed', 'Persist.', 'GRU', 'Backoff', 'Genie'], fontsize=6.3, rotation=18)
    ax.set_ylabel('Goodput (bit/sym)', fontsize=7.5)
    ax.grid(True, color='0.93', lw=0.4); ax.set_axisbelow(True)
fig.tight_layout(pad=0.4, w_pad=0.6, h_pad=0.8)
fig.savefig(os.path.join(FIG, 'Fig4_new.png'), bbox_inches='tight', facecolor='white')
print('图4 四档:', {k: [round(x, 3) for x in v] for k, v in res.items()})

# ---------- 图5：失败构成（三类） ----------
rows = []
for name, g, fx in [('GRU point', gamG, None), ('Back-off', gamB, None)]:
    net, fail, h, flo, un, vio, sel = run(g, fx)
    rows.append([100 * flo.mean(), 100 * vio.mean(), 100 * un.mean(), 100 * fail.mean()])
r = np.array(rows)
fig, ax = plt.subplots(figsize=(3.4, 2.9))
x = [0, 1]; w = 0.5
b1 = ax.bar(x, r[:, 0], w, label='Entropy floor', color='#999999', edgecolor='black', lw=0.4, zorder=3)
b2 = ax.bar(x, r[:, 1], w, bottom=r[:, 0], label='Over-selection (wasted)', color='#C0392B', edgecolor='black', lw=0.4, zorder=3)
b3 = ax.bar(x, r[:, 2], w, bottom=r[:, 0] + r[:, 1], label='Withheld (no feasible rate)', color='#7FB3D5', edgecolor='black', lw=0.4, zorder=3)
for i in range(2):
    y0 = 0
    for arr, col in [(r[:, 0], 'white'), (r[:, 1], 'white'), (r[:, 2], 'black')]:
        if arr[i] > 1.2:
            ax.text(x[i], y0 + arr[i] / 2, '%.1f' % arr[i], ha='center', va='center', fontsize=7, color=col)
        y0 += arr[i]
    ax.text(x[i], y0 + 0.7, 'Total %.1f%%' % r[i, 3], ha='center', fontsize=7.2)
ax.set_xticks(x); ax.set_xticklabels(['GRU point', 'GRU+back-off\n(calibrated)'], fontsize=7.4)
ax.set_ylabel('Failure composition (%)'); ax.set_ylim(0, max(r[:, 3]) * 1.22)
ax.legend(frameon=True, edgecolor='0.65', fontsize=6.2, loc='upper right')
ax.yaxis.grid(True, color='0.93', lw=0.4); ax.set_axisbelow(True)
fig.tight_layout(pad=0.3)
fig.savefig(os.path.join(FIG, 'Fig5_new.png'), bbox_inches='tight', facecolor='white')
print('图5 构成[地板,报废,未发,合计]:', [[round(x, 2) for x in row] for row in rows])

# ---------- 图6：决策散点 ----------
fig, axes = plt.subplots(2, 2, figsize=(6.6, 4.6))
net, fail, h, flo, un, vio, sel = run(gamB, None)
for ax, lv, k in zip(axes.ravel(), LV, range(1, 5)):
    mk = lid == k
    g = np.linspace(-5, 22, 300)
    jg = np.array([R.RACH[R.jgrid(v)] if R.IDX[R.jgrid(v)] >= 0 else 0 for v in g])
    ax.fill_between(g, jg, 7.2, color='#FADBD8', alpha=0.55, lw=0, zorder=1)
    ax.plot(g, jg, 'k-', lw=1.2, zorder=3)
    ok = mk & (fail == 0)
    ax.scatter(tt[ok], sel[ok], s=5, c='#1E8449', marker='o', lw=0, zorder=4)
    bad = mk & (fail > 0)
    ax.scatter(tt[bad], sel[bad], s=14, c='#C0392B', marker='x', lw=0.8, zorder=5)
    ax.set_xlim(-5, 22); ax.set_ylim(0, 7.2)
    ax.set_title('(%s) %s   waste %.1f%%' % ('abcd'[k - 1], lv, 100 * vio[mk].mean()), fontsize=7.6, pad=2)
    ax.set_xlabel('True SNR t (dB)', fontsize=7); ax.set_ylabel('Selected rate $R^*$ (bit/sym)', fontsize=7)
    ax.grid(True, color='0.93', lw=0.4); ax.set_axisbelow(True)
fig.tight_layout(pad=0.4, w_pad=0.6, h_pad=0.8)
fig.savefig(os.path.join(FIG, 'Fig6_new.png'), bbox_inches='tight', facecolor='white')
print('图6 四档失败率:', [round(100 * fail[lid == k].mean(), 1) for k in range(1, 5)])

# ---------- 图10：可靠性—有效性前沿（28 配置） ----------
bl = pd.read_csv(os.path.join(HERE, '结果_20dB', 'Table_conformal_bylevel.csv'))
cf = pd.read_csv(os.path.join(HERE, '结果_20dB', 'Table_conformal.csv'))
per = bl[(bl['mode'] == 'per-regime') & (bl['level'] == 'overall')].sort_values('alpha')
glo = cf[cf['mode'] == 'global'].sort_values('alpha')
sig = cf[cf['mode'] == 'sigma'].sort_values('alpha')
fig, ax = plt.subplots(figsize=(4.0, 3.3))
ax.plot(glo.failPct, glo.goodput, 's--', color='#2E5E9E', ms=4.5, lw=1.2, label='Global margin', zorder=3)
ax.plot(sig.failPct, sig.goodput, 'o-', color='#C0392B', ms=4.5, lw=1.2, label=r'$\sigma$-normalized', zorder=3)
ax.plot(per.failPct, per.goodput, '^-.', color='#1E8449', ms=6, lw=1.6, label='Per-regime (ours)', zorder=4)
for _, rr in per.iterrows():
    ax.annotate('%d%%' % (rr.alpha * 100), (rr.failPct, rr.goodput), textcoords='offset points',
                xytext=(6, -8), fontsize=6.5, color='#1E8449', fontweight='bold')
ax.set_xlabel('Frame failure rate (%)'); ax.set_ylabel('Goodput (bit/sym)')
ax.grid(True, color='0.93', lw=0.4); ax.set_axisbelow(True)
ax.legend(frameon=True, edgecolor='0.65', loc='lower left')
fig.tight_layout(pad=0.3)
fig.savefig(os.path.join(FIG, 'Fig10_new.png'), bbox_inches='tight', facecolor='white')
print('图10 已重画（28 配置）')
