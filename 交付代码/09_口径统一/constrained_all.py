# -*- coding: utf-8 -*-
"""受 PAS 约束后的全部代理口径数字。"""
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
S = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']; BMD = G['auditBMD']
HS = CFG.H_target.values; MS = CFG.M.values; m = np.log2(MS)
RS = HS - (1 - 5/6)*m
PAS = HS <= (5/6)*m + 1e-9
GRID = np.arange(-6, 40.001, 0.05)

t = S['trueTe'].ravel()+5; mu = S['muTe'].ravel()+5; sg = S['sigTe'].ravel()
pe = S['persTe'].ravel()+5; lid = S['lidTe'].ravel().astype(int)
muV = S['muVa'].ravel()+5; ttV = S['trueVa'].ravel()+5; lidV = S['lidVa'].ravel().astype(int)


def build(mask, tab=None):
    tab = MI if tab is None else tab
    C = np.vstack([np.interp(GRID, Sg, tab[i], left=0.0, right=tab[i, -1]) if mask[i]
                   else np.full(len(GRID), -1.0) for i in range(len(HS))])
    R.CURVES = C
    RM = np.where(C >= RS[:, None], RS[:, None], -np.inf)
    IDX = np.argmax(RM, axis=0); RACH = RM[IDX, np.arange(len(GRID))]
    ok = np.isfinite(RACH) & (RACH > 0)
    R.MI = tab
    R.IDX = np.where(ok, IDX, -1); R.RACH = np.where(ok, RACH, 0.0)
    return R.RACH


def summ(gam):
    v = R.closure_v4(gam, t)[0]
    return v.mean(), 100*(v == 0).mean(), v

# ===== 约束构型 =====
RACH = build(PAS)
print('=== 受 PAS 约束的代理闭环（1080 帧）===')
rows = []
for name, gam in [('fixed', np.full(len(t), 13.0)), ('pers', pe - R.MARGIN),
                  ('point', mu - R.MARGIN), ('bo', mu - R.MARGIN - 1.5*sg),
                  ('genie', t)]:
    g, f, v = summ(gam)
    rows.append([name, g, f])
    print(f'  {name:6s} 吞吐 {g:.4f}  失败 {f:.2f}%')
GEN = np.interp(t, GRID, RACH).mean()
print(f'  Genie(RACH) {GEN:.4f}')
base = rows[0][1]; bo = rows[3][1]
print(f'  退避/固定 {100*(bo/base-1):+.2f}%   效率 {100*bo/GEN:.2f}%   点预测→退避 {100*(bo/rows[2][1]-1):+.2f}%')

# 分档
print('\n=== 分档 ===')
for L in range(1, 5):
    mk = lid == L
    v = R.closure_v4(mu - R.MARGIN - 1.5*sg, t)[0]
    e = np.interp(t[mk], GRID, RACH).mean()
    print(f'  档{L}: 吞吐 {v[mk].mean():.3f}  失败 {100*(v[mk]==0).mean():.1f}%  效率 {100*v[mk].mean()/e:.1f}%')

# 失败分解
fl = un = vio = 0
gam = mu - R.MARGIN - 1.5*sg
for i in range(len(t)):
    jt = int(np.clip(round((t[i]+6)/0.05), 0, len(GRID)-1))
    jg = int(np.clip(round((gam[i]+6)/0.05), 0, len(GRID)-1))
    if R.IDX[jt] < 0: fl += 1; continue
    if R.IDX[jg] < 0: un += 1; continue
    if R.CURVES[R.IDX[jg], jt] + 1e-9 < RS[R.IDX[jg]]: vio += 1
n = len(t)
print(f'\n=== 失败分解 === 熵地板 {100*fl/n:.1f}%  无速率 {100*un/n:.1f}%  选高 {100*vio/n:.1f}%  合计 {100*(fl+un+vio)/n:.1f}%')

# 表4 三判据
print('\n=== 表4：三判据（受约束）===')
SH = np.vstack([0.92*np.log2(1+10**(Sg/10)) for _ in range(len(MS))])
for nm, tab in [('Shannon', SH), ('MI', MI), ('BMD', BMD)]:
    RR = build(PAS, tab)
    f = summ(np.full(len(t), 13.0))[0]
    p = summ(mu - R.MARGIN)[0]
    b = summ(mu - R.MARGIN - 1.5*sg)[0]
    print(f'  {nm:8s} 固定 {f:.3f} 点预测 {p:.3f} 退避 {b:.3f} 增益 {100*(b/f-1):+.1f}%')

# 表7 分档校准
print('\n=== 表7：分档残差校准 q=0.90（受约束）===')
sV = muV - ttV
mL = {k: float(np.quantile(sV[lidV == k], 0.90)) for k in range(1, 5)}
gcal = np.array([mu[i] - mL[lid[i]] for i in range(len(t))])
v = R.closure_v4(gcal, t)[0]
print('  裕量', {k: round(x, 2) for k, x in mL.items()})
print(f'  总体: 吞吐 {v.mean():.4f}  失败 {100*(v==0).mean():.1f}%')
for L in range(1, 5):
    mk = lid == L
    print(f'  档{L}: 覆盖率 {100*np.mean(t[mk] >= gcal[mk]):.1f}%  吞吐 {v[mk].mean():.3f}  失败 {100*(v[mk]==0).mean():.1f}%')
