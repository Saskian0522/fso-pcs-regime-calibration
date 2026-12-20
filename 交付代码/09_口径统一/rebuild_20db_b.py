# -*- coding: utf-8 -*-
"""20 dB 补齐：离散化消融（图 8）、等失败率与偏差敏感性（图 10）、k 扫描、适应点分布。"""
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

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
V3 = os.path.join(ROOT, '修改V3')
OUT = os.path.join(HERE, '结果_20dB')
FIG = os.path.join(OUT, 'figs')
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
S4 = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']
M = CFG.M.to_numpy().astype(float); H = CFG.H_target.to_numpy().astype(float)
RF = 5/6; RS = H - (1 - RF) * np.log2(M)
SH = 5.0
t = S4['trueTe'].ravel() + SH; mu = S4['muTe'].ravel() + SH; sg = S4['sigTe'].ravel()
lid = S4['lidTe'].ravel().astype(int); imp = S4['impTe'].ravel().astype(int)
pe = S4['persTe'].ravel() + SH
GRID = np.arange(-6, 26.0001, 0.05); HARD = R.HARD

# 细网格 MI（28×641）
FINE = np.vstack([np.interp(GRID, Sg, MI[i]) for i in range(len(M))])

plt.rcParams.update({'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 9,
                     'axes.titlesize': 9.5, 'xtick.labelsize': 7.5, 'ytick.labelsize': 8,
                     'legend.fontsize': 7.2, 'axes.linewidth': 0.8,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 300, 'pdf.fonttype': 42})


def box(ax):
    for s in ax.spines.values():
        s.set_visible(True); s.set_linewidth(0.8)
    ax.yaxis.grid(True, color='0.9', lw=0.5); ax.set_axisbelow(True)


def save(fig, name):
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(FIG, f'{name}.{ext}'), bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('  ->', name)


def build(mask):
    feas = FINE[mask] >= RS[mask][:, None]
    rach = np.where(feas, RS[mask][:, None], 0.0).max(axis=0)
    best = np.where(feas, RS[mask][:, None], -np.inf).argmax(axis=0)
    return rach, best, np.where(mask)[0]


def run(mask, k=1.5):
    rach, best, idx = build(mask)
    net = np.zeros_like(t)
    g = mu - R.MARGIN - k * sg
    for i in range(len(t)):
        j = int(np.clip(round((g[i] + 6) / 0.05), 0, len(GRID) - 1))
        if rach[j] <= 0:
            continue
        cand = idx[best[j]]
        if t[i] >= HARD and np.interp(t[i], Sg, MI[cand]) + 1e-9 >= RS[cand]:
            net[i] = RS[cand]
    return net, len(idx)


# ---------- 离散化消融 ----------
print('离散化消融（20 dB, k=1.5）:')
base, n0 = run(np.ones(len(M), bool))
print(f'  continuous: {base.mean():.4f} ({n0} configs)')
cases = [('step 1.0, H>=2', 1.0, 2), ('step 2.0, H>=2', 2.0, 2),
         ('step 0.5, H>=4', 0.5, 4), ('step 0.5, H>=6', 0.5, 6)]
res = {'continuous': base.mean()}
for name, st, hm in cases:
    ong = np.abs((H - hm) / st - np.round((H - hm) / st)) < 1e-9
    mask = ong & (H >= hm)
    if not mask.any():
        continue
    v, n = run(mask)
    res[name] = v.mean()
    print(f'  {name:16s} {v.mean():.4f} ({100*(v.mean()/base.mean()-1):+.1f}%)  {n} configs')

# ---------- 图 8 ----------
names = list(res.keys())
fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.9))
ax = axes[0]
vals = [res[n] for n in names]
x = np.arange(len(names))
cols = ['#3C5488', '#4DBBD5', '#E18727', '#E64B35', '#7E6148']
ax.bar(x, vals, 0.62, color=cols[:len(names)], edgecolor='white', linewidth=0.5, zorder=3)
for i, v in enumerate(vals):
    ax.text(i, v + 0.004, '%.3f' % v, ha='center', fontsize=6.8)
    if i > 0:
        ax.text(i, vals[0] * 0.5, '%+.1f%%' % (100 * (v / vals[0] - 1)), ha='center',
                fontsize=6.5, color='white', fontweight='bold')
labs = ['continuous\n(0.5 step)', 'step 1.0\n$H\\geq$2', 'step 2.0\n$H\\geq$2',
        'step 0.5\n$H\\geq$4', 'step 0.5\n$H\\geq$6'][:len(names)]
ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=7)
ax.set_ylabel('Goodput (bit/sym)')
ax.set_title('(a) Entropy grid vs continuous')
ax.set_ylim(min(vals) * 0.85, max(vals) * 1.06)
box(ax)

ax = axes[1]
ms = [run((np.abs((H - hm) / 0.5 - np.round((H - hm) / 0.5)) < 1e-9) & (H >= hm))[0].mean()
      for hm in (2, 3, 4, 5, 6, 7, 8)]
ax.plot(range(2, 9), ms, '-o', color='#C0392B', ms=4, lw=1.5)
ax.axhline(base.mean(), ls='--', color='0.4', lw=1.0)
ax.set_xlabel('Minimum entropy $H_{min}$ (bit/sym)')
ax.set_ylabel('Goodput (bit/sym)')
ax.set_title('(b) Cost of raising the entropy floor')
ax.set_xticks(range(2, 9))
box(ax)
fig.tight_layout(w_pad=2.0)
save(fig, 'Fig8_discrete_20dB')

# ---------- 等失败率 ----------
base_net = base
base_fail = 100 * (base_net == 0)
rows = []
for L in range(1, 5):
    s = lid == L
    boF = base_fail[s].mean()
    best = None
    for h in np.arange(-2, 38.01, 0.5):
        j = int(np.clip(round((h + 6) / 0.05), 0, len(GRID) - 1))
        if R.RACH[j] <= 0:
            continue
        Rs = R.RACH[j]; cand = R.IDX[j]
        ok = np.array([1.0 if (x >= HARD and np.interp(x, Sg, MI[cand]) >= Rs) else 0.0 for x in t[s]])
        f = 100 * (1 - ok.mean()); n = ok.mean() * Rs
        if f <= boF + 1e-9 and (best is None or n > best[0]):
            best = (n, f, h)
    rows.append([L, base_net[s].mean(), boF, best[0], best[1]])
dd = pd.DataFrame(rows, columns=['level', 'pcs', 'pcs_fail', 'const', 'const_fail'])
dd.to_csv(os.path.join(OUT, 'table_matched.csv'), index=False, encoding='utf-8-sig')
print('\n等失败率对照:')
print(dd.round(3).to_string(index=False))

# ---------- 偏差敏感性 ----------
deltas = np.arange(-1.5, 1.51, 0.25)
bias = []
for dl in deltas:
    v = np.zeros_like(t)
    g = mu - R.MARGIN - 1.5 * sg
    for i in range(len(t)):
        j = int(np.clip(round((g[i] + 6) / 0.05), 0, len(GRID) - 1))
        if R.RACH[j] <= 0:
            continue
        cand = R.IDX[j]
        if (t[i] - dl) >= HARD and np.interp(t[i] - dl, Sg, MI[cand]) + 1e-9 >= R.RACH[j]:
            v[i] = R.RACH[j]
    p = np.zeros_like(t)
    g2 = mu - R.MARGIN
    for i in range(len(t)):
        j = int(np.clip(round((g2[i] + 6) / 0.05), 0, len(GRID) - 1))
        if R.RACH[j] <= 0:
            continue
        cand = R.IDX[j]
        if (t[i] - dl) >= HARD and np.interp(t[i] - dl, Sg, MI[cand]) + 1e-9 >= R.RACH[j]:
            p[i] = R.RACH[j]
    bias.append([dl, v.mean(), p.mean(), v.mean() - p.mean()])
bb = pd.DataFrame(bias, columns=['delta', 'BO', 'point', 'gap'])
bb.to_csv(os.path.join(OUT, 'table_bias.csv'), index=False, encoding='utf-8-sig')
print('\n偏差敏感性（节选）:')
print(bb.iloc[::4].round(3).to_string(index=False))

fig, axes = plt.subplots(1, 2, figsize=(7.6, 2.9))
ax = axes[0]
x = np.arange(4); w = 0.36
ax.bar(x - w / 2, dd.const, w, color='#A6A6A6', edgecolor='black', linewidth=0.5,
       label='Best per-regime constant rate', zorder=3)
ax.bar(x + w / 2, dd.pcs, w, color='#C0392B', edgecolor='black', linewidth=0.5,
       label='GRU + back-off', zorder=3)
for i in range(4):
    ax.text(x[i], max(dd.const[i], dd.pcs[i]) + 0.04, '%+.1f%%' % (100 * (dd.pcs[i] / dd.const[i] - 1)),
            ha='center', fontsize=6.8, color='#C0392B')
ax.set_xticks(x); ax.set_xticklabels(['weak', 'mod.', 'strong', 'v. strong'], fontsize=7.5)
ax.set_ylabel('Goodput at matched failure rate (bit/sym)')
ax.set_title('(a) Equal-failure-rate comparison')
ax.legend(frameon=False, loc='upper left', fontsize=6.5)
ax.set_ylim(0, max(dd.pcs.max(), dd.const.max()) * 1.3)
box(ax)
ax = axes[1]
ax.plot(bb.delta, bb.BO, '-', color='#C0392B', lw=1.6, label='GRU + back-off')
ax.plot(bb.delta, bb.point, '-', color='#E2A33B', lw=1.6, label='GRU point')
ax.set_xlabel('Criterion bias $\\delta$ (dB)'); ax.set_ylabel('Goodput (bit/sym)')
ax.set_title('(b) Sensitivity to criterion bias')
ax2 = ax.twinx()
ax2.plot(bb.delta, bb.gap, '--', color='0.45', lw=1.3, label='gap')
ax2.set_ylabel('Gap (bit/sym)', color='0.45'); ax2.tick_params(axis='y', colors='0.45')
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, frameon=False, loc='upper left', fontsize=6.5)
box(ax)
fig.tight_layout(w_pad=2.2)
save(fig, 'Fig10_matched_bias_20dB')
print('done')
