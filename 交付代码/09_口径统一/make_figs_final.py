# -*- coding: utf-8 -*-
"""
补齐版图：图 2（星座）、图 4/5/6 三联、以及三张建议新增图。
统一使用初稿的版式（Arial 8pt、全框线、内向刻度、同一配色）。
"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_v4 as R

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
V3 = os.path.join(ROOT, '修改V3')
TV4 = os.path.join(V3, 'tables_V4')
OUT = os.path.join(HERE, '结果_V4_30dB', 'figs_final')
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 9,
    'axes.titlesize': 9.5, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
    'legend.fontsize': 7.2, 'axes.linewidth': 0.8,
    'xtick.direction': 'in', 'ytick.direction': 'in',
    'xtick.major.size': 3, 'ytick.major.size': 3,
    'savefig.dpi': 300, 'pdf.fonttype': 42,
})
GREEN, SKY, SALMON, ORANGE, DARK = '#8FBF95', '#A8CFE2', '#E99489', '#F2BF8B', '#2E2E2E'
LEVELS = ['weak', 'moderate', 'strong', 'very_strong']
LEVEL_CN = {'weak': 'weak', 'moderate': 'moderate', 'strong': 'strong', 'very_strong': 'v. strong'}


def box(ax, grid=True):
    for s in ax.spines.values():
        s.set_visible(True); s.set_linewidth(0.8)
    if grid:
        ax.yaxis.grid(True, color='0.9', lw=0.5); ax.set_axisbelow(True)


def save(fig, name):
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(OUT, f'{name}.{ext}'), bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('  ->', name)


# ===================== 公共：取帧与配置 =====================
def load_frames():
    S = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
    t = S['trueTe'].ravel() + 15
    mu = S['muTe'].ravel() + 15
    sg = S['sigTe'].ravel()
    lid = S['lidTe'].ravel().astype(int)
    return t, mu, sg, lid


def cfg_at(gamma):
    j = R.jgrid(gamma)
    i = R.IDX[j]
    if i < 0:
        return None
    return int(R.MS[i]), float(R.HS[i]), float(R.RS[i]), i


def cfgs_for_frame(mu, sg):
    return {'Fixed': cfg_at(23.0), 'GRU point': cfg_at(mu - R.MARGIN),
            'GRU+BO': cfg_at(mu - R.MARGIN - R.KDEF * sg)}


CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))


def nu_of(M, H):
    m = (np.isclose(CFG.M, M)) & (np.isclose(CFG.H_target, H))
    if not m.any():
        return 0.0
    return float(CFG.nu[m].iloc[0])


def sample_mb(M, H, n=20000, seed=0):
    rng = np.random.default_rng(seed)
    k = int(round(np.log2(np.sqrt(M))))   # 每轴比特数
    nMag = 2 ** (k - 1)
    aRaw = 2 * np.arange(nMag) + 1.0
    # 表里的 nu 是对"单位平均功率归一化"的幅度定义的（与 v3_f02 一致）
    a = aRaw / np.sqrt(np.mean(2 * aRaw ** 2))
    nu = nu_of(M, H)
    if nMag == 1:
        p = np.array([1.0])
    else:
        p = np.exp(-nu * a ** 2)
        p = p / p.sum()
    # I、Q 两轴各自独立取幅度（MB 权重按 exp(-nu|a|^2) 逐轴分配），再叠加独立符号
    aI = rng.choice(a, size=n, p=p)
    aQ = rng.choice(a, size=n, p=p)
    sI = rng.choice([-1, 1], size=n)
    sQ = rng.choice([-1, 1], size=n)
    x = (sI * aI + 1j * sQ * aQ)
    # 概率成形后平均功率归一化（与原脚本一致：使 E[|x|^2]=1）
    x = x / np.sqrt(np.mean(np.abs(x) ** 2))
    return x


# ===================== 图 2：接收星座 =====================
def fig2():
    t, mu, sg, lid = load_frames()
    # 找两帧：一帧三者都能交付（好），一帧只有退避交付（坏）
    best_hi, best_lo = None, None
    for k in range(len(t)):
        c = cfgs_for_frame(mu[k], sg[k])
        if any(v is None for v in c.values()):
            continue
        ok = {}
        for name, (M, H, Rs, i) in c.items():
            mi = np.interp(t[k], R.Sg, R.MI[i])
            ok[name] = mi + 1e-9 >= Rs
        if ok['Fixed'] and ok['GRU point'] and ok['GRU+BO'] and (best_hi is None or abs(t[k] - 24) < abs(t[best_hi] - 24)):
            best_hi = k
        if (not ok['Fixed']) and (not ok['GRU point']) and ok['GRU+BO'] and (best_lo is None or abs(t[k] - 12) < abs(t[best_lo] - 12)):
            best_lo = k
    rows = [('good frame', best_hi), ('deep fade', best_lo)]
    print('  fig2 frames:', [(n, int(k), round(float(t[k]), 2)) for n, k in rows])

    fig, axes = plt.subplots(2, 3, figsize=(7.6, 5.4))
    for ri, (rname, k) in enumerate(rows):
        c = cfgs_for_frame(mu[k], sg[k])
        for ci, name in enumerate(['Fixed', 'GRU point', 'GRU+BO']):
            ax = axes[ri, ci]
            M, H, Rs, i = c[name]
            # 发送星座 + MB 概率（点面积正比于 P(x)）：这才是 PCS 真正在改的东西
            k2 = int(round(np.log2(np.sqrt(M)))); nMag = 2 ** (k2 - 1)
            aRaw = 2 * np.arange(nMag) + 1.0
            aN = aRaw / np.sqrt(np.mean(2 * aRaw ** 2))
            nu = nu_of(M, H)
            gx, gy = np.meshgrid(np.r_[-aN[::-1], aN], np.r_[-aN[::-1], aN])
            P = np.exp(-nu * (gx ** 2 + gy ** 2)); P = P / P.sum()
            s = 1.75
            sc = ax.scatter(gx.ravel(), gy.ravel(), s=7.0,
                            c=P.ravel(), cmap='viridis', edgecolors='none',
                            norm=LogNorm(vmin=P.max() * 1e-4, vmax=P.max()), zorder=3)
            ax.set_aspect('equal')
            ax.set_xlim(-s, s); ax.set_ylim(-s, s)
            ax.set_xticks([]); ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_linewidth(0.6); sp.set_color('0.4')
            rach = float(np.interp(t[k], R.GRID, R.RACH))
            marg = rach - Rs
            mi = np.interp(t[k], R.Sg, R.MI[i])
            good = mi + 1e-9 >= Rs
            col = '#2E7D32' if good else '#C0392B'
            ax.set_xlabel('$t$=%.2f dB, %d-QAM, $H^{*}$=%.1f, $\\Delta R$=%+.2f  (%s)'
                          % (t[k], M, H, marg, 'delivered' if good else 'wasted'),
                          fontsize=6.4, color=col, labelpad=3)
            for sp in ax.spines.values():
                sp.set_color(col); sp.set_linewidth(1.1)
        axes[ri, 0].set_ylabel('%s\nQuadrature' % rname, fontsize=8.5)
    for ci, name in enumerate(['(a) Fixed 256-QAM', '(b) GRU point', '(c) GRU + back-off']):
        axes[0, ci].set_title(name, pad=4)
    fig.tight_layout(h_pad=0.9, w_pad=0.6, rect=[0, 0, 0.94, 1])
    cax = fig.add_axes([0.955, 0.18, 0.012, 0.62])
    cb = fig.colorbar(sc, cax=cax)
    cb.set_label('$P(x)$ (log scale)', fontsize=7)
    cb.ax.tick_params(labelsize=6.5)
    save(fig, 'Fig2_constellation_V4_30dB')


# ===================== 图 4/5/6 三联 =====================
def fig456():
    base = pd.read_csv(os.path.join(V3, 'tables', 'V3_F01_baseline_rmse.csv'))
    abl = pd.read_csv(os.path.join(V3, 'tables', 'ablation_18.csv'))
    eq = pd.read_csv(os.path.join(V3, 'tables', 'B_equal_params.csv'))

    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.0))

    # (a) 预测器对比
    ax = axes[0]
    order = ['KF(1st)', 'Linear-AR', 'AR-KF', 'GRU']
    vals = [base[base.method == m].RMSE_dB.iloc[0] for m in order]
    lab = ['KF(1st)', 'Linear-AR', 'AR-KF', 'GRU']
    cols = ['#B0B0B0', '#A8CFE2', '#C9D6C4', '#C0392B']
    ax.bar(range(4), vals, 0.6, color=cols, edgecolor='black', linewidth=0.5, zorder=3)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.03, '%.3f' % v, ha='center', fontsize=6.8)
    ax.set_xticks(range(4)); ax.set_xticklabels(lab, fontsize=7, rotation=15)
    ax.set_ylabel('Test RMSE (dB)')
    ax.set_ylim(2.0, 2.95)
    ax.set_title('(a) Predictor comparison')
    box(ax)

    # (b) 结构消融
    ax = axes[1]
    for L, c, mk in [(1, '#A8CFE2', 'o'), (2, '#E99489', 's'), (3, '#8FBF95', '^')]:
        d = abl[abl.L == L].sort_values('H')
        ax.errorbar(d.H, d.rmse, yerr=d.se, fmt=mk + '-', ms=3.5, lw=1.2, color=c,
                    capsize=1.8, elinewidth=0.7, label='L=%d' % L)
    ax.axhline(2.247, ls=':', color='0.4', lw=1.0)
    ax.plot([8], [2.247], '*', ms=9, color='#C0392B', zorder=5)
    ax.annotate('L2-H8 (657 params)', (8, 2.247), textcoords='offset points',
                xytext=(8, 8), fontsize=6.5, color='#C0392B')
    ax.set_xscale('log', base=2)
    ax.set_xticks([4, 8, 16, 32, 64, 128]); ax.set_xticklabels([4, 8, 16, 32, 64, 128])
    ax.set_xlabel('Hidden units $H$')
    ax.set_ylabel('Test RMSE (dB)')
    ax.set_title('(b) Architecture ablation (18 configs)')
    ax.legend(frameon=False, loc='upper right', ncol=3, columnspacing=0.8, handlelength=1.2)
    box(ax)

    # (c) 等参数
    ax = axes[2]
    order2 = ['GRU', 'LSTM', '1D-CNN', 'MLP']
    v = [eq[eq.model == m].rmse_mean_dB.iloc[0] for m in order2]
    e = [eq[eq.model == m].rmse_std_dB.iloc[0] for m in order2]
    p = [int(eq[eq.model == m].params.iloc[0]) for m in order2]
    cols2 = ['#C0392B', '#4C72B0', '#4DAF4A', '#E18727']
    ax.bar(range(4), v, 0.6, yerr=e, color=cols2, edgecolor='black', linewidth=0.5,
           capsize=2.5, error_kw=dict(elinewidth=0.7), zorder=3)
    for i, (a, b) in enumerate(zip(v, p)):
        ax.text(i, a + e[i] + 0.02, '%.2f' % a, ha='center', fontsize=6.8)
        ax.text(i, 2.16, '%d' % b, ha='center', fontsize=6.2, color='0.25')
    ax.set_xticks(range(4)); ax.set_xticklabels(order2, fontsize=7)
    ax.set_ylabel('Test RMSE (dB)')
    ax.set_ylim(2.15, 2.72)
    ax.set_title('(c) Equal parameter budget (~650)')
    box(ax)

    fig.tight_layout(w_pad=1.6)
    save(fig, 'Fig4-6_predictor_selection_V4')


# ===================== 新增 A：端到端 =====================
def fig_a3():
    b = pd.read_csv(os.path.join(TV4, 'V3_A3_bylevel_v4.csv'))
    s = pd.read_csv(os.path.join(TV4, 'V3_A3_endtoend_v4.csv')).iloc[0]
    b = b.set_index('level').loc[LEVELS].reset_index()
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0))
    ax = axes[0]
    x = np.arange(4); w = 0.36
    ax.bar(x - w / 2, b.sur_ok_pct, w, color='#A8CFE2', edgecolor='black', linewidth=0.5,
           label='MI surrogate', zorder=3)
    ax.bar(x + w / 2, b.dec_ok_pct, w, color='#C0392B', edgecolor='black', linewidth=0.5,
           label='LDPC decoded', zorder=3)
    for i in range(4):
        ax.text(x[i], max(b.sur_ok_pct[i], b.dec_ok_pct[i]) + 2,
                '%.1f' % (b.sur_ok_pct[i] - b.dec_ok_pct[i]),
                ha='center', fontsize=6.5, color='#C0392B')
    ax.set_xticks(x); ax.set_xticklabels([LEVEL_CN[L] for L in LEVELS], fontsize=7.5)
    ax.set_ylim(0, 115); ax.set_ylabel('Frame success rate (%)')
    ax.set_title('(a) Surrogate vs real decoding')
    ax.legend(frameon=False, loc='lower left')
    box(ax)

    ax = axes[1]
    ax.bar(x, b.netSurrogate, 0.55, color='#A8CFE2', edgecolor='black', linewidth=0.5,
           label='surrogate', zorder=3)
    ax.bar(x + 0.55, b.netDecoded, 0.55, color='#C0392B', edgecolor='black', linewidth=0.5,
           label='decoded', zorder=3)
    ax.set_xticks(x + 0.28); ax.set_xticklabels([LEVEL_CN[L] for L in LEVELS], fontsize=7.5)
    ax.set_ylabel('Goodput (bit/sym)')
    ax.set_title('(b) Goodput under both criteria')
    ax.legend(frameon=False, loc='upper right')
    box(ax)
    fig.tight_layout(w_pad=1.8)
    save(fig, 'FigA3_endtoend_V4')


# ===================== 新增 B：损失分解 =====================
def fig_loss():
    t, mu, sg, lid = load_frames()
    g = mu - R.MARGIN - R.KDEF * sg
    jg = np.array([R.jgrid(x) for x in g]); i = R.IDX[jg]
    ok = i >= 0
    Rs = np.zeros_like(t); Rs[ok] = R.RS[i[ok]]
    mi = np.array([np.interp(t[k], R.Sg, R.MI[i[k]]) if ok[k] else 0 for k in range(len(t))])
    deliv = ok & (t >= R.HARD) & (mi + 1e-9 >= Rs)
    waste = ok & (t >= R.HARD) & (~deliv)
    genie = np.array([float(np.interp(x, R.GRID, R.RACH)) for x in t])
    used = np.where(deliv, Rs, 0.0)
    loss_conserv = np.where(deliv, genie - Rs, 0.0)      # 交付但压低速率
    loss_waste = np.where(waste, genie, 0.0)             # 选高了，整帧丢
    loss_unav = np.where(~ok, genie, 0.0)                # 预测过低不发

    rows = []
    for L in range(1, 5):
        s = lid == L
        rows.append([LEVELS[L - 1], used[s].mean(), loss_conserv[s].mean(),
                     loss_waste[s].mean(), loss_unav[s].mean(), genie[s].mean()])
    d = pd.DataFrame(rows, columns=['level', 'used', 'conserv', 'waste', 'unav', 'genie'])
    d.loc[len(d)] = ['overall', used.mean(), loss_conserv.mean(), loss_waste.mean(),
                     loss_unav.mean(), genie.mean()]
    d.to_csv(os.path.join(OUT, 'Table_loss_decomposition_V4.csv'), index=False, encoding='utf-8-sig')
    print(d.round(3).to_string(index=False))

    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    x = np.arange(len(d))
    ax.bar(x, d.used, 0.6, color='#8FBF95', edgecolor='black', linewidth=0.5,
           label='delivered', zorder=3)
    ax.bar(x, d.conserv, 0.6, bottom=d.used, color='#F2C57C', edgecolor='black',
           linewidth=0.5, label='conservative loss', zorder=3)
    ax.bar(x, d.waste, 0.6, bottom=d.used + d.conserv, color='#E8907B',
           edgecolor='black', linewidth=0.5, label='waste loss', zorder=3)
    ax.bar(x, d.unav, 0.6, bottom=d.used + d.conserv + d.waste, color='#7EA6D8',
           edgecolor='black', linewidth=0.5, label='withheld loss', zorder=3)
    for i in range(len(d)):
        ax.text(x[i], d.genie[i] + 0.06, '%.2f' % d.genie[i], ha='center', fontsize=6.8)
    ax.set_xticks(x)
    ax.set_xticklabels([LEVEL_CN[l] if l != 'overall' else 'overall' for l in d.level], fontsize=7.5)
    ax.set_ylabel('Goodput (bit/sym)')
    ax.set_title('Where the Genie gap goes  (bars sum to $R_{ach}$)')
    ax.legend(frameon=False, ncol=2, loc='upper left', fontsize=6.8)
    ax.set_ylim(0, max(d.genie) * 1.22)
    box(ax)
    save(fig, 'FigLoss_decomposition_V4')


# ===================== 新增 C：速率表 + 工作点 =====================
def fig_rate():
    t, mu, sg, lid = load_frames()
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.step(R.GRID, R.RACH, where='post', color='black', lw=1.8,
            label='$R_{ach}(\\gamma)$')
    for L, mk, c in zip(LEVELS, ['o', 's', '^', 'D'], ['#8FBF95', '#4FC3C7', '#F2A65A', '#C0392B']):
        s = lid == (LEVELS.index(L) + 1)
        m = t[s].mean()
        ax.plot([m], [float(np.interp(m, R.GRID, R.RACH))], mk, ms=6, color=c,
                mec='white', mew=0.8, zorder=6, label='%s mean' % LEVEL_CN[L])
    for x0, lab in [(4.43, '4QAM'), (10.91, '16QAM'), (16.30, '64QAM'), (21.39, '256QAM')]:
        ax.axvline(x0, color='0.85', lw=0.7, zorder=1)
        ax.text(x0 + 0.25, 0.12, lab, rotation=90, fontsize=6.2, color='0.45')
    ax.set_xlim(-5, 33); ax.set_ylim(0, 7.1)
    ax.set_xlabel('Effective SNR $\\gamma$ (dB)')
    ax.set_ylabel('Net rate (bit/sym)')
    ax.set_title('Achievable net-rate table and the four regimes')
    ax.legend(frameon=False, loc='upper left', fontsize=6.8)
    box(ax)
    save(fig, 'FigRateTable_V4')


if __name__ == '__main__':
    print('building final figures ...')
    fig2(); fig456(); fig_a3(); fig_loss(); fig_rate()
