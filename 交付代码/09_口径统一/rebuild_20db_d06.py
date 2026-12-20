# -*- coding: utf-8 -*-
"""20 dB + 判据校准 δ=0.6 dB：重算全部结果并出图（图 5/6/7/8）。"""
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
os.makedirs(FIG, exist_ok=True)

G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
S4 = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']
Hh = CFG.H_target.values; Mv = CFG.M.values
RS = Hh - (1 - 5 / 6) * np.log2(Mv)
SH, DELTA = 5.0, 0.6
t = S4['trueTe'].ravel() + SH; mu = S4['muTe'].ravel() + SH
sg = S4['sigTe'].ravel(); pe = S4['persTe'].ravel() + SH
lid = S4['lidTe'].ravel().astype(int); imp = S4['impTe'].ravel().astype(int)
GRID = np.arange(-6, 26.0001, 0.05)
FINE = np.vstack([np.interp(GRID, Sg, MI[i]) for i in range(len(Hh))])
feas = FINE >= RS[:, None]
RACH = np.where(feas, RS[:, None], 0.0).max(axis=0)
BEST = np.where(feas, RS[:, None], -np.inf).argmax(axis=0)
HARD = R.HARD


def jx(g):
    return int(np.clip(round((g + 6) / 0.05), 0, len(GRID) - 1))


def run(gam):
    out = np.zeros_like(t)
    for i in range(len(t)):
        j = jx(gam[i])
        if RACH[j] <= 0:
            continue
        c = BEST[j]
        if t[i] >= HARD and np.interp(t[i] - DELTA, Sg, MI[c]) + 1e-9 >= RS[c]:
            out[i] = RS[c]
    return out


M = {'Fixed': run(np.full_like(t, 8.0 + SH)),
     'Persistence': run(pe - R.MARGIN),
     'GRU': run(mu - R.MARGIN),
     'GRU-BO': run(mu - R.MARGIN - R.KDEF * sg),
     'Genie': run(t)}
# 离散 MCS 基线
rows_u = {Mx: np.where((Mv == Mx) & (np.isclose(Hh, np.log2(Mx))))[0][0] for Mx in (4, 16, 64, 256)}
CAND = [(Mx, r, r * np.log2(Mx), rows_u[Mx]) for Mx in (4, 16, 64, 256) for r in (1/2, 2/3, 3/4, 5/6)]


def runMCS(gam):
    out = np.zeros_like(t)
    for i in range(len(t)):
        best = None
        for Mx, r, Rm, row in CAND:
            if np.interp(gam[i], Sg, MI[row]) + 1e-9 >= Rm and (best is None or Rm > best[0]):
                best = (Rm, row)
        if best is None:
            continue
        Rm, row = best
        if t[i] >= HARD and np.interp(t[i] - DELTA, Sg, MI[row]) + 1e-9 >= Rm:
            out[i] = Rm
    return out


M['MCS-BO'] = runMCS(mu - R.MARGIN - R.KDEF * sg)
print('20 dB + delta=0.6:')
for k, v in M.items():
    print(f'  {k:12s} {v.mean():.4f}  失败 {100*(v==0).mean():.1f}%')
L = ['weak', 'moderate', 'strong', 'very_strong']
rows = []
for k, v in M.items():
    for i in range(1, 5):
        rows.append([k, L[i-1], v[lid == i].mean(), 100*(v[lid == i] == 0).mean()])
    rows.append([k, 'overall', v.mean(), 100*(v == 0).mean()])
pd.DataFrame(rows, columns=['method', 'level', 'goodput', 'failPct']).to_csv(
    os.path.join(OUT, 'table_by_regime_d06.csv'), index=False, encoding='utf-8-sig')
rng = np.random.default_rng(7); impl = np.unique(imp); ci = []
for k, v in M.items():
    ms = [np.mean([v[imp == p].mean() for p in rng.choice(impl, len(impl))]) for _ in range(4000)]
    ci.append([k, v.mean(), np.percentile(ms, 2.5), np.percentile(ms, 97.5)])
pd.DataFrame(ci, columns=['method', 'mean', 'lo', 'hi']).to_csv(
    os.path.join(OUT, 'table_ci_d06.csv'), index=False, encoding='utf-8-sig')
from math import comb
def paired(a, b):
    dif = np.array([a[imp == p].mean() - b[imp == p].mean() for p in impl])
    n = len(dif); k = min(int((dif > 0).sum()), n - int((dif > 0).sum()))
    return dif.mean(), int((dif > 0).sum()), n, min(1.0, 2*sum(comb(n, i) for i in range(k, n+1))/2**n)
for a, b in [('GRU-BO', 'GRU'), ('GRU-BO', 'Fixed'), ('GRU-BO', 'MCS-BO')]:
    m, npos, n, p = paired(M[a], M[b])
    print(f'  {a} vs {b}: {m:+.4f} ({npos}/{n}, p={p:.3f})')

dd = pd.DataFrame({'t': t, 'mu': mu, 'sg': sg, 'pe': pe, 'lid': lid, 'imp': imp, **M})
dd.to_csv(os.path.join(OUT, 'frames_20dB_d06.csv'), index=False, encoding='utf-8-sig')
print('saved')
