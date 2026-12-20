# -*- coding: utf-8 -*-
"""三判据（香农 0.92 / MI / BMD-GMI）闭环对比。"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R
R.KDEF = 1.5

V3 = os.path.join(os.path.abspath(os.path.join(HERE, '..', '..')), '修改V3')
OUT = os.path.join(HERE, '结果_20dB')
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
S4 = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
Sg = G['Sg_coarse'].ravel()
MI = G['auditMI']; BMD = G['auditBMD']
Hh = CFG.H_target.values; Mv = CFG.M.values
m = np.log2(Mv); RS = Hh - (1 - 5/6) * m
t = S4['trueTe'].ravel() + 5; mu = S4['muTe'].ravel() + 5
sg = S4['sigTe'].ravel(); pe = S4['persTe'].ravel() + 5
lid = S4['lidTe'].ravel().astype(int)
GRID = np.arange(-6, 26.0001, 0.05)


def table_for(name):
    if name == 'MI':
        F = np.vstack([np.interp(GRID, Sg, MI[i]) for i in range(len(Hh))])
    elif name == 'BMD':
        F = np.vstack([np.interp(GRID, Sg, BMD[i]) for i in range(len(Hh))])
    else:  # Shannon
        F = np.vstack([0.92*np.log2(1 + 10**(GRID/10)) for _ in range(len(Hh))])
    return F


def build(F, margin_at, k):
    feas = F >= RS[:, None]
    RACH = np.where(feas, RS[:, None], 0.0).max(axis=0)
    BEST = np.where(feas, RS[:, None], -np.inf).argmax(axis=0)
    return F, feas, RACH, BEST


def run(F, RACH, BEST, gam):
    n = len(t); ok = np.zeros(n, bool); Rsel = np.zeros(n)
    for i in range(n):
        j = int(np.clip(round((gam[i] + 6)/0.05), 0, len(GRID)-1))
        if RACH[j] <= 0:
            continue
        c = BEST[j]; Rsel[i] = RS[c]
        ok[i] = t[i] >= R.HARD and np.interp(t[i], GRID, F[c]) + 1e-9 >= RS[c]
    return Rsel, ok


rows = []
for name in ('Shannon', 'MI', 'BMD'):
    F = table_for(name)
    _, _, RACH, BEST = build(F, None, None)
    GACH = np.interp(t, GRID, RACH)
    # 固定速率：逐档最优常数速率
    fixed = 0.0
    for c in range(len(RS)):
        v = np.zeros(len(t)); okv = np.zeros(len(t), bool)
        okv = (t >= R.HARD) & (np.interp(t, GRID, F[c]) + 1e-9 >= RS[c])
        v = np.where(okv, RS[c], 0.0)
        fixed = max(fixed, v.mean())
    pt_R, pt_ok = run(F, RACH, BEST, mu - R.MARGIN)
    bo_R, bo_ok = run(F, RACH, BEST, mu - R.MARGIN - R.KDEF*sg)
    gen = GACH.mean()
    eff = 100*bo_R.mean()/gen if gen > 0 else np.nan
    lv_eff = []
    for L in range(1, 5):
        mm = lid == L
        g = GACH[mm].mean()
        lv_eff.append(100*(bo_R[mm]*bo_ok[mm]).sum()/len(bo_R[mm])/g if g > 0 else np.nan)
    rows.append([name, fixed, pt_R.mean(), bo_R.mean(), 100*(bo_R.mean()/fixed-1), eff,
                 int(np.nanargmin(lv_eff))+1])
df = pd.DataFrame(rows, columns=['criterion', 'fixed', 'point', 'backoff', 'gainPct', 'effPct', 'bottleneck'])
print(df.round(3).to_string(index=False))
df.to_csv(os.path.join(OUT, 'Table_criterion_cmp.csv'), index=False, encoding='utf-8-sig')
