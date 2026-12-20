# -*- coding: utf-8 -*-
"""PAS 第 1 步：1D CCDM（组合数索引）+ 精确比特记账。

设计：
  · 每轴幅度电平 K = 2^(m/2-1) 个（256-QAM 为 8 个：±1,±3,...,±15 归一化）；
  · 目标分布为 MB，权重 exp(-nu*a^2)，由目标熵 H_axis 反解 nu；
  · CCDM 把 n 个幅度编成 log2(T) 比特，T = n!/(n1!...nK!) 为最优组成的序列数；
  · 索引采用"按组成计数"的顺序法：第 i 步选电平 a 的概率为 n_a/n_rem。
验证：往返编解码一致；实测熵与目标熵之差 < 0.02 bit。
"""
import numpy as np
from math import lgamma, log2, comb


def mb_pdf(K, H_target, iters=60):
    """给定每轴目标熵，二分求 nu，返回幅度与概率。"""
    a_raw = 2 * np.arange(K) + 1.0
    # 按【均匀电平集】平均功率归一化（fixed-level-set）；
    # 因此 MB 成形后按概率加权的平均功率会随熵降低而低于 1。
    a = a_raw / np.sqrt(np.mean(2 * a_raw ** 2))

    def ent(nu):
        w = np.exp(-nu * a ** 2)
        p = w / w.sum()
        return -np.sum(p * np.log2(p)), p

    lo, hi = 0.0, 200.0
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        h, _ = ent(mid)
        if h > H_target:
            lo = mid
        else:
            hi = mid
    h, p = ent(0.5 * (lo + hi))
    return a, p, 0.5 * (lo + hi)


def best_composition(n, p, rng=None):
    """取最可能的组成（逐点取整后补足），并返回序列总数。"""
    ratio = n * p
    nvec = np.floor(ratio).astype(np.int64)
    rem = n - nvec.sum()
    if rem > 0:
        # 把余下的分配给小数部分最大的
        frac = ratio - nvec
        for idx in np.argsort(-frac)[:rem]:
            nvec[idx] += 1
    return nvec


def seq_count(nvec):
    n = int(nvec.sum())
    logT = lgamma(n + 1) - sum(lgamma(int(x) + 1) for x in nvec)
    return logT


def ccdm_encode(index, nvec):
    """index -> 幅度电平下标序列（长度 n）。"""
    nvec = nvec.astype(object).copy()
    n = int(nvec.sum())
    # 从大整数索引出发，逐位拆块（用相对比例，避免构造巨大 T）
    out = np.zeros(n, dtype=int)
    # 用浮点 log 计数做比例；索引用 Python int 精确
    T = comb_total(nvec)
    I = int(index)
    for i in range(n):
        # 当前总序列数 T；选 a 的块大小 w = T * nvec[a] // n
        for a in range(len(nvec)):
            if nvec[a] == 0:
                continue
            w = T * int(nvec[a]) // n
            if I < w:
                out[i] = a
                nvec[a] -= 1
                n -= 1
                T = w
                break
            I -= w
        else:
            raise RuntimeError('索引越界')
    return out


def comb_total(nvec):
    """精确计算多项系数（Python 大整数）。"""
    n = int(nvec.sum())
    T = 1
    for x in nvec:
        T *= comb(n, int(x))
        n -= int(x)
    return T


def ccdm_decode(seq, nvec):
    """幅度序号 -> 索引（encode 的逆）。"""
    nvec = nvec.astype(object).copy()
    n = int(nvec.sum())
    T = comb_total(nvec)
    I = 0
    for a in seq:
        for b in range(len(nvec)):
            if nvec[b] == 0:
                continue
            w = T * int(nvec[b]) // n
            if b == a:
                nvec[a] -= 1
                n -= 1
                T = w
                break
            I += w
    return I


if __name__ == '__main__':
    for K, Hax in ((2, 0.85), (4, 1.6), (8, 2.35)):
        a, p, nu = mb_pdf(K, Hax)
        for n in (200, 1000, 2000):
            nvec = best_composition(n, p)
            logT = seq_count(nvec)
            rate = logT / np.log(2) / n
            rng = np.random.default_rng(1)
            T = comb_total(nvec)
            idx = int(rng.integers(0, min(T, 1 << 62)))
            seq = ccdm_encode(idx, nvec)
            back = ccdm_decode(seq, nvec)
            emp = np.bincount(seq, minlength=K) / n
            print(f'K={K} H_target={Hax:.2f} n={n:4d} | nu={nu:.3f} | CCDM 速率={rate:.4f} '
                  f'(损失 {Hax-rate:.4f}) | 往返={"OK" if back==idx else "FAIL"} '
                  f'| 实测熵={-np.sum(emp[emp>0]*np.log2(emp[emp>0])):.4f}')
