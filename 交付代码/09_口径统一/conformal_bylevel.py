# -*- coding: utf-8 -*-
"""分档覆盖率检验：全局共形 vs 分档（Mondrian）共形。"""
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

muV = S['muVa'].ravel() + 5; ttV = S['trueVa'].ravel() + 5
lidV = S['lidVa'].ravel().astype(int)
muT = S['muTe'].ravel() + 5; ttT = S['trueTe'].ravel() + 5
lidT = S['lidTe'].ravel().astype(int)
sV = muV - ttV
print(f'验证 {len(muV)} 帧, 测试 {len(muT)} 帧')
print('验证集分档帧数:', {k: int((lidV == k).sum()) for k in range(1, 5)})
print('测试集分档帧数:', {k: int((lidT == k).sum()) for k in range(1, 5)})

NAMES = {1: 'weak', 2: 'moderate', 3: 'strong', 4: 'v.strong'}
alphas = [0.80, 0.85, 0.90, 0.95]
rows = []
for a in alphas:
    m_glob = float(np.quantile(sV, a))
    m_lv = {k: float(np.quantile(sV[lidV == k], a)) for k in range(1, 5)}
    for mode in ('global', 'per-regime'):
        gam = np.array([muT[i] - (m_glob if mode == 'global' else m_lv[lidT[i]])
                        for i in range(len(muT))])
        cov = 100*np.mean(ttT >= gam)
        v = R.closure_v4(gam, ttT)[0]
        for k in range(1, 5):
            mk = lidT == k
            ck = 100*np.mean(ttT[mk] >= gam[mk])
            rows.append([a, mode, NAMES[k], m_glob if mode == 'global' else m_lv[k],
                         ck, 100*(v[mk] == 0).mean(), v[mk].mean()])
        rows.append([a, mode, 'overall', np.nan, cov, 100*(v == 0).mean(), v.mean()])

df = pd.DataFrame(rows, columns=['alpha', 'mode', 'level', 'margin', 'coverPct', 'failPct', 'goodput'])
print('\n=== 分档覆盖率（目标 vs 实测）===')
for a in alphas:
    print(f'\n--- 目标 {a*100:.0f}% ---')
    print(f"{'档':10s}{'全局裕量/dB':>11s}{'全局覆盖':>9s}{'分档裕量':>9s}{'分档覆盖':>9s}{'分档失败':>9s}{'分档吞吐':>9s}")
    for lv in ['weak', 'moderate', 'strong', 'v.strong', 'overall']:
        g = df[(df.alpha == a) & (df['mode'] == 'global') & (df.level == lv)].iloc[0]
        s = df[(df.alpha == a) & (df['mode'] == 'per-regime') & (df.level == lv)].iloc[0]
        print(f'{lv:10s}{g.margin:11.3f}{g.coverPct:8.1f}%{s.margin:9.3f}{s.coverPct:8.1f}%'
              f'{s.failPct:8.1f}%{s.goodput:9.3f}')
df.to_csv(os.path.join(OUT, 'Table_conformal_bylevel.csv'), index=False, encoding='utf-8-sig')

print('\n=== 总体收益（分档 vs 全局）===')
for a in alphas:
    g = df[(df.alpha == a) & (df['mode'] == 'global') & (df.level == 'overall')].iloc[0]
    s = df[(df.alpha == a) & (df['mode'] == 'per-regime') & (df.level == 'overall')].iloc[0]
    print(f'  α={a*100:.0f}%  全局 {g.goodput:.4f}/{g.failPct:.1f}%  分档 {s.goodput:.4f}/{s.failPct:.1f}%  '
          f'增益 {100*(s.goodput/g.goodput-1):+.2f}%')
