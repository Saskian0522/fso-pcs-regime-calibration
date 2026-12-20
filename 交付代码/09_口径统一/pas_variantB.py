# -*- coding: utf-8 -*-
"""PAS 变体 B（速率匹配）：固定码 + 64-QAM + 扫熵 H，检验 MI 坐标重合。

比特记账（N=1008, m=6, n=168, (3,12) 码 → K≈758）：
  每符号 6 位 = [aI(2), aQ(2), sI(1), sQ(1)]
  幅度位 4n=672 由 DM 给出；符号位 2n=336 = 86 系统 + 250 校验
  符号熵 H = 2*H_A + 86/168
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
from pas_ccdm import mb_pdf, best_composition, comb_total, ccdm_encode, ccdm_decode
from pas_ldpc import gallager, systematic, encode as lenc, bp
import rerun_v4 as R

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
V3 = os.path.join(ROOT, '修改V3')
OUT = os.path.join(HERE, '结果_PAS')
os.makedirs(OUT, exist_ok=True)
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']

M, mm = 64, 6
K_LEV = 4
a_raw = np.array([1., 3., 5., 7.])
a_lev = a_raw / np.sqrt(np.mean(2 * a_raw ** 2))
N = 1008
n = N // mm
dv, dc = 3, 12


def qam_llr(y, nv):
    """64-QAM max-log LLR，列序 [aI0,aI1,aQ0,aQ1,sI,sQ]（正=0）。"""
    pts, bits = [], []
    for aI in range(K_LEV):
        for aQ in range(K_LEV):
            for sI in (0, 1):
                for sQ in (0, 1):
                    re = (1 - 2 * sI) * a_lev[aI]
                    im = (1 - 2 * sQ) * a_lev[aQ]
                    pts.append(re + 1j * im)
                    bits.append([(aI >> 1) & 1, aI & 1, (aQ >> 1) & 1, aQ & 1, sI, sQ])
    pts = np.array(pts); bits = np.array(bits)
    d2 = np.abs(y[:, None] - pts[None, :]) ** 2
    L = np.zeros((len(y), mm))
    for k in range(mm):
        m0 = np.where(bits[:, k] == 0, d2, np.inf).min(1)
        m1 = np.where(bits[:, k] == 1, d2, np.inf).min(1)
        L[:, k] = (m1 - m0) / nv
    return L


def mi_row(Hq):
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


Hp, A, Binv, perm, K = systematic(gallager(N, dv, dc))
n_amp = 2 * K_LEV * n // 2          # 每轴幅度位数 = 2n
n_amp = 2 * n                        # 每轴 2 位 × n
n_sign_sys = K - 4 * n
print(f'K={K}, n={n}, 幅度位={4*n}, 系统符号位={n_sign_sys}, 校验位={N-K}')


def one_frame(t_snr, H, rng):
    H_A = (H - n_sign_sys / n) / 2
    assert 0 < H_A < 2, H_A
    a, p, nu = mb_pdf(K_LEV, H_A)
    nvec = best_composition(n, p)
    T = comb_total(nvec); b = int(T).bit_length() - 1
    uI = rng.integers(0, 2, b); uQ = rng.integers(0, 2, b)
    iI = int(''.join(map(str, uI)), 2); iQ = int(''.join(map(str, uQ)), 2)
    labI = ccdm_encode(iI, nvec)          # 0..3 的标签序列（长度 n）
    labQ = ccdm_encode(iQ, nvec)
    # 幅度位：每轴 2 位
    aIbits = np.stack([(labI >> 1) & 1, labI & 1], 1).ravel()
    aQbits = np.stack([(labQ >> 1) & 1, labQ & 1], 1).ravel()
    sgn = rng.integers(0, 2, n_sign_sys)
    sysbits = np.concatenate([aIbits, aQbits, sgn]).astype(np.int8)
    cw = lenc(sysbits, A, Binv)
    slots = np.concatenate([cw[4 * n:K], cw[K:N]])
    sI_b, sQ_b = slots[:n], slots[n:]
    re = (1 - 2 * sI_b) * a_lev[labI]
    im = (1 - 2 * sQ_b) * a_lev[labQ]
    x = re + 1j * im
    Es = float(np.mean(np.abs(x) ** 2))
    nv = Es * 10 ** (-t_snr / 10)
    y = x + np.sqrt(nv / 2) * (rng.standard_normal(n) + 1j * rng.standard_normal(n))
    L = qam_llr(y, nv)
    # 与发端比特顺序一致：每轴两位按符号交错，再 sI、sQ 两块
    ampI = np.stack([L[:, 0], L[:, 1]], 1).ravel()
    ampQ = np.stack([L[:, 2], L[:, 3]], 1).ravel()
    llr = np.concatenate([ampI, ampQ, L[:, 4], L[:, 5]])
    hat = bp(llr, Hp)
    return bool(np.array_equal(hat, cw)), Es


HS = [3.5, 4.0, 4.5]
SNRS = [9, 10, 11, 12, 13, 14, 15]
NFR = 12
rows = []
for H in HS:
    rng = np.random.default_rng(21)
    for snr in SNRS:
        ok = sum(one_frame(snr, H, rng)[0] for _ in range(NFR))
        fer = 1 - ok / NFR
        mi = float(np.interp(snr, Sg, mi_row(H)))
        rows.append([H, snr, fer, mi])
        print(f'  H={H:.2f}  {snr:2d} dB  FER={fer:.2f}  MI={mi:.2f}')

dd = pd.DataFrame(rows, columns=['H', 'snr', 'FER', 'MI'])
dd.to_csv(os.path.join(OUT, 'pas_variantB.csv'), index=False, encoding='utf-8-sig')

plt.rcParams.update({'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 9,
                     'axes.titlesize': 9.5, 'xtick.labelsize': 7.5, 'ytick.labelsize': 8,
                     'legend.fontsize': 7, 'axes.linewidth': 0.8,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 300, 'pdf.fonttype': 42})
cols = {3.5: '#4DAF4A', 4.0: '#E18727', 4.5: '#C0392B'}
mk = {3.5: 'o', 4.0: 's', 4.5: '^'}
fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.0))
for ax, xcol, xlab, ttl in ((axes[0], 'snr', 'Es/N0 (dB)', '(a) Same code, varying H'),
                            (axes[1], 'MI', 'Mutual information (bit/sym)', '(b) FER vs MI')):
    for H in HS:
        d = dd[dd.H == H]
        ax.semilogy(d[xcol], d.FER.clip(1e-3), '-' + mk[H], ms=4, lw=1.5,
                    color=cols[H], label=f'H = {H:.1f}')
    ax.set_xlabel(xlab); ax.set_ylabel('FER')
    ax.set_title(ttl)
    ax.grid(True, which='both', color='0.9', lw=0.5); ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(True); s.set_linewidth(0.8)
axes[0].legend(frameon=False, fontsize=6.8)
fig.tight_layout(w_pad=2.0)
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(OUT, f'FigPAS_variantB.{ext}'), bbox_inches='tight', facecolor='white')
print('saved FigPAS_variantB')
