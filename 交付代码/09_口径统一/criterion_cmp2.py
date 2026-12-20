# -*- coding: utf-8 -*-
"""三判据闭环对比（严格复现 closure_v4 的双门逻辑）。"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R

V3 = os.path.join(os.path.abspath(os.path.join(HERE, '..', '..')), '修改V3')
OUT = os.path.join(HERE, '结果_20dB')
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
S4 = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
Sg = G['Sg_coarse'].ravel()
MI = G['auditMI']; BMD = G['auditBMD']
MS = CFG['M'].to_numpy(float); HS = CFG['H_target'].to_numpy(float)
RS = HS - (1 - 5/6) * np.log2(MS)
t = S4['trueTe'].ravel() + 5; mu = S4['muTe'].ravel() + 5
sg = S4['sigTe'].ravel(); pe = S4['persTe'].ravel() + 5
lid = S4['lidTe'].ravel().astype(int)
SHIFT = 5.0
GRID = np.arange(-6, 40.001, 0.05)
MARGIN = 0.5; K = 1.5; HARD = -10.0


def curves(name):
    if name == 'MI':
        return np.vstack([np.interp(GRID, Sg, MI[i], left=0.0, right=MI[i, -1]) for i in range(len(MS))])
    if name == 'BMD':
        return np.vstack([np.interp(GRID, Sg, BMD[i], left=0.0, right=BMD[i, -1]) for i in range(len(MS))])
    v = 0.92*np.log2(1 + 10**(GRID/10))
    return np.vstack([v for _ in range(len(MS))])


def prep(name):
    C = curves(name)
    RM = np.where(C >= RS[:, None], RS[:, None], -np.inf)
    IDX = np.argmax(RM, axis=0)
    RACH = RM[IDX, np.arange(len(GRID))]
    ok = np.isfinite(RACH) & (RACH > 0)
    IDX = np.where(ok, IDX, -1); RACH = np.where(ok, RACH, 0.0)
    return C, IDX, RACH


def close(C, IDX, RACH, gam, tt):
    n = len(tt); net = np.zeros(n); nf = 0
    for i in range(n):
        if tt[i] < HARD:
            nf += 1; continue
        jt = int(np.clip(round((tt[i]+6)/0.05), 0, len(GRID)-1))
        if IDX[jt] < 0:
            nf += 1; continue
        jg = int(np.clip(round((gam[i]+6)/0.05), 0, len(GRID)-1))
        i2 = IDX[jg]
        if i2 < 0:
            nf += 1; continue
        Rr = RS[i2]
        if C[i2, int(np.clip(round((tt[i]+6)/0.05), 0, len(GRID)-1))] + 1e-9 >= Rr:
            net[i] = Rr
        else:
            nf += 1
    return net, 100*nf/n


rows = []
for name in ('Shannon', 'MI', 'BMD'):
    C, IDX, RACH = prep(name)
    # 固定速率臂：与正文一致，γ 设为 8+shift
    fixed = (np.abs(gam_f := np.full(len(t), 8.0+SHIFT)) > -1)
    f_net, f_fail = close(C, IDX, RACH, np.full(len(t), 8.0+SHIFT), t)
    pt_net, _ = close(C, IDX, RACH, mu - MARGIN, t)
    bo_net, bo_fail = close(C, IDX, RACH, mu - MARGIN - K*sg, t)
    gen = np.interp(t, GRID, RACH).mean()
    lv = []
    for L in range(1, 5):
        m = lid == L
        g = np.interp(t[m], GRID, RACH).mean()
        lv.append(100*bo_net[m].mean()/g if g > 0 else np.nan)
    rows.append([name, f_net.mean(), pt_net.mean(), bo_net.mean(),
                 100*(bo_net.mean()/f_net.mean()-1), 100*bo_net.mean()/gen,
                 bo_fail, int(np.nanargmin(lv))+1, np.round(lv, 1).tolist()])
df = pd.DataFrame(rows, columns=['criterion', 'fixed', 'point', 'backoff', 'gainPct', 'effPct',
                                 'failPct', 'bottleneck', 'levelEff'])
print(df.round(2).to_string(index=False))
df.to_csv(os.path.join(OUT, 'Table_criterion_cmp.csv'), index=False, encoding='utf-8-sig')
print('\n参考（正文 MI 口径）: fixed 2.053, point 3.006, backoff 3.049, +48.6%, eff 83.7%')
