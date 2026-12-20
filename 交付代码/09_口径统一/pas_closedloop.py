# -*- coding: utf-8 -*-
"""B：六策略 × 真实 PAS 链路的译码口径对照。

对每帧：策略选 (M,H,R) -> r=R/m 吸附到可选码率 -> H'=r*m（全匹配）
        -> 走完整 PAS（CCDM + LDPC + 成形映射 + BP 译码 + DM 逆）-> 成功/失败
        -> 译码吞吐 = R' * ok，其中 R'=H'-(1-r)m=m(2r-1)
"""
import os
import sys
import time
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R
from pas_general import one_frame

R.KDEF = 1.5
V3 = os.path.join(os.path.abspath(os.path.join(HERE, '..', '..')), '修改V3')
OUT = os.path.join(HERE, '结果_20dB')
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
S4 = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))

Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']
Hh = CFG.H_target.values; Mv = CFG.M.values
RS = Hh - (1 - 5 / 6) * np.log2(Mv)
SH = 5.0
t = S4['trueTe'].ravel() + SH
mu = S4['muTe'].ravel() + SH
sg = S4['sigTe'].ravel()
pe = S4['persTe'].ravel() + SH
lid = S4['lidTe'].ravel().astype(int)

GRID = np.arange(-6, 26.0001, 0.05)
FINE = np.vstack([np.interp(GRID, Sg, MI[i]) for i in range(len(Hh))])
feas = FINE >= RS[:, None]
RACH = np.where(feas, RS[:, None], 0.0).max(axis=0)
BEST = np.where(feas, RS[:, None], -np.inf).argmax(axis=0)

# 可用码率 -> (dv,dc)
CODES = {1/3: (2, 3), 1/2: (3, 6), 2/3: (3, 9), 3/4: (3, 12), 5/6: (3, 18)}
RATES = np.array(sorted(CODES.keys()))


def jx(g):
    return int(np.clip(round((g + 6) / 0.05), 0, len(GRID) - 1))


def pick_cont(g):
    j = jx(g)
    if RACH[j] <= 0:
        return None
    c = BEST[j]
    return float(Mv[c]), float(Hh[c]), float(RS[c])


def pick_mcs(g):
    best = None
    for Mx in (4, 16, 64, 256):
        m = np.log2(Mx)
        iu = np.where((Mv == Mx) & (np.isclose(Hh, m)))[0]
        if not len(iu):
            continue
        mi = np.interp(g, Sg, MI[iu[0]])
        for r in (1/2, 2/3, 3/4, 5/6):
            Rc = r * m
            if mi + 1e-9 >= Rc and (best is None or Rc > best[2]):
                best = (float(Mx), m, Rc)
    return best


def snap(M_hint, R):
    """在 (m, r) 上选最接近且不超过目标 R 的可实现点（全匹配 R=m(2r-1)，需 r>=(m-2)/m）。"""
    best = None
    for m in (2, 4, 6, 8):
        if m > R + 2 + 1e-9:      # 可行性：R >= m-2
            continue
        for r in RATES:
            if r < (m - 2) / m - 1e-12:
                continue
            Rp = m * (2 * r - 1)
            if Rp <= R + 1e-9 and (best is None or Rp > best[1]):
                best = (float(r), Rp, float(m))
    if best is None:
        return None
    r, Rp, m = best
    return r, Rp, m


STRATS = ['fixed', 'pers', 'gru', 'bo', 'genie', 'mcs']
res = []
rng = np.random.default_rng(20261126)
T0 = time.time()

for strat in STRATS:
    ok_n = 0; usable = 0; sumS = 0.0; sumD = 0.0; noRate = 0
    for i in range(len(t)):
        if strat == 'fixed':
            g = 13.0
        elif strat == 'pers':
            g = pe[i] - R.MARGIN
        elif strat == 'gru':
            g = mu[i] - R.MARGIN
        elif strat == 'bo':
            g = mu[i] - R.MARGIN - R.KDEF * sg[i]
        elif strat == 'genie':
            g = t[i]
        else:
            g = mu[i] - R.MARGIN - R.KDEF * sg[i]

        if strat == 'mcs':
            p = pick_mcs(g)
            if p is None:
                continue
            M, m, Rc = p
            Rv = Rc
        else:
            p = pick_cont(g)
            if p is None:
                continue
            M, Hp, Rv = p

        sn = snap(M, Rv)
        if sn is None:
            noRate += 1
            continue
        r, Rp, m_use = sn
        Hp2 = r * m_use
        M_use = int(2 ** m_use)
        dv, dc = CODES[r]
        usable += 1
        out = one_frame(M_use, float(Hp2), float(t[i]), rng, dv=dv, dc=dc)
        if out is None:
            noRate += 1
            usable -= 1
            continue
        sumS += Rp
        if out:
            ok_n += 1
            sumD += Rp
    res.append([strat, usable, noRate, 100 * ok_n / max(usable, 1),
                sumS / max(usable, 1), sumD / max(usable, 1)])
    print(f'{strat:7s} 可用 {usable:4d} | 译码成功率 {100*ok_n/max(usable,1):5.1f}% | '
          f'代理吞吐 {sumS/max(usable,1):.4f} | 译码吞吐 {sumD/max(usable,1):.4f} | {time.time()-T0:.0f}s',
          flush=True)

df = pd.DataFrame(res, columns=['strategy', 'nUsable', 'nNoRate', 'decOK_pct', 'goodputPAS', 'goodputDecoded'])
df.to_csv(os.path.join(OUT, 'Table_PAS_strategies.csv'), index=False, encoding='utf-8-sig')
print(df.to_string(index=False))
