# -*- coding: utf-8 -*-
"""补跑 16-QAM 的 PAS 门限（H=2.5 与 3.5），自动定位到 MI-R≈1.3 处扫描。"""
import os
import sys
import time
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pas_general as PG

OUT = os.path.join(HERE, '结果_PAS')
Sg = PG.G['Sg_coarse'].ravel()
CASES = [(16, 2.5, 3, 12), (16, 3.5, 3, 12)]
TARGET_GAP, NFR, NPTS, SPAN = 1.30, 80, 11, 1.2

rows = []
t0 = time.time()
for M, H, dv, dc in CASES:
    _, _, _, _, K = PG.code_for(dv, dc)
    Rnet = H - (1 - K / PG.N) * np.log2(M)
    mi_row = PG.mi_row(M, H)
    grid = np.arange(0, 30.001, 0.02)
    miv = np.interp(grid, Sg, mi_row)
    idx = int(np.argmin(np.abs(miv - Rnet - TARGET_GAP)))
    snr0 = float(grid[idx])
    snrs = np.round(np.linspace(snr0 - SPAN, snr0 + SPAN, NPTS), 2)
    print(f'{M}QAM H={H}: Rnet={Rnet:.3f}, 起始 SNR={snr0:.2f} dB', flush=True)
    rng = np.random.default_rng(int((M * 100 + H * 13)) % (2 ** 31))
    for snr in snrs:
        ok = sum(1 for _ in range(NFR) if PG.one_frame(M, H, float(snr), rng, dv, dc))
        fer = 1 - ok / NFR
        mi = float(np.interp(snr, Sg, mi_row))
        rows.append([M, np.log2(M), H, Rnet, float(snr), fer, mi, mi - Rnet])
        print(f'  {M:3d}QAM H={H:.1f} {snr:5.2f}dB FER={fer:.3f} MI-R={mi-Rnet:5.3f} [{time.time()-t0:5.0f}s]', flush=True)

dd = pd.DataFrame(rows, columns=['M', 'm', 'H', 'R', 'snr', 'FER', 'MI', 'gap'])
dd.to_csv(os.path.join(OUT, 'pas_dense_16qam.csv'), index=False, encoding='utf-8-sig')
print('saved pas_dense_16qam.csv 共', len(dd), '点')
