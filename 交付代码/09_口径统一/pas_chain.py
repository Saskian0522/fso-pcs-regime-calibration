# -*- coding: utf-8 -*-
"""PAS 全匹配链路（16-QAM）：CCDM + LDPC + 成形映射 + BICM-LLR + 译码 + DM 逆。

比特记账（N=1008, n=252, H=3, r=3/4, R=2）：
  系统位 K=756 = 504 DM 输出 + 252 系统符号位
  校验位 252  -> 占满剩余 252 个符号位
  每符号 4 位：[aI, aQ, sI, sQ]  a 来自 DM，sI 系统，sQ 校验
对照（均匀 16-QAM，同 R=2）：r=1/2，K=504，四类位都用标准 Gray。
"""
import numpy as np
from math import comb
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pas_ccdm import mb_pdf, best_composition, comb_total, ccdm_encode, ccdm_decode, seq_count
from pas_ldpc import gallager, systematic, encode as ldpc_encode, bp


def qam16_bits(y, nv):
    """16-QAM max-log LLR，返回 (n,4) 的 LLR 矩阵，列序 [aI, aQ, sI, sQ]。
    映射：bit a 选择幅度（0→1, 1→3），bit s 选择符号（0→+, 1→-）。"""
    # 按均匀电平集归一化（fixed-level-set；成形后平均功率随熵降低）
    a_lev = np.array([1.0, 3.0]) / np.sqrt(10.0)
    s_lev = np.array([1.0, -1.0])
    pts = []
    idx = []
    for aI in (0, 1):
        for aQ in (0, 1):
            for sI in (0, 1):
                for sQ in (0, 1):
                    re = s_lev[sI] * a_lev[aI]
                    im = s_lev[sQ] * a_lev[aQ]
                    pts.append(re + 1j * im)
                    idx.append([aI, aQ, sI, sQ])
    pts = np.array(pts); idx = np.array(idx)          # 16×4
    d2 = np.abs(y[:, None] - pts[None, :]) ** 2       # n×16
    llr = np.zeros((len(y), 4))
    for k in range(4):
        m0 = np.where(idx[:, k] == 0, d2, np.inf).min(axis=1)
        m1 = np.where(idx[:, k] == 1, d2, np.inf).min(axis=1)
        llr[:, k] = (m1 - m0) / nv                    # >0 表示 bit 0 更可能
    return llr


def build_dm(n_ax, K_lev, H_ax, seed=0):
    a, p, nu = mb_pdf(K_lev, H_ax)
    nvec = best_composition(n_ax, p)
    T = comb_total(nvec)
    b = int(T).bit_length() - 1
    return nvec, b, T


def one_frame_pas(t_snr, rng, n_ax=252, H=3.0, K_lev=2, levels='shaped', dv=3, dc=12):
    """跑一帧（一个码字），返回是否成功。

    shaped：系统位 = [DM 输出 2n] + [系统符号位 n(H-2)]，共 nH；
            校验位 n(4-H) 填入剩余符号位。信息量 = n(H-2)/... 见文中记账。
    uniform：系统位 = N/2，标准 Gray。
    """
    m, N = 4, 4 * n_ax
    if levels == 'shaped':
        H_ax = (H - 2) / 2
        nvec, b, T = build_dm(n_ax, K_lev, H_ax)
    else:
        pass
    Hp, A, Binv, perm, kk = systematic(gallager(N, dv, dc))
    K = kk                                  # 用码的实际维度（Gallager 构造有秩亏，K 略偏离 N*r）
    if levels == 'shaped':
        n_sign_sys = K - 2 * n_ax

    if levels == 'shaped':
        u = rng.integers(0, 2, 2 * b)          # DM 输入（每轴 b 位）
        iI = int(''.join(map(str, u[:b])), 2)
        iQ = int(''.join(map(str, u[b:])), 2)
        aI = ccdm_encode(iI, nvec)
        aQ = ccdm_encode(iQ, nvec)
        sgn = rng.integers(0, 2, n_sign_sys)
        sysbits = np.concatenate([aI, aQ, sgn]).astype(np.int8)
    else:
        sysbits = rng.integers(0, 2, K).astype(np.int8)
        iI = iQ = None
    cw = ldpc_encode(sysbits, A, Binv)

    if levels == 'shaped':
        aI_b, aQ_b = cw[0:n_ax], cw[n_ax:2 * n_ax]
        sign_slots = np.concatenate([cw[2 * n_ax:K], cw[K:N]])  # 系统符号位 + 校验位
        sI_b, sQ_b = sign_slots[:n_ax], sign_slots[n_ax:]
    else:
        aI_b, aQ_b = cw[0:n_ax], cw[n_ax:2 * n_ax]
        sI_b, sQ_b = cw[2 * n_ax:3 * n_ax], cw[3 * n_ax:4 * n_ax]
    a_lev = np.array([1.0, 3.0]) / np.sqrt(10.0)   # 归一化到单位平均功率
    s_lev = np.array([1.0, -1.0])
    x = s_lev[sI_b] * a_lev[aI_b] + 1j * (s_lev[sQ_b] * a_lev[aQ_b])

    Es = float(np.mean(np.abs(x) ** 2))          # 实际平均符号功率（成形后会 <1）
    nv = Es * 10 ** (-t_snr / 10)               # 以实际 Es 折算噪声，解调栅格保持不变
    y = x + np.sqrt(nv / 2) * (rng.standard_normal(len(x)) + 1j * rng.standard_normal(len(x)))

    L = qam16_bits(y, nv)
    hat = bp(np.concatenate([L[:, 0], L[:, 1], L[:, 2], L[:, 3]]), Hp)
    if not np.array_equal(hat, cw):
        return False
    if levels == 'shaped':
        return int(np.array_equal(hat[:K], sysbits))
    return True


if __name__ == '__main__':
    rng = np.random.default_rng(0)
    print('== 16-QAM, R=2 bit/sym ==')
    for tag in ('shaped', 'uniform'):
        for snr in (5, 6, 7, 8, 9, 10):
            ok = sum(one_frame_pas(snr, rng, levels=tag) for _ in range(8))
            print(f'  {tag:7s} Es/N0={snr:2d} dB  FER={1-ok/8:.2f}')
