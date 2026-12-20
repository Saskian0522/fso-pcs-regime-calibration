# -*- coding: utf-8 -*-
"""修正 PAS 约束后重算：表3（五策略）与表5（四档校准）。"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R

S = R.S
mu = S['muTe'].ravel()+5; tt = S['trueTe'].ravel()+5
pe = S['persTe'].ravel()+5; lid = S['lidTe'].ravel().astype(int)
muV = S['muVa'].ravel()+5; ttV = S['trueVa'].ravel()+5
lidV = S['lidVa'].ravel().astype(int)

# ---------- 正确的 PAS 可行性：m - 2 <= r_FEC * m ----------
m_all = np.log2(R.MS)
feas_correct = (m_all - 2) <= R.R_FEC * m_all + 1e-9
feas_wrong = R.HS <= R.R_FEC * m_all + 1e-9
print('配置总数 %d' % len(m_all))
print('论文错误约束保留 %d 个' % feas_wrong.sum())
print('代码真实约束保留 %d 个' % feas_correct.sum())
print('  按 (1-r)*log2M<=2 复核:', (1 - R.R_FEC) * m_all <= 2 + 1e-9)

# 用全部配置（代码约束下全部可行）
RS, CURVES = R.RS, R.CURVES
RM = np.where(CURVES >= RS[:, None], RS[:, None], -np.inf)
IDX = np.argmax(RM, axis=0)
RACH = RM[IDX, np.arange(len(R.GRID))]
OK = np.isfinite(RACH) & (RACH > 0)
IDX = np.where(OK, IDX, -1)
RACH = np.where(OK, RACH, 0.0)


def closure(gamma, t):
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
        if float(np.interp(t[i], R.Sg, R.MI[i2], left=0, right=R.MI[i2, -1])) + 1e-9 >= Rr:
            net[i] = Rr
        else:
            vio[i] = 1
    return net, hard, flo, un, vio


def stat(gam, name):
    net, hard, flo, un, vio = closure(gam, tt)
    fail = ((hard + flo + un + vio) > 0)
    print('%-12s 吞吐 %.4f  报废 %.2f%%  未发 %.2f%%  失败 %.2f%%'
          % (name, net.mean(), 100*vio.mean(), 100*un.mean(), 100*fail.mean()))
    return net.mean(), 100*vio.mean(), 100*un.mean(), 100*fail.mean()


rows = []
# 固定速率：256-QAM H=5.5（全部帧同一配置）
i55 = int(np.argmin(np.abs(RS - (5.5 - (1-R.R_FEC)*8))))
gamF = np.full(len(tt), R.GRID[0])   # 极低门限 → 总是按固定配置
# 直接用固定配置速率
netF = np.zeros(len(tt)); hardF = np.zeros(len(tt)); unF = np.zeros(len(tt)); vioF = np.zeros(len(tt))
tgt = RS[i55]
for i in range(len(tt)):
    if tt[i] < R.HARD:
        hardF[i] = 1; continue
    if float(np.interp(tt[i], R.Sg, R.MI[i55], left=0, right=R.MI[i55, -1])) + 1e-9 >= tgt:
        netF[i] = tgt
    else:
        vioF[i] = 1
print('%-12s 吞吐 %.4f  报废 %.2f%%  未发 %.2f%%  失败 %.2f%%'
      % ('Fixed H=5.5', netF.mean(), 100*vioF.mean(), 0.0, 100*((hardF+vioF) > 0).mean()))
rows.append(['固定速率', netF.mean(), 100*vioF.mean(), 0.0, 100*((hardF+vioF) > 0).mean()])

# 退避裕量（分档分位数，q=0.90）
sV = muV - ttV
m_lv = {k: float(np.quantile(sV[lidV == k], 0.90)) for k in range(1, 5)}
print('\n四档裕量 (q=0.90):', {k: round(v, 3) for k, v in m_lv.items()})

# Persistence
gamP = pe - R.MARGIN
rows.append(['Persistence'] + list(stat(gamP, 'Persistence')))
# GRU 点预测
gamG = mu - R.MARGIN
rows.append(['GRU 点预测'] + list(stat(gamG, 'GRU point')))
# GRU + 分档校准退避
gamB = np.array([mu[i] - m_lv[lid[i]] for i in range(len(mu))])
rows.append(['GRU+退避(校准)'] + list(stat(gamB, 'GRU+BO calib')))
# Genie
gamGen = tt - R.MARGIN
rows.append(['Genie'] + list(stat(gamGen, 'Genie')))

df = pd.DataFrame(rows, columns=['strategy', 'goodput', 'waste', 'withheld', 'fail'])
OUT = os.path.join(HERE, '结果_20dB')
df.to_csv(os.path.join(OUT, 'Table3_corrected.csv'), index=False, encoding='utf-8-sig')

# ---------- 表5：四档校准结果 ----------
print('\n=== 表5（四档）===')
rows5 = []
for k in range(1, 5):
    mk = lid == k
    gam = mu[mk] - m_lv[k]
    net, hard, flo, un, vio = closure(gam, tt[mk])
    cov = 100*np.mean(tt[mk] >= gam)
    fail = 100*((hard+flo+un+vio) > 0).mean()
    rows5.append([k, m_lv[k], cov, net.mean(), fail])
    print('  档%d 裕量%.3f 覆盖%.1f%% 吞吐%.3f 失败%.1f%%' % (k, m_lv[k], cov, net.mean(), fail))
cov_all = 100*np.mean(tt >= np.array([mu[i]-m_lv[lid[i]] for i in range(len(mu))]))
net_all, hard, flo, un, vio = closure(gamB, tt)
fail_all = 100*((hard+flo+un+vio) > 0).mean()
rows5.append(['overall', np.nan, cov_all, net_all.mean(), fail_all])
print('  总体 覆盖%.1f%% 吞吐%.3f 失败%.1f%%' % (cov_all, net_all.mean(), fail_all))
pd.DataFrame(rows5, columns=['level', 'margin', 'cover', 'goodput', 'fail']).to_csv(
    os.path.join(OUT, 'Table5_corrected.csv'), index=False, encoding='utf-8-sig')
print('\n已保存 Table3_corrected.csv / Table5_corrected.csv')
