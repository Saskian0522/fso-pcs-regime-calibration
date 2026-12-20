# -*- coding: utf-8 -*-
"""PAS 三步实验：① 加密采样 ② 第二个码率 ③ 画在 MI 坐标上。
判决：若成形与均匀的 FER 曲线在 MI 坐标下重合，则论文判据 MI>=R 对成形星座成立。
"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pas_chain import one_frame_pas
import rerun_v4 as R

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
V3 = os.path.join(ROOT, '修改V3')
OUT = os.path.join(HERE, '结果_PAS')
os.makedirs(OUT, exist_ok=True)
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']


def mi_row(M, Hq):
    """表里 (M,H) 的互信息行；Hq 不在网格上时按熵插值。"""
    sel = (CFG.M.values == M)
    hs = CFG.H_target.values[sel]
    idx = np.where(sel)[0]
    order = np.argsort(hs)
    hs = hs[order]; idx = idx[order]
    if Hq <= hs[0]:
        return MI[idx[0]]
    if Hq >= hs[-1]:
        return MI[idx[-1]]
    j = np.searchsorted(hs, Hq)
    w = (Hq - hs[j - 1]) / (hs[j] - hs[j - 1])
    return (1 - w) * MI[idx[j - 1]] + w * MI[idx[j]]


def mi_at(M, Hq, snr):
    return float(np.interp(snr, Sg, mi_row(M, Hq)))


ARMS = [
    dict(tag='shaped r=3/4 (H=3.0)', kind='shaped', H=3.0, dv=3, dc=12, Rnet=2.0),
    dict(tag='uniform r=1/2',        kind='uniform', H=4.0, dv=3, dc=6,  Rnet=2.0),
    dict(tag='shaped r=2/3 (H=2.67)', kind='shaped', H=2.6667, dv=3, dc=9, Rnet=1.333),
    dict(tag='uniform r=1/3',        kind='uniform', H=4.0, dv=2, dc=3,  Rnet=1.333),
]

SNRS = {2.0: [5, 5.5, 6, 6.5, 7, 7.5, 8], 1.333: [2, 2.5, 3, 3.5, 4, 4.5, 5]}
NFR = 20
rows = []
for arm in ARMS:
    rng = np.random.default_rng(11)
    for snr in SNRS[arm['Rnet']]:
        ok = sum(one_frame_pas(snr, rng, H=arm['H'], levels=arm['kind'],
                               dv=arm['dv'], dc=arm['dc']) for _ in range(NFR))
        fer = 1 - ok / NFR
        rows.append([arm['tag'], arm['kind'], arm['Rnet'], snr, fer,
                     mi_at(16, arm['H'], snr)])
        print(f"  {arm['tag']:22s} {snr:5.1f} dB  FER={fer:.2f}  MI={mi_at(16, arm['H'], snr):.2f}")

dd = pd.DataFrame(rows, columns=['arm', 'kind', 'Rnet', 'snr_dB', 'FER', 'MI'])
dd.to_csv(os.path.join(OUT, 'pas_sweep.csv'), index=False, encoding='utf-8-sig')

plt.rcParams.update({'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 9,
                     'axes.titlesize': 9.5, 'xtick.labelsize': 7.5, 'ytick.labelsize': 8,
                     'legend.fontsize': 7, 'axes.linewidth': 0.8,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 300, 'pdf.fonttype': 42})
C = {'shaped r=3/4 (H=3.0)': '#C0392B', 'uniform r=1/2': '#2E5FA3',
     'shaped r=2/3 (H=2.67)': '#E18727', 'uniform r=1/3': '#4DAF4A'}

fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.0))
for ax, xcol, xlab, ttl in ((axes[0], 'snr_dB', 'Es/N0 (dB)', '(a) FER vs SNR'),
                            (axes[1], 'MI', 'Mutual information (bit/sym)', '(b) FER vs MI')):
    for arm in ARMS:
        d = dd[dd.arm == arm['tag']]
        ls = '-' if arm['kind'] == 'shaped' else '--'
        ax.semilogy(d[xcol], d.FER.clip(1e-3), ls, marker='os^d'[ARMS.index(arm)],
                    ms=4, lw=1.5, color=C[arm['tag']], label=arm['tag'])
    ax.set_xlabel(xlab); ax.set_ylabel('FER')
    ax.set_title(ttl)
    ax.grid(True, which='both', color='0.9', lw=0.5); ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(True); s.set_linewidth(0.8)
axes[0].legend(frameon=False, fontsize=6.3, loc='lower left')
fig.tight_layout(w_pad=2.0)
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(OUT, f'FigPAS_validation.{ext}'), bbox_inches='tight', facecolor='white')
print('saved FigPAS_validation')
