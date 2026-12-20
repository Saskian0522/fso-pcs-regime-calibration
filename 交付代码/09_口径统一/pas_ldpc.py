# -*- coding: utf-8 -*-
"""PAS 第 2 步：可用的 LDPC（Gallager 全局列置换 + 秩修正）+ 最小和 BP。
先在 BPSK 上验证瀑布是否落在 (3,6) 正则码应有的 1.0–1.5 dB。
"""
import numpy as np
from math import comb


def gallager(n=1008, dv=3, dc=6, seed=5):
    """H = [H1; P2 H1; ...]，每个子块是对 H1 的全局列置换。"""
    m = n * dv // dc
    sub = m // dv
    assert sub * dc == n
    rng = np.random.default_rng(seed)
    blocks = np.arange(n).reshape(sub, dc)
    H1 = np.zeros((sub, n), dtype=np.int8)
    for c in range(sub):
        H1[c, blocks[c]] = 1
    Hs = [H1] + [H1[:, rng.permutation(n)] for _ in range(dv - 1)]
    return np.vstack(Hs)


def rref_gf2(M):
    A = M.copy() % 2
    Rp = M.copy() % 2          # 跟着做同样的行交换，用来取出独立行
    m, n = A.shape
    row = 0
    piv = []
    for col in range(n):
        if row >= m:
            break
        pr = np.where(A[row:, col] == 1)[0]
        if len(pr) == 0:
            continue
        p = row + pr[0]
        if p != row:
            A[[row, p]] = A[[p, row]]
            Rp[[row, p]] = Rp[[p, row]]
        rr = np.where(A[:, col] == 1)[0]
        rr = rr[rr != row]
        if len(rr):
            A[rr] ^= A[row]
        piv.append(col)
        row += 1
    return A[:row], piv, Rp[:row]


def gf2_inv(B):
    m = B.shape[0]
    A = np.concatenate([B.copy() % 2, np.eye(m, dtype=np.int8)], axis=1)
    for c in range(m):
        pr = np.where(A[c:, c] == 1)[0]
        if len(pr) == 0:
            return None
        p = c + pr[0]
        if p != c:
            A[[c, p]] = A[[p, c]]
        rr = np.where(A[:, c] == 1)[0]
        rr = rr[rr != c]
        if len(rr):
            A[rr] ^= A[c]
    return A[:, m:]


def systematic(H):
    """返回 (Hr, A, Binv, perm)；码长 n，信息位 k = n - rank。"""
    Hr, piv, Hind = rref_gf2(H)    # 找主元列 + 取出独立行（保持稀疏）
    r, n = Hr.shape[0], H.shape[1]
    nonpiv = [c for c in range(n) if c not in set(piv)]
    perm = np.array(nonpiv + piv)
    Hp = Hind[:, perm]             # 独立行 + 列置换，仍是稀疏的
    k = n - r
    A, B = Hp[:, :k], Hp[:, k:]
    Binv = gf2_inv(B)
    assert Binv is not None
    return Hp, A, Binv, perm, k


def encode(u, A, Binv):
    return np.concatenate([u, (Binv @ ((A @ u) % 2)) % 2]).astype(np.int8)


def bp(llr, H, iters=50, alpha=0.8):
    m, n = H.shape
    ci, vi = np.nonzero(H)   # H 为 (校验×变量)：nonzero 返回 (行, 列) = (校验, 变量)
    E = len(vi)
    oc = np.argsort(ci, kind='stable')
    cp = np.searchsorted(ci[oc], np.arange(m + 1))
    L = llr[vi].copy()
    M = np.zeros(E)
    for _ in range(iters):
        Sv = np.bincount(vi, weights=M, minlength=n)
        V = L + Sv[vi] - M
        newM = np.empty(E)
        for c in range(m):
            idx = oc[cp[c]:cp[c + 1]]
            x = V[idx]
            sg = np.where(x < 0, -1.0, 1.0)
            ax = np.abs(x)
            kk = int(np.argmin(ax))
            m1 = ax[kk]
            tmp = ax.copy(); tmp[kk] = np.inf
            m2 = tmp.min() if len(idx) > 1 else m1
            newM[idx] = alpha * float(np.prod(sg)) * sg * np.where(np.arange(len(idx)) == kk, m2, m1)
        M = newM
        post = llr + np.bincount(vi, weights=M, minlength=n)
        if np.all((H @ (post < 0).astype(np.int8)) % 2 == 0):
            break
    return (post < 0).astype(np.int8)


if __name__ == '__main__':
    H0 = gallager(1008, 3, 6)
    Hp, A, Binv, perm, k = systematic(H0)
    n = Hp.shape[1]
    print(f'n={n} k={k} rate={k/n:.3f} 行数={Hp.shape[0]} 列度={np.unique(Hp.sum(0))}')
    rng = np.random.default_rng(2)
    u = rng.integers(0, 2, k).astype(np.int8)
    cw = encode(u, A, Binv)
    print('校验通过:', bool(np.all((Hp @ cw) % 2 == 0)))
    print('零噪声译码:', bool(np.array_equal(bp(np.where(cw == 0, 50., -50.), Hp, 5), cw)))
    for ebn0 in (0.0, 0.5, 1.0, 1.5, 2.0, 3.0):
        ne = 0
        T = 8
        for _ in range(T):
            u = rng.integers(0, 2, k).astype(np.int8)
            cw = encode(u, A, Binv)
            nv = 1 / (2 * 10 ** (ebn0 / 10) * (k / n))   # Eb/N0 -> Es/N0（Es = Eb*rate）
            y = (1 - 2 * cw.astype(float)) + np.sqrt(nv) * rng.standard_normal(n)
            ne += int(not np.array_equal(bp(2 * y / nv, Hp), cw))
        print(f'  Eb/N0={ebn0:.1f} dB  FER={ne}/{T}')
