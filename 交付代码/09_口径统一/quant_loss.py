# -*- coding: utf-8 -*-
"""实验3：PCS 与 MCS 的速率量化损失对比 + 成功率差的置信区间。"""
import os
import sys
import numpy as np
import pandas as pd

HERE = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\09_口径统一"
sys.path.insert(0, HERE)
import rerun_v4 as R

S = R.S
mu = S['muTe'].ravel() + 5
tt = S['trueTe'].ravel() + 5
lid = S['lidTe'].ravel().astype(int)
muV = S['muVa'].ravel() + 5
ttV = S['trueVa'].ravel() + 5
lidV = S['lidVa'].ravel().astype(int)
sV = muV - ttV
m_lv = {k: float(np.quantile(sV[lidV == k], 0.90)) for k in range(1, 5)}
m_mcs = {k: float(np.quantile(sV[lidV == k], 0.82)) for k in range(1, 5)}

RS_ALL = R.RS                      # 28 个 PCS 配置的净速率
print('PCS 动作集合大小 %d，速率种类 %d' % (len(RS_ALL), len(np.unique(np.round(RS_ALL, 6)))))

# MCS 动作集合：4 调制 × 5 码率
MODS = [4, 16, 64, 256]
RATES = [1/2, 2/3, 3/4, 4/5, 5/6]
MCS_SET = sorted({r * np.log2(m) for m in MODS for r in RATES})
print('MCS 动作集合大小 %d，速率: %s' % (len(MCS_SET), [round(v, 2) for v in MCS_SET]))


def ach_rate(t):
    """真实 SNR 处的可达净速率（代理包络）。"""
    j = R.jgrid(t)
    i = R.IDX[j]
    return 0.0 if i < 0 else float(R.RS[i])


def mcs_pick(g):
    """按 MCS 规则在该门限 g 下选最大可行码率（净速率）。"""
    best = 0.0
    for M in MODS:
        m = np.log2(M)
        idx = [i for i in range(len(R.MS)) if R.MS[i] == M and abs(R.HS[i] - m) < 1e-9]
        if not idx:
            continue
        i = idx[0]
        mi = float(np.interp(g, R.Sg, R.MI[i], left=0, right=R.MI[i, -1]))
        for rr in RATES:
            Rc = rr * m
            if mi + 1e-9 >= Rc and Rc > best:
                best = Rc
    return best


rows = []
for i in range(len(tt)):
    Rav = ach_rate(tt[i])
    # PCS
    gP = mu[i] - m_lv[lid[i]]
    jP = R.IDX[R.jgrid(gP)]
    Rp = 0.0 if jP < 0 else float(R.RS[jP])
    # MCS
    gM = mu[i] - m_mcs[lid[i]]
    Rm = mcs_pick(gM)
    rows.append([i, lid[i], tt[i], Rav, Rp, Rm])
df = pd.DataFrame(rows, columns=['i', 'level', 'snr', 'Rav', 'Rp', 'Rm'])

# 量化损失：仅在两者均有选择且可达速率>0 的帧上比较
sub = df[(df.Rav > 0) & (df.Rp > 0) & (df.Rm > 0)].copy()
sub['Lp'] = sub.Rav - sub.Rp
sub['Lm'] = sub.Rav - sub.Rm
print('\n可比较帧数 %d / %d' % (len(sub), len(df)))
print('PCS 平均量化损失 %.4f bit/复符号' % sub.Lp.mean())
print('MCS 平均量化损失 %.4f bit/复符号' % sub.Lm.mean())
print('差值（MCS − PCS）%.4f，相对 %.1f%%' % (sub.Lm.mean() - sub.Lp.mean(),
      100 * (sub.Lm.mean() / sub.Lp.mean() - 1) if sub.Lp.mean() > 0 else np.nan))

print('\n按档：')
print('档 | n | PCS 损失 | MCS 损失 | 比值')
for L in [1, 2, 3, 4]:
    s = sub[sub.level == L]
    if len(s) == 0:
        continue
    print(' %d | %3d | %7.4f | %7.4f | %.2f' % (L, len(s), s.Lp.mean(), s.Lm.mean(),
          s.Lm.mean() / s.Lp.mean() if s.Lp.mean() > 0 else np.nan))

# 速率选择分布（步长 0.5 bit 分箱）
print('\n速率选择分布（净速率分箱，帧数）：')
bins = np.arange(0, 7.01, 0.5)
hp, _ = np.histogram(sub.Rp, bins=bins)
hm, _ = np.histogram(sub.Rm, bins=bins)
for k in range(len(hp)):
    if hp[k] or hm[k]:
        print('  [%.1f,%.1f): PCS %3d | MCS %3d' % (bins[k], bins[k + 1], hp[k], hm[k]))

out = os.path.join(HERE, '结果_20dB', 'Table_quant_loss.csv')
sub[['i', 'level', 'snr', 'Rav', 'Rp', 'Rm', 'Lp', 'Lm']].to_csv(out, index=False, encoding='utf-8-sig')
print('\n已保存 Table_quant_loss.csv')
