# -*- coding: utf-8 -*-
"""
V4 口径核算（最终版）
=====================
按 PAS 标准式重建"可达净速率表"，并用已存档的逐帧 (t, γ_th) 复算新旧口径的差异。

口径 V4：
  H(X) ∈ [2, log2 M]           星座熵（符号位恒均匀，故 ≥2）
  R    = H - (1-r)·log2 M      净速率（逐符号比特）
  可行  ⇔ MI_{M,H}(γ) ≥ R      互信息判据（BMD 双射下 MI 即可达速率）
  R_ach(γ) = max{R : 存在 (M,H) 可行}

输入：修改V3/data/v3_f02_gmi.mat（auditMI、Sg、Sf、hf）
      修改V3/tables/V3_F02_configs.csv（28 个 (M,H,ν)，行序与 audit 一致）
      修改V3/tables/decision_map.csv（1080 帧的 t、γ_th、level）
输出：表_V4_速率对照.csv、表_V4_分档影响.csv
"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mat5 import loadmat

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
V3 = os.path.join(ROOT, '修改V3')
R_FEC, MMAX, HMIN, HARD = 5.0 / 6.0, 8, 0.5, -10.0
LEVELS = {1: '弱 r0=20mm', 2: '中 r0=5mm', 3: '强 r0=2mm', 4: '极强 r0=1mm'}

G = loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
Sg, MI = G['Sg_coarse'].ravel(), G['auditMI']
Sf, hf = G['Sf'].ravel(), G['hf'].ravel()
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
assert len(CFG) == MI.shape[0]
MS, HS = CFG['M'].to_numpy(float), CFG['H_target'].to_numpy(float)
RS = HS - (1 - R_FEC) * np.log2(MS)

GRID = np.arange(-6, 26.001, 0.05)
CURVES = np.vstack([np.interp(GRID, Sg, MI[i]) for i in range(MI.shape[0])])
RM = np.where(CURVES >= RS[:, None], RS[:, None], -np.inf)
IDX = np.argmax(RM, axis=0)
RACH = RM[IDX, np.arange(len(GRID))]
OK = np.isfinite(RACH) & (RACH > 0)
IDX = np.where(OK, IDX, -1)
RACH = np.where(OK, RACH, 0.0)
FLOOR = GRID[int(np.argmax(RACH > 0))]


def r_v4(g):
    return float(np.interp(g, GRID, RACH))


def pick(g):
    j = int(np.argmin(np.abs(GRID - g)))
    return (None if IDX[j] < 0 else (IDX[j], float(RACH[j])))


def hach(g):
    return float(np.interp(g, Sf, hf))


def main():
    # ---------- 0) 自检：H=M 时应复现 LDPC 锚点的 MI 门限 ----------
    chk = []
    for M_, H_ in [(4, 2), (16, 4), (64, 6), (256, 8)]:
        i = int(np.where((MS == M_) & (HS == H_))[0][0])
        R_ = H_ - (1 - R_FEC) * np.log2(M_)
        g_cross = float(np.interp(R_, MI[i, :], Sg))
        chk.append([M_, H_, round(R_, 3), round(g_cross, 2)])
    print('自检：净速率门的 MI 交点（应等于 V3_G05_ldpc_compare 的 MIcrit 列）')
    for row in chk:
        print('   M=%3d H=%d R=%.3f  MI 交点 %.2f dB' % tuple(row))
    print('   （V3_G05_ldpc_compare 的 MIcrit：4.43 / 10.91 / 16.30 / 21.39 dB）\n')

    # ---------- 1) 速率表 ----------
    rows = []
    for g in [-6, -4, -2, 0, 2, 4, 6, 8, 10, 12, 15, 18, 20, 22, 24, 26]:
        p = pick(g)
        rows.append({
            'γ_dB': g,
            'V4净速率_R_ach': round(r_v4(g), 3),
            '可选M': '' if p is None else int(MS[p[0]]),
            '选定熵H*': '' if p is None else round(HS[p[0]], 1),
            '原口径_H·r': round(min(MMAX, hach(g)) * R_FEC, 3),
        })
    t1 = pd.DataFrame(rows)
    t1.to_csv(os.path.join(HERE, '表_V4_速率对照.csv'), index=False, encoding='utf-8-sig')

    # ---------- 2) 逐帧复算 ----------
    dm = pd.read_csv(os.path.join(V3, 'tables', 'decision_map.csv'))
    t, gbo, lv = dm['t'].to_numpy(float), dm['gamma'].to_numpy(float), dm['level'].to_numpy(int)
    ht = np.array([hach(x) for x in t])

    # 旧口径（用于验证复算能复现论文）
    h_bo = np.minimum(MMAX, np.array([hach(x) for x in gbo]))
    gate = (t >= HARD) & (ht >= HMIN) & (h_bo >= HMIN)
    old_bo = np.where(gate & (h_bo <= ht + 1e-9), h_bo * R_FEC, 0)
    old_ge = np.where((t >= HARD) & (ht >= HMIN), np.minimum(MMAX, ht) * R_FEC, 0)
    h_fix = hach(8.0)
    old_fix = np.where((t >= HARD) & (h_fix <= ht), h_fix * R_FEC, 0)

    # 新口径
    i_fix, r_fix = pick(8.0)
    new_bo = np.zeros_like(t); new_ge = np.zeros_like(t); new_fix = np.zeros_like(t)
    deliv = np.zeros_like(t)
    for n in range(len(t)):
        new_ge[n] = r_v4(t[n])
        if t[n] < HARD:
            continue
        if np.interp(t[n], Sg, MI[i_fix]) + 1e-9 >= r_fix:
            new_fix[n] = r_fix
        p = pick(gbo[n])
        if p is None:
            continue
        i, r = p
        if np.interp(t[n], Sg, MI[i]) + 1e-9 >= r:
            new_bo[n] = r
            deliv[n] = 1

    print('复算自检：旧口径 BO=%.4f（论文 1.7117）、Genie=%.4f（论文 2.1950）\n'
          % (old_bo.mean(), old_ge.mean()))

    out = []
    for l in sorted(set(lv)):
        s = lv == l
        out.append({
            '档位': LEVELS[l], '帧数': int(s.sum()),
            'Fixed_旧': round(float(old_fix[s].mean()), 3),
            'Fixed_新': round(float(new_fix[s].mean()), 3),
            'GRU+退避_旧': round(float(old_bo[s].mean()), 3),
            'GRU+退避_新': round(float(new_bo[s].mean()), 3),
            'Genie_旧': round(float(old_ge[s].mean()), 3),
            'Genie_新': round(float(new_ge[s].mean()), 3),
            '新交付率%': round(100 * float(deliv[s].mean()), 1),
            '退避/Fixed_旧': ('' if old_fix[s].mean() == 0 else round(float(old_bo[s].mean() / old_fix[s].mean()), 2)),
            '退避/Fixed_新': ('' if new_fix[s].mean() == 0 else round(float(new_bo[s].mean() / new_fix[s].mean()), 2)),
        })
    s_all = np.ones(len(t), bool)
    out.append({
        '档位': '总体', '帧数': int(len(t)),
        'Fixed_旧': round(float(old_fix.mean()), 3), 'Fixed_新': round(float(new_fix.mean()), 3),
        'GRU+退避_旧': round(float(old_bo.mean()), 3), 'GRU+退避_新': round(float(new_bo.mean()), 3),
        'Genie_旧': round(float(old_ge.mean()), 3), 'Genie_新': round(float(new_ge.mean()), 3),
        '新交付率%': round(100 * float(deliv.mean()), 1),
        '退避/Fixed_旧': round(float(old_bo.mean() / old_fix.mean()), 2),
        '退避/Fixed_新': round(float(new_bo.mean() / new_fix.mean()), 2),
    })
    t2 = pd.DataFrame(out)
    t2.to_csv(os.path.join(HERE, '表_V4_分档影响.csv'), index=False, encoding='utf-8-sig')

    print('V4 地板 = %.2f dB ; R_min=%.3f ; R_max=%.3f' % (FLOOR, RACH[RACH > 0].min(), RACH.max()))
    print('\n--- 速率对照 ---')
    print(t1.to_string(index=False))
    print('\n--- 分档影响（新旧口径） ---')
    print(t2.to_string(index=False))
    print('\n总体：退避较 Fixed 提升 %.1f%%（旧 %.1f%%）；达 Genie 的 %.1f%%（旧 %.1f%%）'
          % (100 * (new_bo.mean() / new_fix.mean() - 1), 100 * (old_bo.mean() / old_fix.mean() - 1),
             100 * new_bo.mean() / new_ge.mean(), 100 * old_bo.mean() / old_ge.mean()))


if __name__ == '__main__':
    main()
