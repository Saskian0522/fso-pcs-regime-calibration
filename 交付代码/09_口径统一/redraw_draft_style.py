# -*- coding: utf-8 -*-
"""
按初稿（修改V3/11月25日/deepseek优化初稿.docx）图 7/8/9/10 的版式与配色，
用 V4 + 30 dB 的新数据重画。

版式参照：
  图 7  2×2 分档柱状图（5 策略、误差棒、柱顶数值）
  图 8  2×2 帧去向 100% 堆叠（顶部横排图例）
  图 9  (a) 步长-吞吐折线 + 连续参考线；(b) step × minH 热图
  图 10 (a) 等失败率柱状对照；(b) 判据偏差敏感性（双轴）

输出：交付代码/09_口径统一/结果_V4_30dB/figs_draft_style/
"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
TV4 = os.path.join(ROOT, '修改V3', 'tables_V4')
OUT = os.path.join(HERE, '结果_V4_30dB', 'figs_draft_style')
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 9,
    'axes.titlesize': 9.5, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
    'legend.fontsize': 7.5, 'axes.linewidth': 0.8, 'axes.edgecolor': 'black',
    'xtick.direction': 'in', 'ytick.direction': 'in',
    'xtick.major.size': 3, 'ytick.major.size': 3,
    'xtick.major.width': 0.8, 'ytick.major.width': 0.8,
    'savefig.dpi': 300, 'pdf.fonttype': 42,
})

# 初稿配色
GREEN, SKY, SALMON, ORANGE, DARK = '#8FBF95', '#A8CFE2', '#E99489', '#F2BF8B', '#2E2E2E'
METHOD_C = [GREEN, SKY, SALMON, ORANGE, DARK]
FATE_C = {'success': '#8FBF95', 'hard': '#9B8AC4', 'floor': '#F5CE83',
          'waste': '#E8907B', 'withheld': '#7EA6D8'}
FATE_L = {'success': 'Success', 'hard': 'Hard outage', 'floor': 'PCS floor',
          'withheld': 'Withheld', 'waste': 'Frame waste'}
LEVELS = ['weak', 'moderate', 'strong', 'very_strong']
TITLES = {'weak': '(a) weak  ($r_0$ = 20 mm)', 'moderate': '(b) moderate  ($r_0$ = 5 mm)',
          'strong': '(c) strong  ($r_0$ = 2 mm)', 'very_strong': '(d) very strong  ($r_0$ = 1 mm)'}
XLAB = ['Fixed', 'Persistence', 'GRU point', 'GRU+back-off\n(k = 3)', 'Genie']
METHODS = ['Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie']


def box(ax, grid=True):
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_linewidth(0.8)
    if grid:
        ax.yaxis.grid(True, color='0.88', lw=0.6)
        ax.set_axisbelow(True)


def save(fig, name):
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(OUT, f'{name}.{ext}'), bbox_inches='tight',
                    facecolor='white')
    plt.close(fig)
    print('  ->', name)


# ==================== 图 7 ====================
def fig7():
    tab = pd.read_csv(os.path.join(TV4, 'V3_F05_closure_final.csv'))
    ci = pd.read_csv(os.path.join(TV4, 'V3_G04_ci_by_level.csv'))
    fig, axes = plt.subplots(2, 2, figsize=(8.0, 8.0))
    for k, L in enumerate(LEVELS):
        ax = axes.flat[k]
        v, lo, hi = [], [], []
        for m in METHODS:
            v.append(tab[(tab.level == L) & (tab.method == m)]['netThroughput'].iloc[0])
            lo.append(ci[(ci.level == L) & (ci.method == m)]['ci_lo_bs'].iloc[0])
            hi.append(ci[(ci.level == L) & (ci.method == m)]['ci_hi_bs'].iloc[0])
        v, lo, hi = map(np.array, (v, lo, hi))
        x = np.arange(5)
        err = [np.maximum(v - lo, 0), np.maximum(hi - v, 0)]
        ax.bar(x, v, 0.62, color=METHOD_C, edgecolor='black', linewidth=0.5,
               yerr=err, capsize=2.5, error_kw=dict(elinewidth=0.8, ecolor='0.25'), zorder=3)
        for i, val in enumerate(v):
            ax.text(x[i], v[i] + (err[1][i] + 0.02 * (v.max() or 1)),
                    '%.2f' % val, ha='center', va='bottom', fontsize=7)
        ax.set_xticks(x); ax.set_xticklabels(XLAB, fontsize=6.8)
        ax.set_title(TITLES[L], pad=3)
        if k % 2 == 0:
            ax.set_ylabel('Goodput (bit/sym)')
        ax.set_ylim(0, max(hi) * 1.22 if max(hi) > 0 else 0.1)
        box(ax)
    fig.tight_layout(h_pad=1.6, w_pad=1.2)
    save(fig, 'Fig7_goodput_by_regime_V4_30dB')


# ==================== 图 8 ====================
def fig8():
    tab = pd.read_csv(os.path.join(TV4, 'V3_F05_closure_final.csv'))
    fig, axes = plt.subplots(2, 2, figsize=(9.2, 7.6))
    for k, L in enumerate(LEVELS):
        ax = axes.flat[k]
        sub = tab[tab.level == L].set_index('method').reindex(METHODS)
        succ = 100 - sub.totalFailPct.to_numpy()
        parts = {'success': succ, 'hard': sub.hardPct.to_numpy(),
                 'floor': sub.pcsFloorPct.to_numpy(),
                 'withheld': sub.withheldPct.to_numpy(),
                 'waste': sub.wastePct.to_numpy()}
        bottom = np.zeros(5); x = np.arange(5)
        for key in ['success', 'hard', 'floor', 'withheld', 'waste']:
            ax.bar(x, parts[key], 0.62, bottom=bottom, color=FATE_C[key],
                   edgecolor='none', label=FATE_L[key], zorder=3)
            for i in range(5):
                if parts[key][i] >= 7:
                    ax.text(x[i], bottom[i] + parts[key][i] / 2, '%.0f%%' % parts[key][i],
                            ha='center', va='center', fontsize=6.8)
            bottom += parts[key]
        ax.set_xticks(x); ax.set_xticklabels(XLAB, fontsize=6.8)
        ax.set_title(TITLES[L], pad=3)
        ax.set_ylim(0, 100)
        if k % 2 == 0:
            ax.set_ylabel('Frame share (%)')
        ax.yaxis.grid(True, color='0.88', lw=0.5); ax.set_axisbelow(True)
        box(ax, grid=False)
    h, l = axes.flat[0].get_legend_handles_labels()
    fig.legend(h, l, ncol=5, frameon=False, loc='upper center',
               bbox_to_anchor=(0.5, 1.02), handlelength=1.3, columnspacing=1.6)
    fig.tight_layout(rect=[0, 0, 1, 0.955], h_pad=1.8, w_pad=1.2)
    save(fig, 'Fig8_frame_fate_V4_30dB')


# ==================== 图 9 ====================
def fig9():
    d = pd.read_csv(os.path.join(TV4, 'V3_G07_discrete_v4.csv'))
    g = pd.read_csv(os.path.join(TV4, 'V3_G09_discrete_grid_v4.csv'))
    ov = d[d.level == 0].set_index('config')
    cont = float(ov.loc['continuous (0.5 step, H>=2)', 'netThroughput'])

    # (a) minH=2 的步长扫描（step=0.25 记为连续）
    sub = g[g.minH == 2].sort_values('step')
    xs = [0.0] + list(sub.step)
    ys = [cont] + list(sub.goodput)
    loss = [100 * (y / cont - 1) for y in ys]

    fig, axes = plt.subplots(1, 2, figsize=(12.0, 5.0))
    ax = axes[0]
    ax.plot(xs, ys, '-o', color='#4C72B0', ms=5, lw=1.6, zorder=3)
    ax.axhline(cont, ls='--', color='0.35', lw=1.1)
    ax.text(max(xs) * 0.42, cont + 0.006, 'continuous (%.3f)' % cont,
            color='0.35', fontsize=7.5)
    for xx, yy, ll in zip(xs, ys, loss):
        ax.annotate('%+.1f%%' % ll, (xx, yy), textcoords='offset points',
                    xytext=(6, -12), fontsize=7, color='#C0392B' if ll < -0.05 else '#2E7D32')
    ax.set_xlabel('Entropy step (bit/sym)')
    ax.set_ylabel('Goodput (bit/sym)')
    ax.set_title('(a) Cost of the step alone (min $H$ = 2)')
    ax.set_xticks(xs)
    ax.set_xticklabels(['0.0' if x == 0 else ('%.2f' % x) for x in xs])
    box(ax)

    # (b) 热图
    ax = axes[1]
    piv = g.pivot(index='minH', columns='step', values='goodput').sort_index(ascending=True)
    im = ax.imshow(piv.values, cmap='RdYlGn', aspect='auto', origin='lower')
    ax.set_xticks(np.arange(piv.shape[1]))
    ax.set_xticklabels(['%.2f' % c for c in piv.columns])
    ax.set_yticks(np.arange(piv.shape[0]))
    ax.set_yticklabels(['%d' % i for i in piv.index])
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            val = piv.values[i, j]
            if not np.isnan(val):
                ax.text(j, i, '%.3f' % val, ha='center', va='center', fontsize=7.5)
    ax.set_xlabel('Step (bit/sym)')
    ax.set_ylabel('Minimum entropy $H_{min}$ (bit/sym)')
    ax.set_title('(b) Step x $H_{min}$ (goodput)')
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cb.ax.tick_params(labelsize=7)
    fig.tight_layout(w_pad=2.0)
    save(fig, 'Fig9_discretization_V4_30dB')


# ==================== 图 10 ====================
def fig10():
    # (a) 等失败率：BO vs 该档内"失败率不高于 BO"的最优常数速率
    sys.path.insert(0, HERE)
    import rerun_v4 as R
    S = R.loadmat(os.path.join(ROOT, '修改V3', 'data', 'v3_sigma_step4.mat'))
    tt = S['trueTe'].ravel() + 15
    lid = S['lidTe'].ravel().astype(int)
    mu = S['muTe'].ravel() + 15
    sg = S['sigTe'].ravel()
    gBO = mu - R.MARGIN - R.KDEF * sg
    bo, _, _, _, boV = R.closure_v4(gBO, tt)
    bo_fail_all = boV

    rows = []
    for L in range(1, 5):
        s = lid == L
        boF = 100 * bo_fail_all[s].mean()
        best = None
        for h in np.arange(-2, 38.01, 0.5):
            j = R.jgrid(h); i = R.IDX[j]
            if i < 0:
                continue
            Rs = R.RACH[j]
            okv = np.array([1.0 if (x >= R.HARD and
                                    np.interp(x, R.Sg, R.MI[i]) >= Rs) else 0.0 for x in tt[s]])
            f = 100 * (1 - okv.mean()); n = okv.mean() * Rs
            if f <= boF + 1e-9 and (best is None or n > best[0]):
                best = (n, f, h)
        rows.append((LEVELS[L - 1], bo[s].mean(), boF, best[0], best[1]))
    d = pd.DataFrame(rows, columns=['level', 'bo_net', 'bo_fail', 'const_net', 'const_fail'])

    b = pd.read_csv(os.path.join(TV4, 'V3_G10_bias_v4.csv'))

    fig, axes = plt.subplots(1, 2, figsize=(12.0, 5.0))
    ax = axes[0]
    x = np.arange(len(d)); w = 0.36
    ax.bar(x - w / 2, d.const_net, w, color='#A6A6A6', edgecolor='black',
           linewidth=0.5, label='Best per-regime constant rate', zorder=3)
    ax.bar(x + w / 2, d.bo_net, w, color='#C0392B', edgecolor='black',
           linewidth=0.5, label='GRU + back-off ($k$ = 3)', zorder=3)
    for i in range(len(d)):
        ax.text(x[i] - w / 2, d.const_net[i] + 0.04, '%.2f' % d.const_net[i],
                ha='center', fontsize=6.8)
        ax.text(x[i] + w / 2, d.bo_net[i] + 0.04, '%.2f' % d.bo_net[i],
                ha='center', fontsize=6.8)
        gain = 100 * (d.bo_net[i] / d.const_net[i] - 1)
        ax.text(x[i], max(d.const_net[i], d.bo_net[i]) + 0.22, '%+.1f%%' % gain,
                ha='center', fontsize=7.5, color='#C0392B' if gain > 0 else '#2E2E2E')
    ax.set_xticks(x)
    ax.set_xticklabels(['%s\n(%.1f%% / %.1f%%)' % (lv, cf, bf)
                        for lv, cf, bf in zip(d.level, d.const_fail, d.bo_fail)], fontsize=7)
    ax.set_ylabel('Goodput at matched failure rate (bit/sym)')
    ax.set_title('(a) Equal-failure-rate comparison')
    ax.set_ylim(0, max(d.bo_net.max(), d.const_net.max()) * 1.25)
    ax.legend(frameon=False, loc='upper right')
    box(ax)

    ax = axes[1]
    ax.plot(b.delta_dB, b.netBO, '-', color='#C0392B', lw=1.8, label='GRU + back-off')
    ax.plot(b.delta_dB, b.netPoint, '-', color='#E2A33B', lw=1.8, label='GRU point')
    ax.set_xlabel('Criterion bias $\\delta$ (dB)')
    ax.set_ylabel('Goodput (bit/sym)')
    ax.set_title('(b) Sensitivity to criterion bias')
    ax2 = ax.twinx()
    ax2.plot(b.delta_dB, b.gap, '--', color='0.45', lw=1.4, label='gap')
    ax2.set_ylabel('Gap (bit/sym)', color='0.45')
    ax2.tick_params(axis='y', colors='0.45')
    ax2.set_ylim(0, max(b.gap) * 1.25)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, loc='lower left')
    box(ax)
    fig.tight_layout(w_pad=2.2)
    save(fig, 'Fig10_matched_and_bias_V4_30dB')




# ==================== 图 3 ====================
def fig3():
    sys.path.insert(0, HERE)
    from mat5 import loadmat
    G = loadmat(os.path.join(ROOT, '修改V3', 'data', 'v3_f02_gmi.mat'))
    Sg, MI = G['Sg_coarse'].ravel(), G['auditMI']
    cfg = pd.read_csv(os.path.join(ROOT, '修改V3', 'tables', 'V3_F02_configs.csv'))
    h = pd.read_csv(os.path.join(TV4, '..', 'tables', 'V3_F02_h_ach.csv')) if False else \
        pd.read_csv(os.path.join(ROOT, '修改V3', 'tables', 'V3_F02_h_ach.csv'))
    Sf, ha, hp = h.SNR_dB.values, h.h_ach_meas.values, h.h_ach_proxy.values

    Ms = [4, 16, 64, 256]
    cols = {4: '#4C9F70', 16: '#4C72B0', 64: '#E18727', 256: '#B22222'}
    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    for M in Ms:
        sel = cfg.M == M
        env = np.max(MI[sel.values, :], axis=0)
        ax.plot(Sg, env, '-', color=cols[M], lw=1.5, alpha=0.9, label='%d-QAM' % M)
    ax.plot(Sf, ha, '-', color='black', lw=2.4, label='envelope $h_{ach}$ (BMC-MC)')
    ax.plot(Sf, hp, '--', color='0.5', lw=1.5, label='Shannon proxy $0.92\\log_2(1+\\gamma)$')
    eta = 0.9733
    fit = np.minimum(8, eta * np.log2(1 + 10 ** (Sf / 10)))
    ax.plot(Sf, fit, ':', color='#2E5FA3', lw=1.8, label='fitted $%.3f\\log_2(1+\\gamma)$' % eta)
    ax.axhline(2.0, ls='-.', color='#B8860B', lw=1.4,
               label='$H_{min}$ = 2 bit (4-QAM floor)')
    ax.axvline(-2.15, ls=':', color='#B8860B', lw=1.2)
    ax.text(-1.9, 2.25, '$R_{ach}=0$\n$-$2.15 dB', fontsize=7, color='#8B6508', va='bottom')
    ax.set_xlim(-6, 26); ax.set_ylim(0, 8.4)
    ax.set_xlabel('Effective SNR $\\gamma$ (dB)')
    ax.set_ylabel('Achievable entropy (bit/complex symbol)')
    ax.legend(loc='lower right', frameon=False, fontsize=7.2)
    box(ax)

    # 左上插图 0-5 dB
    axi = fig.add_axes([0.38, 0.62, 0.20, 0.22])
    m = (Sf >= 0) & (Sf <= 5)
    for M in Ms:
        sel = cfg.M == M
        env = np.max(MI[sel.values, :], axis=0)
        axi.plot(Sg, env, '-', color=cols[M], lw=1.2)
    axi.plot(Sf[m], ha[m], '-', color='black', lw=2.0)
    axi.set_xlim(0, 5); axi.set_ylim(1.0, 2.2)
    axi.tick_params(labelsize=6.5, direction='in')
    axi.grid(True, color='0.9', lw=0.5)
    axi.set_title('zoom: 0–5 dB', fontsize=6.8, pad=2)
    save(fig, 'Fig3_entropy_table_V4')


if __name__ == '__main__':
    print('redrawing in draft style ...')
    fig3(); fig7(); fig8(); fig9(); fig10()
    print('done ->', OUT)
