# -*- coding: utf-8 -*-
"""同一批样本上同时计算 MI 与 GMI，检验 GMI <= MI。"""
import numpy as np


def build_qam(M):
    m = int(np.log2(M))
    side = int(np.sqrt(M))
    a = 2*np.arange(side) - (side-1)
    X = np.array([[i, q] for i in a for q in a], dtype=float)
    side2 = np.sqrt((X**2).sum(1).mean())
    return X/side2


def mb_probs(X, nu):
    r2 = (X**2).sum(1)
    w = np.exp(-nu*r2)
    return w/w.sum()


def solve_nu(X, Htarget):
    lo, hi = 1e-4, 50.0
    for _ in range(200):
        mid = 0.5*(lo+hi)
        p = mb_probs(X, mid)
        H = -(p*np.log2(p+1e-300)).sum()
        if H > Htarget: lo = mid
        else: hi = mid
    return 0.5*(lo+hi)


def mi_gmi(X, p, gamma_db, N=8000, seed=1):
    rng = np.random.default_rng(seed)
    nv = 10**(-gamma_db/10)           # Es = 1
    idx = rng.choice(len(X), size=N, p=p)
    xs = X[idx]
    y = xs + np.sqrt(nv/2)*(rng.standard_normal((N, 2)))
    # 距离矩阵 N x M
    d2 = ((y[:, None, :] - X[None, :, :])**2).sum(2)          # |y-x'|^2
    d2x = ((y - xs)**2).sum(1)                                # |y-x|^2
    L = np.log(p + 1e-300)[None, :] - d2/nv                   # log p(x') + log p(y|x')
    mx = L.max(1, keepdims=True)
    logZ = mx[:, 0] + np.log(np.exp(L-mx).sum(1))
    H = -(p*np.log2(p+1e-300)).sum()
    mi = -np.mean(logZ + d2x/nv)/np.log(2)
    # bit marginal + LLR
    m = int(np.log2(len(X)))
    levels = np.unique(X[:, 0])
    nax = int(np.sqrt(len(X)))
    bi = np.zeros((len(X), m))
    for n, (i, q) in enumerate(X):
        ii = int(round((i*1 + 0)/1))
    # 用索引重建比特（行优先：i 高位，q 低位）
    a = np.arange(nax)
    bits = np.zeros((nax, nax, m))
    for k in range(m//2):            # 轴内比特
        bits[:, :, k] = ((a[:, None] >> (m//2-1-k)) & 1) * np.ones((1, nax))
        bits[:, :, m//2+k] = ((a[None, :] >> (m//2-1-k)) & 1) * np.ones((nax, 1))
    B = bits.reshape(-1, m)
    gmi = 0.0
    for k in range(m):
        bk = B[:, k]
        Hb = -(np.mean(bk)*np.log2(np.mean(bk)+1e-300) + (1-np.mean(bk))*np.log2(1-np.mean(bk)+1e-300))
        num = np.exp(L[:, bk == 1] - mx).sum(1)
        den = np.exp(L[:, bk == 0] - mx).sum(1)
        llr = np.log((num+1e-300)/(den+1e-300))
        b = bk[idx]
        gmi += Hb - np.mean(np.log2(1+np.exp(-(2*b-1)*llr)))
    return mi, gmi, H


for M, Ht in ((64, 5.0), (256, 6.0)):
    X = build_qam(M)
    nu = solve_nu(X, Ht)
    p = mb_probs(X, nu)
    print(f'\n=== {M}-QAM, H_target={Ht}, nu={nu:.4f}, H={-(p*np.log2(p+1e-300)).sum():.3f} ===')
    for g in (10, 15, 20, 25):
        mi, gmi, H = mi_gmi(X, p, g, N=6000)
        print(f'  γ={g:2d} dB  MI={mi:6.3f}  GMI={gmi:6.3f}  MI-GMI={mi-gmi:+.3f}')
