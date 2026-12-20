# -*- coding: utf-8 -*-
"""共形预测校准：全局裕量 vs σ 归一化裕量（均有覆盖率保证）。"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R

V3 = os.path.join(os.path.abspath(os.path.join(HERE, '..', '..')), '修改V3')
OUT = os.path.join(HERE, '结果_20dB')
S = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))

# 验证集（校准用）与测试集（评估用）
muV = S['muVa'].ravel() + 5; ttV = S['trueVa'].ravel() + 5; sgV = S['sigVa'].ravel()
muT = S['muTe'].ravel() + 5; ttT = S['trueTe'].ravel() + 5; sgT = S['sigTe'].ravel()
print(f'验证集 {len(muV)} 帧, 测试集 {len(muT)} 帧')
print(f'σ: 验证 [中位 {np.median(sgV):.3f}] 测试 [中位 {np.median(sgT):.3f}]')

# 非一致性得分：s = mu - t （>0 表示预测乐观）
sV = muV - ttV

alphas = [0.70, 0.80, 0.85, 0.90, 0.95, 0.98]
rows = []
for a in alphas:
    # (a) 全局共形裕量
    m_glob = float(np.quantile(sV, a))
    # (b) σ 归一化共形裕量（Mondrian 形式）
    q_norm = float(np.quantile(sV/sgV, a))
    for tag, gam, mval in (('global', muT - m_glob, m_glob),
                           ('sigma', muT - q_norm*sgT, q_norm)):
        cov = 100*np.mean(ttT >= gam)          # 实测覆盖率
        v = R.closure_v4(gam, ttT)[0]
        rows.append([a, tag, mval, cov, 100*(v == 0).mean(), v.mean()])
df = pd.DataFrame(rows, columns=['alpha', 'mode', 'margin_dB', 'coverPct', 'failPct', 'goodput'])
piv = df.pivot(index='alpha', columns='mode', values=['coverPct', 'failPct', 'goodput'])
print('\n=== 共形校准结果 ===')
print(f"{'目标覆盖':>8s}{'全局裕量':>9s}{'全局实测':>9s}{'全局失败':>9s}{'全局吞吐':>9s}"
      f"{'σ裕量':>9s}{'σ实测':>8s}{'σ失败':>8s}{'σ吞吐':>8s}{'σ增益':>8s}")
for a in alphas:
    g = df[(df.alpha == a) & (df['mode'] == 'global')].iloc[0]
    s = df[(df.alpha == a) & (df['mode'] == 'sigma')].iloc[0]
    print(f'{a*100:7.0f}%{g.margin_dB:9.3f}{g.coverPct:8.1f}%{g.failPct:8.1f}%{g.goodput:9.3f}'
          f'{s.margin_dB:9.3f}{s.coverPct:7.1f}%{s.failPct:7.1f}%{s.goodput:8.3f}{100*(s.goodput/g.goodput-1):7.2f}%')
df.to_csv(os.path.join(OUT, 'Table_conformal.csv'), index=False, encoding='utf-8-sig')

# 作图：吞吐 vs 实测失败率
plt.rcParams.update({'font.family': 'Arial', 'font.size': 8.4, 'axes.labelsize': 9.2,
                     'axes.titlesize': 9.2, 'xtick.labelsize': 8, 'ytick.labelsize': 8.2,
                     'legend.fontsize': 7, 'axes.linewidth': 0.9,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 350, 'pdf.fonttype': 42})
fig, ax = plt.subplots(figsize=(4.6, 3.5))
g = df[df['mode'] == 'global']; s = df[df['mode'] == 'sigma']
ax.plot(g.failPct, g.goodput, 's--', color='#2E5E9E', lw=1.6, ms=5, label='global conformal margin')
ax.plot(s.failPct, s.goodput, 'o-', color='#C0392B', lw=1.6, ms=5, label=r'$\sigma$-normalized conformal margin')
for i, a in enumerate(alphas):
    ax.annotate('%.0f%%' % (a*100), (s.failPct.iloc[i], s.goodput.iloc[i]),
                textcoords='offset points', xytext=(4, 6), fontsize=6.2, color='#C0392B')
ax.set_xlabel('Frame failure rate (%)'); ax.set_ylabel('Goodput (bit/sym)')
ax.set_title('Conformal-calibrated back-off: global vs $\\sigma$-normalized')
ax.legend(frameon=True, edgecolor='0.65', framealpha=0.95, loc='lower left')
ax.grid(True, color='0.93', lw=0.5); ax.set_axisbelow(True)
for sp in ax.spines.values():
    sp.set_visible(True); sp.set_linewidth(0.9)
fig.tight_layout()
F = os.path.join(OUT, 'figs', 'Fig_conformal.png')
fig.savefig(F, bbox_inches='tight', facecolor='white')
fig.savefig(F.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('\nsaved', F)
