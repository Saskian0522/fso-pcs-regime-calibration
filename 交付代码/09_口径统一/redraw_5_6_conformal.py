# -*- coding: utf-8 -*-
"""按共形工作点重画图5（分档吞吐）与图6（决策图）。"""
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

V3 = os.path.join(os.path.abspath(os.path.join(HERE, '..', '..')), '修改V3')
OUT = os.path.join(HERE, '结果_20dB'); FIG = os.path.join(OUT, 'figs')
S = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']
HS = CFG.H_target.values; MS = CFG.M.values; RS = HS - (1 - 5/6)*np.log2(MS)
GRID = np.arange(-6, 40.001, 0.05)
C = np.vstack([np.interp(GRID, Sg, MI[i], left=0.0, right=MI[i, -1]) for i in range(len(MS))])
RM = np.where(C >= RS[:, None], RS[:, None], -np.inf)
IDX = np.argmax(RM, axis=0); RACH = RM[IDX, np.arange(len(GRID))]
okm = np.isfinite(RACH) & (RACH > 0)
IDX = np.where(okm, IDX, -1); RACH = np.where(okm, RACH, 0.0)

muV = S['muVa'].ravel()+5; ttV = S['trueVa'].ravel()+5; lidV = S['lidVa'].ravel().astype(int)
muT = S['muTe'].ravel()+5; ttT = S['trueTe'].ravel()+5; lidT = S['lidTe'].ravel().astype(int)
peT = S['persTe'].ravel()+5; impT = S['impTe'].ravel().astype(int)
sV = muV - ttV
mL = {k: float(np.quantile(sV[lidV == k], 0.90)) for k in range(1, 5)}
gam_bo = np.array([muT[i] - mL[lidT[i]] for i in range(len(muT))])

ARMS = [('Fixed', np.full(len(ttT), 13.0), '#5D9C62', 'Fixed'),
        ('Pers', peT - R.MARGIN, '#7FB3D5', 'Persistence'),
        ('Point', muT - R.MARGIN, '#E07B6A', 'GRU point'),
        ('Conf', gam_bo, '#F0A868', 'Conformal back-off'),
        ('Genie', ttT, '#333333', 'Genie')]
res = {}
for tag, gam, _, _ in ARMS:
    res[tag] = R.closure_v4(gam, ttT)[0]

plt.rcParams.update({'font.family': 'Arial', 'font.size': 9, 'axes.labelsize': 10,
                     'axes.titlesize': 10, 'xtick.labelsize': 8.5, 'ytick.labelsize': 9,
                     'legend.fontsize': 8, 'axes.linewidth': 0.9, 'xtick.direction': 'in',
                     'ytick.direction': 'in', 'savefig.dpi': 400, 'pdf.fonttype': 42})
# ===== 图5 =====
NAMES = {1: '(a) weak ($r_0$ = 20 mm)', 2: '(b) moderate ($r_0$ = 5 mm)',
         3: '(c) strong ($r_0$ = 2 mm)', 4: '(d) very strong ($r_0$ = 1 mm)'}
imps = np.unique(impT); rng = np.random.default_rng(7); B = 4000
fig, axes = plt.subplots(2, 2, figsize=(7.4, 4.6))
for k, ax in enumerate(axes.ravel()):
    L = k+1; m = lidT == L
    vals = []; err = []
    for tag, _, _, _ in ARMS:
        v = res[tag]
        per = np.array([v[m & (impT == i)].mean() for i in imps if (m & (impT == i)).sum() > 0])
        bs = [rng.choice(per, len(per), True).mean() for _ in range(B)]
        vals.append(per.mean()); err.append([per.mean()-np.percentile(bs, 2.5), np.percentile(bs, 97.5)-per.mean()])
    vals = np.array(vals); err = np.array(err).T
    x = np.arange(5)
    ax.bar(x, vals, 0.66, color=[a[2] for a in ARMS], edgecolor='black', lw=0.5, zorder=3)
    ax.errorbar(x, vals, yerr=err, fmt='none', ecolor='black', elinewidth=0.8, capsize=2.5, zorder=4)
    for i, v in enumerate(vals):
        ax.text(i, v+0.06*max(vals.max(), 1), '%.2f' % v, ha='center', fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels([a[3] for a in ARMS], fontsize=7.6, rotation=12)
    ax.set_title(NAMES[L], pad=3)
    ax.set_ylim(0, vals.max()*1.28+0.2)
    ax.yaxis.grid(True, color='0.9', lw=0.5); ax.set_axisbelow(True)
    for sp in ax.spines.values():
        sp.set_visible(True); sp.set_linewidth(0.9)
for ax in axes[1]:
    ax.set_xlabel('Strategy')
for ax in axes[:, 0]:
    ax.set_ylabel('Goodput (bit/sym)')
fig.tight_layout(pad=0.5, w_pad=1.0, h_pad=0.8)
F5 = os.path.join(FIG, 'Fig5_conformal.png')
fig.savefig(F5, bbox_inches='tight', facecolor='white')
fig.savefig(F5.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved fig5')

# ===== 图6 =====
Rstar = np.zeros(len(ttT)); okv = np.zeros(len(ttT), bool)
for i in range(len(ttT)):
    jg = int(np.clip(round((gam_bo[i]+6)/0.05), 0, len(GRID)-1))
    if IDX[jg] < 0:
        continue
    c = IDX[jg]; Rstar[i] = RS[c]
    okv[i] = ttT[i] >= R.HARD and C[c, int(np.clip(round((ttT[i]+6)/0.05), 0, len(GRID)-1))] + 1e-9 >= RS[c]
fig, axes = plt.subplots(2, 2, figsize=(6.6, 4.5))
for k, ax in enumerate(axes.ravel()):
    L = k+1; m = lidT == L
    ax.fill_between(GRID, RACH, 7.0, color='#FBE9E7', zorder=0, linewidth=0)
    ax.plot(GRID, RACH, 'k-', lw=1.25, zorder=3, label=r'$R_{ach}(t)$' if k == 0 else None)
    ax.scatter(ttT[m & okv], Rstar[m & okv], s=7, c='#3C8F4E', marker='o', edgecolors='none',
               alpha=0.8, zorder=4, label='delivered' if k == 0 else None)
    ax.scatter(ttT[m & ~okv], Rstar[m & ~okv], s=10, c='#C0392B', marker='x', lw=0.9,
               alpha=0.9, zorder=5, label='wasted' if k == 0 else None)
    wr = 100*(1-okv[m].mean())
    ax.text(0.035, 0.88, 'waste %.1f%%' % wr, transform=ax.transAxes, fontsize=6.8, color='#C0392B',
            bbox=dict(boxstyle='round,pad=0.22', fc='white', ec='none', alpha=0.85))
    ax.set_title(NAMES[L].replace('(a) ', 'a) ').replace('(b) ', 'b) ').replace('(c) ', 'c) ').replace('(d) ', 'd) ')
                 if False else NAMES[L], pad=2.5, fontsize=8.2)
    ax.set_xlim(-6, 22); ax.set_ylim(0, 7.0); ax.set_yticks(np.arange(0, 7.1, 1))
    ax.set_xticks(np.arange(-5, 21, 5))
    ax.grid(True, color='0.93', lw=0.4); ax.set_axisbelow(True)
    for sp in ax.spines.values():
        sp.set_visible(True); sp.set_linewidth(0.7)
for ax in axes[1]:
    ax.set_xlabel('True SNR $t$ (dB)', fontsize=8)
for ax in axes[:, 0]:
    ax.set_ylabel('Selected rate $R^*$ (bit/sym)', fontsize=8)
axes[0, 0].legend(frameon=False, loc='lower right', fontsize=5.8, handletextpad=0.3,
                  borderpad=0.1, labelspacing=0.2)
fig.tight_layout(pad=0.4, w_pad=0.7, h_pad=0.6)
F6 = os.path.join(FIG, 'Fig6_conformal.png')
fig.savefig(F6, bbox_inches='tight', facecolor='white')
fig.savefig(F6.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved fig6')
for L in range(1, 5):
    m = lidT == L
    print(f'  档{L}: 吞吐 {res["Conf"][m].mean():.3f} 报废 {100*(1-okv[m].mean()):.1f}%')
