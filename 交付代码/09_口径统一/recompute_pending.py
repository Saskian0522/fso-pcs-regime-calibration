# -*- coding: utf-8 -*-
"""V4 口径下重算两处待补对照：香农 0.92 代理表、BMD(GMI) 判据表。"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
V3 = os.path.join(ROOT, '修改V3')
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
S4 = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))

Sg = G['Sg_coarse'].ravel()
Sf = np.arange(-6, 26.0001, 0.05)
MI = G['auditMI']
BMD = G['auditBMD']
M = CFG.M.to_numpy().astype(float)
H = CFG.H_target.to_numpy().astype(float)
RF = 5 / 6
RS = H - (1 - RF) * np.log2(M)

t = S4['trueTe'].ravel() + 15
mu = S4['muTe'].ravel() + 15
sg = S4['sigTe'].ravel()
pe = S4['persTe'].ravel() + 15
lid = S4['lidTe'].ravel().astype(int)
MARGIN, K = R.MARGIN, R.KDEF
HARD = R.HARD


def build(tab):
    """tab: 28×33 一致性表 -> 细网格可达速率与最优配置"""
    if tab.shape == (len(M), len(Sf)):
        fi = tab
    else:
        fi = np.vstack([np.interp(Sf, Sg, tab[i]) for i in range(tab.shape[0])])
    feas = fi >= RS[:, None]
    rach = np.where(feas, RS[:, None], 0.0).max(axis=0)
    best = np.where(feas, RS[:, None], -np.inf).argmax(axis=0)
    return fi, rach, best


def run(tab, label):
    fi, rach, best = build(tab)
    jx = lambda g: int(np.clip(round((g + 6) / 0.05), 0, len(Sf) - 1))
    net = {}
    for name, gam in [('Fixed', np.full_like(t, 23.0)), ('Persistence', pe - MARGIN),
                      ('GRU', mu - MARGIN), ('GRU-BO', mu - MARGIN - K * sg),
                      ('Genie', t.copy())]:
        i = best[jx(0)] if name == 'Fixed' else None
        out = np.zeros_like(t)
        for k in range(len(t)):
            j = jx(gam[k]); c = best[j]
            if rach[j] <= 0:
                continue
            if tab.shape[1] == len(Sg):
                mi = np.interp(t[k], Sg, tab[c])
            else:
                mi = np.interp(t[k], Sf, fi[c])
            if t[k] >= HARD and mi + 1e-9 >= RS[c]:
                out[k] = RS[c]
        net[name] = out
    print(f"\n--- {label} ---")
    res = {k: v.mean() for k, v in net.items()}
    for k in ['Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie']:
        print(f"  {k:12s} {res[k]:.4f}  (帧失败 {100*(net[k]==0).mean():.1f}%)")
    return net


base = run(MI, 'BMC-MI（本文口径，基线）')
sh_tab = np.vstack([np.minimum(np.log2(M)[i], 0.92 * np.log2(1 + 10 ** (Sf / 10)))
                            for i in range(len(M))])
sh = run(sh_tab, '香农 0.92 代理表')
bmd = run(BMD, 'BMD / GMI 判据表')

print("\n--- 相对基线变化 ---")
for k in ['Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie']:
    b = base[k].mean()
    print(f"  {k:12s} 香农 {100*(sh[k].mean()/b-1):+.1f}%   BMD {100*(bmd[k].mean()/b-1):+.1f}%")

rows = []
for k in ['Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie']:
    rows.append([k, base[k].mean(), sh[k].mean(), bmd[k].mean()])
pd.DataFrame(rows, columns=['strategy', 'BMC_MI', 'Shannon092', 'BMD_GMI']).to_csv(
    os.path.join(HERE, '结果_V4_30dB', 'Table_harness_variants_V4.csv'),
    index=False, encoding='utf-8-sig')
print("\nsaved Table_harness_variants_V4.csv")
