# -*- coding: utf-8 -*-
"""固定风速 60/240 Hz：用【分档残差校准 q=0.90】重跑（终稿 20 dB 口径）。

固定风速数据集只保存了测试集逐帧预测，没有验证集预测；因此这里采用
【按独立实现的 5 折留一校准】：每次用同一档其余 4 个实现的残差定 m_q，
在被留出的实现上评估。这样校准与评估仍然按实现分离，不泄漏。

输出：结果_20dB_fixedv_qcal/
  Table_fixedv_qcal.csv            总体/分档：Fixed/Persistence/GRU点预测/GRU+qcal/Genie
  Table_fixedv_qcal_margins.csv    每折每档的裕量、覆盖率
  Table_fixedv_qcal_vs_kvssigma.csv qcal 与旧 kσ 边界结果对照
  Fig_fixedv_qcal.png              强档/总体对照图
"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R
from matstruct import loadmat

SHIFT = 5.0          # 终稿 20 dB（15 dB 生成 + 5 dB）
Q = 0.90
MARGIN = 0.5
LEVELS = {1: 'weak', 2: 'moderate', 3: 'strong', 4: 'very_strong'}
OUT = os.path.join(HERE, '结果_20dB_fixedv_qcal')
os.makedirs(OUT, exist_ok=True)

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
BASES = {
    'v=0.5 m/s, 60 Hz': os.path.join(ROOT, '修改V3', '11月25日', '固定风速'),
    'v=0.5 m/s, 240 Hz': os.path.join(ROOT, '修改V3', '11月25日', '固定风速', '240Hz'),
}


def load_scenario(base):
    D = loadmat(os.path.join(base, 'step03_数据集', 'gru_dataset_phys.mat'))['D']
    P = loadmat(os.path.join(base, 'step04_训练GRU', 'step4_gru_pred.mat'))
    mu0 = float(np.ravel(D['normMu'])[0])
    sd0 = float(np.ravel(D['normSd'])[0])
    W = int(np.ravel(D['W'])[0])
    pred = P['predDb'].ravel().astype(float)
    true = P['trueDb'].ravel().astype(float)
    lid = P['lid'].ravel().astype(int)
    imp = D['test']['imp'].ravel().astype(int)
    X = D['test']['X']
    pers = X[:, W - 1] * sd0 + mu0
    assert len(pred) == len(true) == len(lid) == len(imp) == len(pers)
    return dict(pred=pred + SHIFT, true=true + SHIFT, pers=pers + SHIFT,
                lid=lid, imp=imp, W=W, n=len(true))


def fixed_closure(t):
    """固定 256-QAM H=5.5：R=4.1667；按真实 SNR 判交付。"""
    i55 = int(np.argmin(np.abs(R.RS - (5.5 - (1 - R.R_FEC) * 8))))
    n = len(t)
    net = np.zeros(n); hard = np.zeros(n); flo = np.zeros(n); vio = np.zeros(n)
    for i in range(n):
        if t[i] < R.HARD:
            hard[i] = 1; continue
        jt = R.jgrid(t[i])
        if R.IDX[jt] < 0:
            flo[i] = 1; continue
        if float(np.interp(t[i], R.Sg, R.MI[i55], left=0, right=R.MI[i55, -1])) + 1e-9 >= R.RS[i55]:
            net[i] = R.RS[i55]
        else:
            vio[i] = 1
    return net, hard, flo, np.zeros(n), vio


def summarize(net, hard, flo, un, vio):
    fail = hard + flo + un + vio
    return dict(goodput=float(net.mean()), fail=100 * float(fail.mean()),
                waste=100 * float(vio.mean()), withheld=100 * float(un.mean()),
                floor=100 * float(flo.mean()), hard=100 * float(hard.mean()))


def tau_ratio(true, lid, imp):
    """逐实现一阶自相关 -> tau(帧) -> Tframe/tau_c = 1/tau(帧)。"""
    rows = {}
    for L in range(1, 5):
        s = lid == L
        rr = []
        for u in np.unique(imp[s]):
            x = true[s & (imp == u)]
            x = x - x.mean()
            if len(x) > 2 and x.std() > 0:
                rr.append(np.corrcoef(x[:-1], x[1:])[0, 1])
        rho = float(np.mean(rr))
        tau = -1.0 / np.log(max(min(rho, 0.999), 1e-3))
        rows[L] = (rho, tau, 1.0 / tau)
    return rows


def qcal_oof(pred, true, lid, imp, q=Q):
    """5 折留一实现校准：返回逐帧 qcal 门限、逐折裕量。"""
    g = np.full(len(pred), np.nan)
    folds = []
    for L in range(1, 5):
        idxL = np.where(lid == L)[0]
        for u in np.unique(imp[idxL]):
            cal = idxL[imp[idxL] != u]
            ev = idxL[imp[idxL] == u]
            e_cal = pred[cal] - true[cal]
            m = float(np.quantile(e_cal, q))
            g[ev] = pred[ev] - m
            folds.append(dict(level=L, holdout=int(u), margin=m,
                              cover=100 * float(np.mean(true[ev] >= g[ev])),
                              n_cal=len(cal), n_ev=len(ev)))
    assert not np.isnan(g).any()
    return g, pd.DataFrame(folds)


rows = []
margin_rows = []
for scen, base in BASES.items():
    S = load_scenario(base)
    pred, true, pers, lid, imp = S['pred'], S['true'], S['pers'], S['lid'], S['imp']

    # 固定 / 持续 / 点预测 / Genie
    res = {}
    res['Fixed'] = fixed_closure(true)
    res['Persistence'] = R.closure_v4(pers - MARGIN, true)
    res['GRU 点预测'] = R.closure_v4(pred - MARGIN, true)
    res['Genie'] = R.closure_v4(true - MARGIN, true)

    # 分档残差校准（留一实现）
    g_q, folds = qcal_oof(pred, true, lid, imp, Q)
    res['GRU+分档残差校准'] = R.closure_v4(g_q, true)
    folds['scenario'] = scen
    margin_rows.append(folds)

    # 总体 + 分档
    for name, (net, hard, flo, un, vio) in res.items():
        s = summarize(net, hard, flo, un, vio)
        rows.append([scen, 'overall', name, s['goodput'], s['fail'], s['waste'],
                     s['withheld'], s['floor'], s['hard']])
        for L in range(1, 5):
            m = lid == L
            sL = summarize(net[m], hard[m], flo[m], un[m], vio[m])
            rows.append([scen, LEVELS[L], name, sL['goodput'], sL['fail'], sL['waste'],
                         sL['withheld'], sL['floor'], sL['hard']])

    # 时间尺度 + 覆盖率
    tr = tau_ratio(true, lid, imp)
    cov = 100 * float(np.mean(true >= g_q))
    print('\n===== %s =====' % scen)
    print('  Tframe/tauc: ' + ', '.join(
        '%s %.2f' % (LEVELS[L], tr[L][2]) for L in range(1, 5)))
    print('  qcal 总体覆盖 %.1f%%；逐档覆盖：%s' % (
        cov, ', '.join('%s %.1f%%' % (LEVELS[L], 100 * np.mean(true[lid == L] >= g_q[lid == L]))
                       for L in range(1, 5))))
    print('  裕量（5 折均值/范围）：')
    for L in range(1, 5):
        f = folds[folds.level == L]
        print('    %-12s %.3f dB  [%.3f, %.3f]' % (LEVELS[L], f.margin.mean(), f.margin.min(), f.margin.max()))

    ov = pd.DataFrame([r for r in rows if r[0] == scen and r[1] == 'overall'],
                      columns=['scenario', 'level', 'method', 'goodput', 'fail',
                               'waste', 'withheld', 'floor', 'hard']).set_index('method')
    # 用分档表算强档增益
    tab = pd.DataFrame(rows, columns=['scenario', 'level', 'method', 'goodput', 'fail',
                                      'waste', 'withheld', 'floor', 'hard'])
    mg = tab[(tab.scenario == scen) & (tab.level == 'strong')].set_index('method')['goodput']
    print('  总体 qcal vs 点预测: %+.2f%%' % (100 * (ov.loc['GRU+分档残差校准', 'goodput'] /
                                                    ov.loc['GRU 点预测', 'goodput'] - 1)))
    print('  强档 qcal vs 点预测: %+.2f%%' % (100 * (mg['GRU+分档残差校准'] / mg['GRU 点预测'] - 1)))

tab = pd.DataFrame(rows, columns=['scenario', 'level', 'method', 'goodput', 'fail',
                                  'waste', 'withheld', 'floor', 'hard'])
tab.to_csv(os.path.join(OUT, 'Table_fixedv_qcal.csv'), index=False, encoding='utf-8-sig')
marg = pd.concat(margin_rows, ignore_index=True)
marg.to_csv(os.path.join(OUT, 'Table_fixedv_qcal_margins.csv'), index=False, encoding='utf-8-sig')
print('\n已保存 ->', OUT)
