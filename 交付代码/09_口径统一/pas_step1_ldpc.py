# -*- coding: utf-8 -*-
"""最小 PAS 链第 1 步：LDPC 构造 + 系统化编码 + 最小和 BP，先在 BPSK 上验证。"""
import numpy as np


def build_ldpc(n=1008, dv=3, dc=6, seed=1):
    rng = np.random.default_rng(seed)
    m = n * dv // dc
    H = np.zeros((m, n), dtype=np.int8)
    deg_c = np.zeros(m, dtype=int)
    for v in range(n):
        chosen = []
        for _ in range(dv):
            cand = np.where(H[:, v] == 0)[0]
            cand = cand[deg_c[cand] < dc]
            if len(cand) == 0:
                cand = np.where(H[:, v] == 0)[0]
            perm = rng.permutation(cand)
            best, best_score = None, None
            for c in perm[:min(len(perm), 40)]:
                if c in chosen:
                    continue
                ov = sum(int(np.dot(H[c], H[c2])) for c2 in chosen)
                score = (ov, deg_c[c])
                if best_score is None or score < best_score:
                    best, best_score = c, score
                    if ov == 0 and deg_c[c] == deg_c[cand].min():
                        break
            if best is None:
                best = perm[0]
            H[best, v] = 1
            deg_c[best] += 1
            chosen.append(int(best))
    return H


def gf2_rref(M):
    """返回 (R, pivot_cols)。M 为 GF(2) 矩阵。"""
    A = M.copy() % 2
    m, n = A.shape
    row = 0
    piv = []
    for col in range(n):
        if row >= m:
            break
        pr = np.where(A[row:, col] == 1)[0]
        if len(pr) == 0:
            continue
        pvt = row + pr[0]
        if pvt != row:
            A[[row, pvt]] = A[[pvt, row]]
        rr = np.where(A[:, col] == 1)[0]
        rr = rr[rr != row]
        if len(rr):
            A[rr] ^= A[row]
        piv.append(col)
        row += 1
    return A, piv


def gf2_inv(B):
    m = B.shape[0]
    A = np.concatenate([B.copy() % 2, np.eye(m, dtype=np.int8)], axis=1)
    for col in range(m):
        pr = np.where(A[col:, col] == 1)[0]
        if len(pr) == 0:
            return None
        pvt = col + pr[0]
        if pvt != col:
            A[[col, pvt]] = A[[pvt, col]]
        rr = np.where(A[:, col] == 1)[0]
        rr = rr[rr != col]
        if len(rr):
            A[rr] ^= A[col]
    return A[:, m:]


def make_systematic(H):
    """列置换使后 m 列可逆，返回 (A, Binv, perm)。"""
    m, n = H.shape
    k = n - m
    _, piv = gf2_rref(H)
    assert len(piv) == m, f'rank {len(piv)} < {m}'
    nonpiv = [c for c in range(n) if c not in set(piv)]
    perm = np.array(nonpiv + piv)
    Hp = H[:, perm]
    A = Hp[:, :k]
    B = Hp[:, k:]
    Binv = gf2_inv(B)
    assert Binv is not None
    return A, Binv, perm


def encode(u, A, Binv):
    p = (Binv @ ((A @ u) % 2)) % 2
    return np.concatenate([u, p]).astype(np.int8)


def bp_decode(llr, H, iters=40, alpha=0.8):
    m, n = H.shape
    vi, ci = np.nonzero(H)
    E = len(vi)
    order_c = np.argsort(ci, kind='stable')
    c_ptr = np.searchsorted(ci[order_c], np.arange(m + 1))
    L = llr[vi].copy()
    M = np.zeros(E)
    for _ in range(iters):
        Sv = np.bincount(vi, weights=M, minlength=n)
        V = L + Sv[vi] - M
        newM = np.empty(E)
        for c in range(m):
            idx = order_c[c_ptr[c]:c_ptr[c + 1]]
            x = V[idx]
            sg = np.where(x < 0, -1.0, 1.0)
            ax = np.abs(x)
            kk = int(np.argmin(ax))
            m1 = ax[kk]
            tmp = ax.copy(); tmp[kk] = np.inf
            m2 = tmp.min() if len(idx) > 1 else m1
            prod = float(np.prod(sg))
            mag = np.where(np.arange(len(idx)) == kk, m2, m1)
            newM[idx] = alpha * prod * sg * mag
        M = newM
        post = llr + np.bincount(vi, weights=M, minlength=n)
        if np.all((H @ (post < 0).astype(np.int8)) % 2 == 0):
            break
    post = llr + np.bincount(vi, weights=M, minlength=n)
    return (post < 0).astype(np.int8)


if __name__ == '__main__':
    H = build_ldpc(1008, 3, 6, seed=7)
    m, n = H.shape
    A, Binv, perm = make_systematic(H)
    H = H[:, perm]
    print(f'H {H.shape} rate={1-m/n:.2f} coldeg={H.sum(0).max()} rowdeg={H.sum(1).max()}')
    rng = np.random.default_rng(0)
    for ebn0 in (1.0, 1.5, 2.0, 2.5, 3.0):
        nerr = 0
        for _ in range(10):
            u = rng.integers(0, 2, n - m).astype(np.int8)
            cw = encode(u, A, Binv)
            assert np.all((H @ cw) % 2 == 0)
            x = 1 - 2 * cw.astype(float)
            nv = 1 / (2 * 10 ** (ebn0 / 10))
            y = x + np.sqrt(nv) * rng.standard_normal(n)
            hat = bp_decode(2 * y / nv, H)
            if not np.array_equal(hat, cw):
                nerr += 1
        print(f'  Eb/N0={ebn0:.1f} dB  FER={nerr}/10')
