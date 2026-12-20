# -*- coding: utf-8 -*-
"""图12 加密采样：每配置 11 个 SNR 点 × 80 帧，输出平滑瀑布曲线。
沿用 pas_general.py 的 PAS 链路，只改采样密度。
"""
import os
import sys
import time
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pas_general as PG

OUT = os.path.join(HERE, '结果_PAS')
os.makedirs(OUT, exist_ok=True)

CASES = [
    (64, 3.5, 3, 12, np.arange(11.5, 15.01, 0.25)),
    (64, 4.0, 3, 12, np.arange(13.5, 17.01, 0.30)),
    (256, 5.0, 3, 18, np.arange(14.5, 19.61, 0.40)),
    (256, 6.0, 3, 18, np.arange(17.5, 23.01, 0.46)),
    (256, 6.5, 3, 18, np.arange(20.5, 26.01, 0.46)),
]
NFR = 80
G = PG.G
Sg = G['Sg_coarse'].ravel()

rows = []
t0 = time.time()
for M, H, dv, dc, snrs in CASES:
    rng = np.random.default_rng(int((M * 10 + H * 7) * 1000) % (2 ** 31))
    for snr in snrs:
        ok = 0
        for _ in range(NFR):
            if PG.one_frame(M, H, float(snr), rng, dv, dc):
                ok += 1
        fer = 1 - ok / NFR
        mi = float(np.interp(snr, Sg, PG.mi_row(M, H)))
        _, _, _, _, _K = PG.code_for(dv, dc)
        Rnet = H - (1 - _K / PG.N) * np.log2(M)
        rows.append([M, np.log2(M), H, Rnet, float(snr), fer, mi, mi - Rnet])
        el = time.time() - t0
        print(f'  {M:3d}QAM H={H:4.1f} {snr:5.2f}dB FER={fer:.3f} MI-R={mi-Rnet:5.3f}  [{el:6.0f}s]', flush=True)

dd = pd.DataFrame(rows, columns=['M', 'm', 'H', 'R', 'snr', 'FER', 'MI', 'gap'])
dd.to_csv(os.path.join(OUT, 'pas_dense2.csv'), index=False, encoding='utf-8-sig')
print('saved pas_dense2.csv  共', len(dd), '点')
