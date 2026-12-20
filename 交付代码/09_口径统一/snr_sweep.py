# -*- coding: utf-8 -*-
"""标称 SNR 扫描（15/20/25/30 dB）+ Cn²/Rytov 对应表。"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
S4 = R.loadmat(os.path.join(ROOT, '修改V3', 'data', 'v3_sigma_step4.mat'))
t0 = S4['trueTe'].ravel()
mu0 = S4['muTe'].ravel()
sg = S4['sigTe'].ravel()
pe0 = S4['persTe'].ravel()
lid = S4['lidTe'].ravel().astype(int)
LEVELS = ['weak', 'moderate', 'strong', 'very_strong']

rows = []
for nom in (15, 20, 25, 30):
    sh = nom - 15.0
    t, mu, pe = t0 + sh, mu0 + sh, pe0 + sh
    g = {'Fixed': np.full_like(t, 8.0 + sh), 'Persistence': pe - R.MARGIN,
         'GRU': mu - R.MARGIN, 'GRU-BO': mu - R.MARGIN - R.KDEF * sg, 'Genie': t}
    nets = {}
    for k, v in g.items():
        nets[k] = R.closure_v4(v, t)[0]
    for L in range(1, 5):
        s = lid == L
        rows.append([nom, LEVELS[L - 1]] + [nets[k][s].mean() for k in
                    ['Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie']])
    rows.append([nom, 'overall'] + [nets[k].mean() for k in
                ['Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie']])

d = pd.DataFrame(rows, columns=['nominal', 'level', 'Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie'])
d['eff'] = 100 * d['GRU-BO'] / d['Genie']
d['gain_vs_fixed'] = 100 * (d['GRU-BO'] / d['Fixed'] - 1)
d['gain_vs_point'] = 100 * (d['GRU-BO'] / d['GRU'] - 1)
out = os.path.join(HERE, '结果_V4_30dB', 'Table_snr_sweep.csv')
d.to_csv(out, index=False, encoding='utf-8-sig')
print(d[d.level == 'overall'][['nominal', 'Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie', 'eff', 'gain_vs_fixed']].round(3).to_string(index=False))

# ---------- Cn² 对应表 ----------
lam = 1550e-9
k = 2 * np.pi / lam
print('\n=== r0 -> Cn²（平面波，常数 Cn²，路径 L）===')
for L in (500, 1000):
    print(f'-- L = {L} m --')
    for r0mm in (20, 5, 2, 1):
        r0 = r0mm / 1000
        cn2 = r0 ** (-5 / 3) / (0.423 * k ** 2 * L)
        ry = 1.23 * cn2 * k ** (7 / 6) * L ** (11 / 6)
        print(f'  r0={r0mm:>2} mm  Cn2={cn2:.2e} m^-2/3   sigma_R^2={ry:.2f}')
