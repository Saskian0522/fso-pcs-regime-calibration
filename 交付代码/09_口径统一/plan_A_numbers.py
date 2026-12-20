# -*- coding: utf-8 -*-
"""方案A所需的全部数字：分档共形 α=90% 作为工作点。"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R

V3 = os.path.join(os.path.abspath(os.path.join(HERE, '..', '..')), '修改V3')
OUT = os.path.join(HERE, '结果_20dB')
S = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']
HS = CFG.H_target.values; MS = CFG.M.values; RS = HS - (1 - 5/6)*np.log2(MS)
GRID = np.arange(-6, 40.001, 0.05)
C = np.vstack([np.interp(GRID, Sg, MI[i], left=0.0, right=MI[i, -1]) for i in range(len(MS))])
RM = np.where(C >= RS[:, None], RS[:, None], -np.inf)
IDX = np.argmax(RM, axis=0); RACH = RM[IDX, np.arange(len(GRID))]
ok = np.isfinite(RACH) & (RACH > 0)
IDX = np.where(ok, IDX, -1); RACH = np.where(ok, RACH, 0.0)

muV = S['muVa'].ravel()+5; ttV = S['trueVa'].ravel()+5; lidV = S['lidVa'].ravel().astype(int)
muT = S['muTe'].ravel()+5; ttT = S['trueTe'].ravel()+5; lidT = S['lidTe'].ravel().astype(int)
peT = S['persTe'].ravel()+5
sV = muV - ttV
ALPHA = 0.90
mL = {k: float(np.quantile(sV[lidV == k], ALPHA)) for k in range(1, 5)}
print('分档共形裕量 α=0.90:', {k: round(v, 3) for k, v in mL.items()})
gam_bo = np.array([muT[i] - mL[lidT[i]] for i in range(len(muT))])


def eval_gam(gam, tt=ttT):
    v = R.closure_v4(gam, tt)[0]
    return v.mean(), 100*(v == 0).mean(), v


# 全体
g_bo, f_bo, v_bo = eval_gam(gam_bo)
g_pt, f_pt, _ = eval_gam(muT - R.MARGIN)
g_pe, f_pe, _ = eval_gam(peT - R.MARGIN)
GEN = np.interp(ttT, GRID, RACH)
print(f'\n=== 总体（分档共形 α=0.90）===')
print(f'  Genie            {GEN.mean():.4f}')
print(f'  GRU 点预测        {g_pt:.4f}   失败 {f_pt:.1f}%')
print(f'  Persistence      {g_pe:.4f}   失败 {f_pe:.1f}%')
print(f'  分档共形退避       {g_bo:.4f}   失败 {f_bo:.1f}%')
print(f'  相对点预测 {100*(g_bo/g_pt-1):+.2f}%   相对 Genie 效率 {100*g_bo/GEN.mean():.1f}%')
print(f'  相对旧工作点 k=1.5 (3.0492 / 22.1%): 吞吐 {100*(g_bo/3.0492-1):+.2f}%, 失败率 {f_bo-22.13:+.1f} pp')

print(f'\n=== 分档 ===')
rows = []
for k in range(1, 5):
    m = lidT == k
    gk = v_bo[m].mean(); fk = 100*(v_bo[m] == 0).mean(); eg = GEN[m].mean()
    rows.append([k, gk, fk, 100*gk/eg])
    print(f'  档{k}: 吞吐 {gk:.3f}  失败 {fk:5.1f}%  效率 {100*gk/eg:5.1f}%')
pd.DataFrame(rows, columns=['level', 'goodput', 'failPct', 'effPct']).to_csv(
    os.path.join(OUT, 'Table_A_conformal_bylevel.csv'), index=False, encoding='utf-8-sig')

# 失败分解
hard = 100*np.mean(ttT < R.HARD)
fl = 0; un = 0; vio = 0
for i in range(len(ttT)):
    jt = int(np.clip(round((ttT[i]+6)/0.05), 0, len(GRID)-1))
    if IDX[jt] < 0: fl += 1; continue
    jg = int(np.clip(round((gam_bo[i]+6)/0.05), 0, len(GRID)-1))
    if IDX[jg] < 0: un += 1; continue
    if C[IDX[jg], jt] + 1e-9 < RS[IDX[jg]]: vio += 1
n = len(ttT)
print(f'\n=== 失败分解 ===')
print(f'  硬中断 {hard:.1f}%  熵地板 {100*fl/n:.1f}%  无可行速率 {100*un/n:.1f}%  选高报废 {100*vio/n:.1f}%  合计 {100*(fl+un+vio)/n:.1f}%')

# 含重传
arq = v_bo.sum()/(n*(1+f_bo/100))
print(f'\n含重传吞吐 {arq:.4f}')
