# -*- coding: utf-8 -*-
"""分析固定风速 qcal 重跑：等失败率对照 + 汇总表 + 图。"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

for name in ['Microsoft YaHei', 'SimHei']:
    if any(f.name == name for f in fm.fontManager.ttflist):
        plt.rcParams['font.sans-serif'] = [name]
        break
plt.rcParams['axes.unicode_minus'] = False

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R
from matstruct import loadmat

OUT = os.path.join(HERE, '结果_20dB_fixedv_qcal')
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
BASES = {
    'slow (main)': None,
    'v=0.5, 60Hz': os.path.join(ROOT, '修改V3', '11月25日', '固定风速'),
    'v=0.5, 240Hz': os.path.join(ROOT, '修改V3', '11月25日', '固定风速', '240Hz'),
}
LEVELS = {1: 'weak', 2: 'moderate', 3: 'strong', 4: 'very_strong'}
SHIFT = 5.0
Q = 0.90


def get_data(scen):
    if scen == 'slow (main)':
        return R.mu + SHIFT, R.tt + SHIFT, R.lid.astype(int), None
    base = BASES[scen]
    D = loadmat(os.path.join(base, 'step03_数据集', 'gru_dataset_phys.mat'))['D']
    P = loadmat(os.path.join(base, 'step04_训练GRU', 'step4_gru_pred.mat'))
    pred = P['predDb'].ravel() + SHIFT
    true = P['trueDb'].ravel() + SHIFT
    lid = P['lid'].ravel().astype(int)
    imp = D['test']['imp'].ravel().astype(int)
    return pred, true, lid, imp


def qcal_g(pred, true, lid, imp, scen):
    if scen == 'slow (main)':
        muV, ttV, lidV = R.muV + SHIFT, R.ttV + SHIFT, R.lidV.astype(int)
        mL = {L: float(np.quantile(muV[lidV == L] - ttV[lidV == L], Q)) for L in range(1, 5)}
        return np.array([pred[i] - mL[lid[i]] for i in range(len(pred))]), mL
    g = np.full(len(pred), np.nan)
    mL = {}
    for L in range(1, 5):
        idx = np.where(lid == L)[0]
        ms = []
        for u in np.unique(imp[idx]):
            cal = idx[imp[idx] != u]
            ev = idx[imp[idx] == u]
            m = float(np.quantile(pred[cal] - true[cal], Q))
            g[ev] = pred[ev] - m
            ms.append(m)
        mL[L] = float(np.mean(ms))
    return g, mL


def stat(g, true):
    net, hard, flo, un, vio = R.closure_v4(g, true)
    fail = hard + flo + un + vio
    return float(net.mean()), 100 * float(fail.mean()), 100 * float(vio.mean()), 100 * float(un.mean())


rows = []
for scen in BASES:
    pred, true, lid, imp = get_data(scen)
    gq, mL = qcal_g(pred, true, lid, imp, scen)
    gp_q, f_q, w_q, u_q = stat(gq, true)
    gp_p, f_p, w_p, u_p = stat(pred - 0.5, true)
    # 全局常数裕量扫描（oracle on test，仅用于等失败率诊断）
    mgs = np.arange(0, 8.001, 0.05)
    curve = np.array([(mg,) + stat(pred - mg, true)[:2] for mg in mgs])
    order = np.argsort(curve[:, 2])
    f_sorted = curve[order, 2]
    gp_sorted = curve[order, 1]
    gp_eq = float(np.interp(f_q, f_sorted, gp_sorted))
    # 强档
    s = lid == 3
    gp_qs, f_qs = stat(gq[s], true[s])[:2]
    gp_ps, f_ps = stat(pred[s] - 0.5, true[s])[:2]
    rows.append(dict(scenario=scen,
                     point_gp=gp_p, point_fail=f_p,
                     qcal_gp=gp_q, qcal_fail=f_q,
                     qcal_gain_vs_point=100 * (gp_q / gp_p - 1),
                     global_equal_fail_gp=gp_eq,
                     qcal_gain_vs_global=100 * (gp_q / gp_eq - 1),
                     strong_point_gp=gp_ps, strong_point_fail=f_ps,
                     strong_qcal_gp=gp_qs, strong_qcal_fail=f_qs,
                     strong_qcal_gain=100 * (gp_qs / gp_ps - 1),
                     margins=','.join('%.2f' % mL[L] for L in range(1, 5))))

df = pd.DataFrame(rows)
df.to_csv(os.path.join(OUT, 'Table_fixedv_qcal_equal_fail.csv'), index=False, encoding='utf-8-sig')
print(df.round(3).to_string(index=False))

# ---------------- 图（2×2） ----------------
fig, axes = plt.subplots(2, 2, figsize=(10.8, 8.2), dpi=300)
axes = axes.ravel()
scen_labels = ['慢衰落\n(主实验)', '固定 v=0.5\n60 Hz', '固定 v=0.5\n240 Hz']
x = np.arange(3)
w = 0.34
for ax, (col_p, col_q, ylab, title, f_pct) in zip(
        axes[:3],
        [('strong_point_gp', 'strong_qcal_gp', '强档 goodput (bit/复符号)', '(a) 强档吞吐', False),
         ('strong_point_fail', 'strong_qcal_fail', '强档整帧失败率 (%)', '(b) 强档失败率', True),
         ('point_gp', 'qcal_gp', '总体 goodput (bit/复符号)', '(c) 总体：点预测 vs 分档校准', False)]):
    ax.bar(x - w/2, df[col_p], w, color='#7FA8C9', label='GRU 点预测')
    ax.bar(x + w/2, df[col_q], w, color='#C46A1B', label='GRU+分档残差校准')
    ax.set_xticks(x)
    ax.set_xticklabels(scen_labels, fontsize=9)
    ax.set_ylabel(ylab, fontsize=10)
    ax.set_title(title, fontsize=12, fontweight='bold', color='#0B3D66')
    ax.grid(axis='y', alpha=0.25)
    for i in range(3):
        for off, col in [(-w/2, col_p), (w/2, col_q)]:
            v = df.loc[i, col]
            ax.text(i + off, v + (1.5 if f_pct else 0.04), '%.2f' % v,
                    ha='center', va='bottom', fontsize=8.5)
axes[0].set_ylim(0, 2.15)
axes[1].set_ylim(0, 45)

# (d) 等失败率：qcal vs 全局常数裕量
ax = axes[3]
ax.bar(x - w/2, df['global_equal_fail_gp'], w, color='#9BB7A9', label='全局常数裕量（等失败率）')
ax.bar(x + w/2, df['qcal_gp'], w, color='#C46A1B', label='分档残差校准')
ax.set_xticks(x)
ax.set_xticklabels(scen_labels, fontsize=9)
ax.set_ylabel('总体 goodput (bit/复符号)', fontsize=10)
ax.set_title('(d) 等失败率：分档校准（橙）vs 全局常数（绿）', fontsize=11.5, fontweight='bold', color='#0B3D66')
ax.grid(axis='y', alpha=0.25)
for i in range(3):
    for off, col in [(-w/2, 'global_equal_fail_gp'), (w/2, 'qcal_gp')]:
        v = df.loc[i, col]
        ax.text(i + off, v + 0.04, '%.2f' % v, ha='center', va='bottom', fontsize=8.5)
    ax.text(i, 3.50, '+%.1f%%' % df.loc[i, 'qcal_gain_vs_global'], ha='center', va='bottom',
            fontsize=9.5, color='#C46A1B', fontweight='bold')
ax.set_ylim(0, 3.9)

# 统一图例放底部，避免与柱顶数字重叠
from matplotlib.patches import Patch
handles = [Patch(color='#7FA8C9', label='GRU 点预测'),
           Patch(color='#C46A1B', label='GRU+分档残差校准'),
           Patch(color='#9BB7A9', label='全局常数裕量（等失败率）')]
fig.legend(handles=handles, loc='lower center', ncol=3, frameon=False, fontsize=9)
plt.tight_layout(rect=[0, 0.06, 1, 1])
fig.savefig(os.path.join(OUT, 'Fig_fixedv_qcal.png'), dpi=300, bbox_inches='tight', facecolor='white')
print('saved figure')
