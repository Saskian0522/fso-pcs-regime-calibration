# -*- coding: utf-8 -*-
"""约束口径下的三方案裕量扫描：全局 / σ 归一化 / 分档分位数。"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R

V3 = R.V3
OUT = os.path.join(HERE, '结果_20dB')

# ---- 施加 PAS 可实现约束 ----
feas = R.HS <= R.R_FEC * np.log2(R.MS) + 1e-9
print('候选配置 %d 个，可行 %d 个' % (len(R.MS), feas.sum()))
print('剔除:', [(int(m), float(h)) for m, h in zip(R.MS[~feas], R.HS[~feas])])

MS, HS, RS = R.MS[feas], R.HS[feas], R.RS[feas]
CURVES = R.CURVES[feas]
RM = np.where(CURVES >= RS[:, None], RS[:, None], -np.inf)
IDX = np.argmax(RM, axis=0)
RACH = RM[IDX, np.arange(len(R.GRID))]
OK = np.isfinite(RACH) & (RACH > 0)
IDX = np.where(OK, IDX, -1)
RACH = np.where(OK, RACH, 0.0)


def closure_c(gamma, t):
    n = len(t)
    net = np.zeros(n); hard = np.zeros(n); flo = np.zeros(n); un = np.zeros(n); vio = np.zeros(n)
    for i in range(n):
        if t[i] < R.HARD:
            hard[i] = 1; continue
        jt = R.jgrid(t[i])
        if IDX[jt] < 0:
            flo[i] = 1; continue
        jg = R.jgrid(gamma[i])
        i2 = IDX[jg]
        if i2 < 0:
            un[i] = 1; continue
        Rr = RS[i2]
        if float(np.interp(t[i], R.Sg, R.MI[feas][i2], left=0, right=R.MI[feas][i2, -1])) + 1e-9 >= Rr:
            net[i] = Rr
        else:
            vio[i] = 1
    return net, hard, flo, un, vio


S = R.S
muV, ttV = S['muVa'].ravel() + 5, S['trueVa'].ravel() + 5
lidV = S['lidVa'].ravel().astype(int)
muT, ttT = S['muTe'].ravel() + 5, S['trueTe'].ravel() + 5
lidT = S['lidTe'].ravel().astype(int)
sgV, sgT = S['sigVa'].ravel(), S['sigTe'].ravel()
sV = muV - ttV
ratioV = sV / np.maximum(sgV, 1e-6)

NAMES = {1: 'weak', 2: 'moderate', 3: 'strong', 4: 'v.strong'}
alphas = [0.70, 0.80, 0.85, 0.90, 0.95, 0.98]
rows = []
for a in alphas:
    m_glob = float(np.quantile(sV, a))
    k_sig = float(np.quantile(ratioV, a))
    m_lv = {k: float(np.quantile(sV[lidV == k], a)) for k in range(1, 5)}
    schemes = {
        'global': np.full(len(muT), m_glob),
        'sigma': k_sig * sgT,
        'per-regime': np.array([m_lv[lidT[i]] for i in range(len(muT))]),
    }
    for mode, marg in schemes.items():
        gam = muT - marg
        cov = 100 * np.mean(ttT >= gam)
        net, hard, flo, un, vio = closure_c(gam, ttT)
        fail = 100 * ((hard + flo + un + vio) > 0).mean()
        rows.append([a, mode, float(np.mean(marg)), cov, fail, float(net.mean())])
        print('  a=%.2f %-11s m=%.3f cov=%.1f%% fail=%.2f%% gp=%.4f'
              % (a, mode, float(np.mean(marg)), cov, fail, float(net.mean())))

df = pd.DataFrame(rows, columns=['alpha', 'mode', 'margin', 'coverPct', 'failPct', 'goodput'])
df.to_csv(os.path.join(OUT, 'Table_conformal_constrained.csv'), index=False, encoding='utf-8-sig')
print('\n已保存 Table_conformal_constrained.csv')
