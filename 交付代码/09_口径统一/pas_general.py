# -*- coding: utf-8 -*-
"""通用 PAS 判据验证（变体 B，同码扫熵）：16/64/256-QAM 统一框架。

协议：码 N=1008 固定；对每个 (M, H) 构造 (K_lev, 幅度位, 符号位) 的记账，
成形映射 + BICM-LLR + BP + DM 逆；横轴用 BMC-MC 表的 MI。
判据检验：门限处 MI 与净速率 R 之差应为与 H 无关的常数（码决定，成形无关）。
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
from pas_ccdm import mb_pdf, best_composition, comb_total, ccdm_encode
from pas_ldpc import gallager, systematic, encode as lenc, bp
import rerun_v4 as R

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
V3 = os.path.join(ROOT, '修改V3')
OUT = os.path.join(HERE, '结果_PAS')
os.makedirs(OUT, exist_ok=True)
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']
N = 1008


def mi_row(M, Hq):
    sel = CFG.M.values == M
    hs = CFG.H_target.values[sel]; idx = np.where(sel)[0]
    o = np.argsort(hs); hs = hs[o]; idx = idx[o]
    if Hq <= hs[0]:
        return MI[idx[0]]
    if Hq >= hs[-1]:
        return MI[idx[-1]]
    j = np.searchsorted(hs, Hq)
    w = (Hq - hs[j - 1]) / (hs[j] - hs[j - 1])
    return (1 - w) * MI[idx[j - 1]] + w * MI[idx[j]]


def qam_llr(y, m, nv):
    ab = m // 2 - 1
    Kl = 2 ** ab
    a = (2 * np.arange(Kl) + 1.0); a = a / np.sqrt(np.mean(2 * a ** 2))
    pts, bits = [], []
    for aI in range(Kl):
        for aQ in range(Kl):
            for sI in (0, 1):
                for sQ in (0, 1):
                    pts.append((1 - 2 * sI) * a[aI] + 1j * (1 - 2 * sQ) * a[aQ])
                    bits.append([(aI >> k) & 1 for k in range(ab - 1, -1, -1)] +
                                [(aQ >> k) & 1 for k in range(ab - 1, -1, -1)] + [sI, sQ])
    pts = np.array(pts); bits = np.array(bits)
    d2 = np.abs(y[:, None] - pts[None, :]) ** 2
    L = np.zeros((len(y), m))
    for k in range(m):
        L[:, k] = (np.where(bits[:, k] == 1, d2, np.inf).min(1) -
                   np.where(bits[:, k] == 0, d2, np.inf).min(1)) / nv
    return L


CACHE = {}


def code_for(dv, dc):
    key = (dv, dc)
    if key not in CACHE:
        CACHE[key] = systematic(gallager(N, dv, dc))
    return CACHE[key]


def one_frame(M, H, t_snr, rng, dv=3, dc=18):
    m = int(np.log2(M)); ab = m // 2 - 1; Kl = 2 ** ab
    n = N // m
    Hp, A, Binv, perm, K = code_for(dv, dc)
    n_amp_pos = (m - 2) * n
    n_sign_sys = K - n_amp_pos
    assert n_sign_sys >= 0, (M, K, n_amp_pos)
    H_A = (H - n_sign_sys / n) / 2
    if not (0 < H_A < ab):
        return None
    a, p, nu = mb_pdf(Kl, H_A)
    nvec = best_composition(n, p)
    T = comb_total(nvec); b = int(T).bit_length() - 1
    lab = []
    for _ in range(2):
        u = rng.integers(0, 2, b)
        lab.append(ccdm_encode(int(''.join(map(str, u)), 2), nvec))
    labI, labQ = lab
    aIbits = np.stack([(labI >> k) & 1 for k in range(ab - 1, -1, -1)], 1).ravel()
    aQbits = np.stack([(labQ >> k) & 1 for k in range(ab - 1, -1, -1)], 1).ravel()
    sgn = rng.integers(0, 2, n_sign_sys)
    sysbits = np.concatenate([aIbits, aQbits, sgn]).astype(np.int8)
    cw = lenc(sysbits, A, Binv)
    slots = np.concatenate([cw[n_amp_pos:K], cw[K:N]])
    sI, sQ = slots[:n], slots[n:]
    a = (2 * np.arange(Kl) + 1.0); a = a / np.sqrt(np.mean(2 * a ** 2))
    x = (1 - 2 * sI) * a[labI] + 1j * ((1 - 2 * sQ) * a[labQ])
    Es = float(np.mean(np.abs(x) ** 2))
    nv = Es * 10 ** (-t_snr / 10)
    y = x + np.sqrt(nv / 2) * (rng.standard_normal(n) + 1j * rng.standard_normal(n))
    L = qam_llr(y, m, nv)
    parts = [np.stack([L[:, i] for i in range(k * ab, (k + 1) * ab)], 1).ravel() for k in (0, 1)]
    llr = np.concatenate(parts + [L[:, m - 2], L[:, m - 1]])
    return bool(np.array_equal(bp(llr, Hp), cw))


if __name__ == '__main__':
    CASES = [
        (64, 3.5, 3, 12, [12.0, 12.5, 13.0, 13.5]),
        (64, 4.0, 3, 12, [14.0, 14.5, 15.0, 15.5]),
        (256, 5.0, 3, 18, [15, 16, 17, 18]),
        (256, 6.0, 3, 18, [18, 19, 20, 21]),
        (256, 6.5, 3, 18, [21, 22, 23, 24]),
    ]
    NFR = 16
    rows = []
    for M, H, dv, dc, snrs in CASES:
        rng = np.random.default_rng(hash((M, H)) % 2 ** 31)
        for snr in snrs:
            res = [one_frame(M, H, snr, rng, dv, dc) for _ in range(NFR)]
            ok = sum(1 for x in res if x)
            fer = 1 - ok / NFR
            mi = float(np.interp(snr, Sg, mi_row(M, H)))
            _, _, _, _, _K = code_for(dv, dc)
            Rnet = H - (1 - _K / N) * np.log2(M)
            rows.append([M, np.log2(M), H, Rnet, snr, fer, mi, mi - Rnet])
            print(f'  {M:3d}QAM H={H:4.1f} R={Rnet:4.2f} {snr:5.1f}dB FER={fer:.2f} MI={mi:4.2f} MI-R={mi-Rnet:5.2f}')

    dd = pd.DataFrame(rows, columns=['M', 'm', 'H', 'R', 'snr', 'FER', 'MI', 'gap'])
    dd.to_csv(os.path.join(OUT, 'pas_variantB_final.csv'), index=False, encoding='utf-8-sig')

    plt.rcParams.update({'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 9,
                         'axes.titlesize': 9.5, 'xtick.labelsize': 7.5, 'ytick.labelsize': 8,
                         'legend.fontsize': 6.6, 'axes.linewidth': 0.8,
                         'xtick.direction': 'in', 'ytick.direction': 'in',
                         'savefig.dpi': 300, 'pdf.fonttype': 42})
    cols = {16: '#4DAF4A', 64: '#E18727', 256: '#C0392B'}
    mk = {16: 'o', 64: 's', 256: '^'}
    fig, ax = plt.subplots(figsize=(4.6, 3.2))
    for (M, H), d in dd.groupby(['M', 'H']):
        ax.semilogy(d.MI, d.FER.clip(1e-3), '-' + mk[M], ms=4, lw=1.4, color=cols[M],
                    alpha=0.55 + 0.15 * (H % 2), label=f'{M}-QAM, H={H:.1f}')
    ax.set_xlabel('Mutual information at the true SNR (bit/sym)')
    ax.set_ylabel('FER')
    ax.set_title('Same code, varying shaping: threshold vs MI')
    ax.grid(True, which='both', color='0.9', lw=0.5); ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(True); s.set_linewidth(0.8)
    ax.legend(frameon=False, ncol=1, fontsize=6.2, loc='lower left')
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(OUT, f'FigPAS_final.{ext}'), bbox_inches='tight', facecolor='white')
    print('saved FigPAS_final')
