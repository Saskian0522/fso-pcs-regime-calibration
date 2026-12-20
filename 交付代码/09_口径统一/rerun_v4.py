# -*- coding: utf-8 -*-
"""
在 Python 侧忠实重跑 V4 主闭环（对应 03_熵表与主闭环/v3_f05_final_v4.m）。
不依赖 MATLAB：直接读 v3_sigma_step4.mat（逐帧 mu/sigma/true/pers）与 v3_f02_gmi.mat。

步骤：
  1) 先用【旧口径/15 dB】复跑，核对能否复现论文表 3（1.166/1.448/1.597/1.712/2.195）
     —— 这是重跑是否可信的唯一判据；
  2) 再跑【V4 + 30 dB】，输出表 3/图 7/图 8/图 10 所需的全部数据。

输出：结果_V4_30dB/*.csv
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
OUT = os.path.join(HERE, '结果_V4_30dB')
os.makedirs(OUT, exist_ok=True)

R_FEC, MMOD, HMIN, HARD, MARGIN, KDEF = 5 / 6, 8, 0.5, -10.0, 0.5, 3.0
LEVELS = {1: 'weak', 2: 'moderate', 3: 'strong', 4: 'very_strong'}
METHODS = ['Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie']

# ---------------- 载入 ----------------
S = loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
G = loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
Sf, hf = G['Sf'].ravel(), G['hf'].ravel()
Sg, MI = G['Sg_coarse'].ravel(), G['auditMI']
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
MS, HS = CFG['M'].to_numpy(float), CFG['H_target'].to_numpy(float)
RS = HS - (1 - R_FEC) * np.log2(MS)

mu = S['muTe'].ravel(); sg = S['sigTe'].ravel(); tt = S['trueTe'].ravel()
pe = S['persTe'].ravel(); lid = S['lidTe'].ravel().astype(int); imp = S['impTe'].ravel().astype(int)
muV = S['muVa'].ravel(); sgV = S['sigVa'].ravel(); ttV = S['trueVa'].ravel()
lidV = S['lidVa'].ravel().astype(int)

# ---------------- V4 表 ----------------
GRID = np.arange(-6, 40.001, 0.05)
CURVES = np.vstack([np.interp(GRID, Sg, MI[i], left=0.0, right=MI[i, -1]) for i in range(len(MS))])
RM = np.where(CURVES >= RS[:, None], RS[:, None], -np.inf)
IDX = np.argmax(RM, axis=0)
RACH = RM[IDX, np.arange(len(GRID))]
OK = np.isfinite(RACH) & (RACH > 0)
IDX = np.where(OK, IDX, -1); RACH = np.where(OK, RACH, 0.0)
FLOOR = GRID[int(np.argmax(RACH > 0))]


def jgrid(g):
    return int(min(max(round((g - GRID[0]) / 0.05), 0), len(GRID) - 1))


def hach(g):
    return float(np.interp(g, Sf, hf))


# ---------------- 两套判决 ----------------
def closure_old(gamma, t):
    n = len(t)
    net = np.zeros(n); hard = np.zeros(n); flo = np.zeros(n); un = np.zeros(n); vio = np.zeros(n)
    for i in range(n):
        if t[i] < HARD:
            hard[i] = 1; continue
        if hach(t[i]) < HMIN:
            flo[i] = 1; continue
        if hach(gamma[i]) < HMIN:
            un[i] = 1; continue
        hp = min(MMOD, hach(gamma[i]))
        if hp > hach(t[i]) + 1e-9:
            vio[i] = 1
        else:
            net[i] = hp * R_FEC
    return net, hard, flo, un, vio


def closure_v4(gamma, t):
    n = len(t)
    net = np.zeros(n); hard = np.zeros(n); flo = np.zeros(n); un = np.zeros(n); vio = np.zeros(n)
    for i in range(n):
        if t[i] < HARD:
            hard[i] = 1; continue
        jt = jgrid(t[i])
        if IDX[jt] < 0:
            flo[i] = 1; continue
        jg = jgrid(gamma[i])
        i2 = IDX[jg]
        if i2 < 0:
            un[i] = 1; continue
        R = RS[i2]
        if float(np.interp(t[i], Sg, MI[i2], left=0, right=MI[i2, -1])) + 1e-9 >= R:
            net[i] = R
        else:
            vio[i] = 1
    return net, hard, flo, un, vio


def run_all(mu_, sg_, tt_, pe_, shift, k, closure):
    mu_, tt_, pe_ = mu_ + shift, tt_ + shift, pe_ + shift
    gam = np.column_stack([np.full(len(tt_), 8.0 + shift), pe_ - MARGIN,
                           mu_ - MARGIN, mu_ - MARGIN - k * sg_, tt_])
    out = {}
    for j, m in enumerate(METHODS):
        out[m] = closure(gam[:, j], tt_)
    return out, tt_, mu_


def summarize(res, lid_, nL=4):
    rows, overall = [], []
    for m in METHODS:
        net, hard, flo, un, vio = res[m]
        fail = hard + flo + un + vio
        overall.append([m, net.mean(), 100 * fail.mean(), 100 * vio.mean(),
                        100 * hard.mean(), 100 * flo.mean(), 100 * un.mean()])
        for L in range(1, nL + 1):
            s = lid_ == L
            rows.append([LEVELS[L], m, net[s].mean(), 100 * hard[s].mean(),
                         100 * flo[s].mean(), 100 * vio[s].mean(), 100 * un[s].mean(),
                         100 * (hard[s] + flo[s] + un[s] + vio[s]).mean()])
    cols = ['level', 'method', 'netThroughput', 'hardPct', 'pcsFloorPct',
            'wastePct', 'withheldPct', 'totalFailPct']
    return pd.DataFrame(rows, columns=cols), pd.DataFrame(
        overall, columns=['method', 'netOverAll', 'failPct', 'wastePct',
                          'hardPct', 'floorPct', 'withheldPct'])


def cluster_ci(net_all, lid_, imp_, B=4000, seed=20261124):
    rng = np.random.default_rng(seed)
    out = []
    for L in range(1, 5):
        impls = np.unique(imp_[lid_ == L])
        s = np.where(lid_ == L)[0]
        for m in METHODS:
            v = net_all[m][s]
            per_impl = np.array([v[imp_[s] == u].mean() for u in impls])
            bs = np.array([per_impl[rng.integers(0, len(per_impl), len(per_impl))].mean()
                           for _ in range(B)])
            out.append([LEVELS[L], m, v.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5)])
    return pd.DataFrame(out, columns=['level', 'method', 'mean', 'ci_lo', 'ci_hi'])


def main():
    # ---------- 1) 旧口径复跑（校验） ----------
    res0, t0, _ = run_all(mu, sg, tt, pe, 0.0, KDEF, closure_old)
    _, ov0 = summarize(res0, lid)   # summarize 返回 (分档, 总体)
    print('【校验】旧口径 / 15 dB 复跑 vs 论文表 3：')
    ref = {'Fixed': 1.1660, 'Persistence': 1.4479, 'GRU': 1.5972, 'GRU-BO': 1.7117, 'Genie': 2.1950}
    ok = True
    for _, r in ov0.iterrows():
        mname = r['method']
        d = abs(r['netOverAll'] - ref[mname])
        ok &= d < 5e-4
        print(f"   {mname:12s} {r['netOverAll']:.4f}  (论文 {ref[mname]:.4f}, Δ={d:.1e})"
              f"  失败 {r['failPct']:5.1f}%  报废 {r['wastePct']:5.1f}%")
    print('   →', '一致，重跑可信' if ok else '不一致，需排查')
    if not ok:
        raise SystemExit(1)

    # ---------- 2) V4 + 30 dB ----------
    resN, tN, muN = run_all(mu, sg, tt, pe, 15.0, KDEF, closure_v4)
    tab, ov = summarize(resN, lid)
    ci = cluster_ci({m: resN[m][0] for m in METHODS}, lid, imp)

    tab.to_csv(os.path.join(OUT, '表_分档_V4_30dB.csv'), index=False, encoding='utf-8-sig')
    ov.to_csv(os.path.join(OUT, '表_总体_V4_30dB.csv'), index=False, encoding='utf-8-sig')
    ci.to_csv(os.path.join(OUT, '表_CI_V4_30dB.csv'), index=False, encoding='utf-8-sig')

    print('\n【结果】V4 + 30 dB')
    print(ov.to_string(index=False))
    print()
    print(tab.pivot(index='method', columns='level', values='netThroughput')
             .reindex(METHODS)[['weak', 'moderate', 'strong', 'very_strong']].round(3).to_string())

    # ---------- 3) k 扫描 ----------
    ks = np.arange(0, 6.001, 0.5)
    rows = []
    for k in ks:
        rk, _, _ = run_all(mu, sg, tt, pe, 15.0, k, closure_v4)
        for L in range(1, 5):
            s = lid == L
            rows.append([LEVELS[L], k, rk['GRU-BO'][0][s].mean(), 100 * rk['GRU-BO'][4][s].mean()])
        rows.append(['overall', k, rk['GRU-BO'][0].mean(), 100 * rk['GRU-BO'][4].mean()])
    ksweep = pd.DataFrame(rows, columns=['level', 'k', 'netThroughput', 'wastePct'])
    ksweep.to_csv(os.path.join(OUT, '表_k扫描_V4_30dB.csv'), index=False, encoding='utf-8-sig')

    # 验证集上选 k（与论文做法一致：只用 val）
    vrows = []
    try:
        persVa = S['persVa'].ravel()
        for k in ks:
            mu_, tt_, pe_ = muV + 15.0, ttV + 15.0, persVa + 15.0
            gam = np.column_stack([np.full(len(tt_), 23.0), pe_ - MARGIN, mu_ - MARGIN,
                                   mu_ - MARGIN - k * sgV, tt_])
            nt = closure_v4(gam[:, 3], tt_)[0]
            vrows.append([k, nt.mean()])
        pd.DataFrame(vrows, columns=['k', 'val_net']).to_csv(
            os.path.join(OUT, '表_k扫描_验证集_V4_30dB.csv'), index=False, encoding='utf-8-sig')
        kbest = max(vrows, key=lambda x: x[1])[0]
        print(f'\n验证集最优 k = {kbest}（val 吞吐 {max(x[1] for x in vrows):.4f}）')
    except KeyError:
        pass

    # ---------- 4) 一帧延迟代价 ----------
    lag = []
    for L in range(1, 5):
        s = lid == L
        lag.append([LEVELS[L], resN['GRU'][0][s].mean(), resN['Persistence'][0][s].mean(),
                    resN['Fixed'][0][s].mean(), resN['Genie'][0][s].mean(),
                    100 * (resN['GRU'][0][s].mean() / resN['Persistence'][0][s].mean() - 1)
                    if resN['Persistence'][0][s].mean() > 0 else np.nan])
    pd.DataFrame(lag, columns=['level', 'GRU', 'Persistence', 'Fixed', 'Genie', 'lag_gain_pct']).to_csv(
        os.path.join(OUT, '表_一帧延迟_V4_30dB.csv'), index=False, encoding='utf-8-sig')

    # ---------- 5) 速率表曲线 ----------
    pd.DataFrame({'gamma_dB': GRID, 'R_ach': RACH, 'best_cfg': IDX}).to_csv(
        os.path.join(OUT, '表_速率表_V4.csv'), index=False, encoding='utf-8-sig')

    # ---------- 6) 关键数字 ----------
    o = ov.set_index('method')
    b = o.loc['GRU-BO', 'netOverAll']; g = o.loc['GRU', 'netOverAll']
    f = o.loc['Fixed', 'netOverAll']; ge = o.loc['Genie', 'netOverAll']
    print(f"\n退避/Fixed = {b/f:.3f} 倍 (+{100*(b/f-1):.1f}%)")
    print(f"退避/点预测 = {b/g:.3f} 倍 (+{100*(b/g-1):.1f}%)")
    print(f"达 Genie = {100*b/ge:.1f}%")
    print(f"报废率: 点预测 {o.loc['GRU','wastePct']:.1f}% → 退避 {o.loc['GRU-BO','wastePct']:.1f}%")
    print(f"地板-V4 = {FLOOR:.2f} dB")


if __name__ == '__main__':
    main()
