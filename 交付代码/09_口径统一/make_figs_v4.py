# -*- coding: utf-8 -*-
"""
用重跑结果出图（V4 + 标称 30 dB）。图放在 结果_V4_30dB/figs/。
风格对齐论文现有图：Arial、刻度朝外、无上/右边框、柔和配色。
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
sys.path.insert(0, HERE)
from mat5 import loadmat

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
V3 = os.path.join(ROOT, '修改V3')
RES = os.path.join(HERE, '结果_V4_30dB')
FIG = os.path.join(RES, 'figs')
os.makedirs(FIG, exist_ok=True)

# ---- 与 v3_config.m 一致的配色 ----
C = {'Persistence': '#4DBBD5', 'Fixed': '#B09C85', 'GRU': '#F39B7F',
     'GRU-BO': '#E64B35', 'Genie': '#3C5488'}
METHODS = ['Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie']
LEV = ['weak', 'moderate', 'strong', 'very_strong']
LEVCN = {'weak': 'weak  $r_0$=20 mm', 'moderate': 'moderate  $r_0$=5 mm',
         'strong': 'strong  $r_0$=2 mm', 'very_strong': 'very strong  $r_0$=1 mm'}
FATE = ['success', 'hard', 'floor', 'waste', 'withheld']
FATEC = {'success': '#9BC8A2', 'hard': '#8C6BB1', 'floor': '#F2C57C',
         'waste': '#E6907C', 'withheld': '#6FA8DC'}
FATEL = {'success': 'Success', 'hard': 'Hard outage', 'floor': 'PCS floor',
         'waste': 'Frame waste', 'withheld': 'Withheld'}

plt.rcParams.update({
    'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 8.5,
    'axes.titlesize': 9, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
    'legend.fontsize': 7.5, 'axes.linewidth': 0.8,
    'xtick.direction': 'out', 'ytick.direction': 'out',
    'xtick.major.width': 0.8, 'ytick.major.width': 0.8,
    'savefig.dpi': 300, 'figure.dpi': 150, 'pdf.fonttype': 42,
})


def tidy(ax, grid_y=True):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    if grid_y:
        ax.yaxis.grid(True, color='0.85', lw=0.6, zorder=0)
        ax.set_axisbelow(True)


def save(fig, name):
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(FIG, f'{name}.{ext}'), bbox_inches='tight')
    plt.close(fig)
    print('  ->', name + '.png/.pdf')


# ================= 图 1：分档吞吐 + 95% CI =================
def fig_throughput():
    tab = pd.read_csv(os.path.join(RES, '表_分档_V4_30dB.csv'))
    ci = pd.read_csv(os.path.join(RES, '表_CI_V4_30dB.csv'))
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    w = 0.16
    x = np.arange(len(LEV))
    for i, m in enumerate(METHODS):
        v = [tab[(tab.level == L) & (tab.method == m)]['netThroughput'].iloc[0] for L in LEV]
        lo = [ci[(ci.level == L) & (ci.method == m)]['ci_lo'].iloc[0] for L in LEV]
        hi = [ci[(ci.level == L) & (ci.method == m)]['ci_hi'].iloc[0] for L in LEV]
        err = [np.maximum(np.array(v) - np.array(lo), 0.0),
               np.maximum(np.array(hi) - np.array(v), 0.0)]
        ax.bar(x + (i - 2) * w, v, w * 0.92, yerr=err, capsize=1.6,
               color=C[m], edgecolor='white', linewidth=0.4,
               error_kw=dict(elinewidth=0.7, ecolor='0.35'), label=m, zorder=3)
    ax.set_xticks(x)
    ax.set_xticklabels([LEVCN[L] for L in LEV])
    ax.set_ylabel('Goodput (bit / complex symbol)')
    ax.legend(ncol=5, frameon=False, loc='lower center', handlelength=1.2,
              columnspacing=1.4, bbox_to_anchor=(0.5, 1.01))
    tidy(ax)
    ax.set_ylim(0, 7.6)
    save(fig, 'Fig_Throughput_by_regime_V4_30dB')


# ================= 图 2：帧去向 =================
def fig_fate():
    tab = pd.read_csv(os.path.join(RES, '表_分档_V4_30dB.csv'))
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.9), sharey=True)
    for k, L in enumerate(LEV):
        ax = axes[k]
        sub = tab[tab.level == L].set_index('method').reindex(METHODS)
        succ = 100 - sub['totalFailPct'].to_numpy()
        parts = {'success': succ,
                 'hard': sub['hardPct'].to_numpy(),
                 'floor': sub['pcsFloorPct'].to_numpy(),
                 'waste': sub['wastePct'].to_numpy(),
                 'withheld': sub['withheldPct'].to_numpy()}
        bottom = np.zeros(len(METHODS))
        x = np.arange(len(METHODS))
        for key in FATE:
            ax.bar(x, parts[key], 0.72, bottom=bottom, color=FATEC[key],
                   edgecolor='white', linewidth=0.3, label=FATEL[key], zorder=3)
            bottom += parts[key]
        ax.set_xticks(x)
        ax.set_xticklabels(['Fixed', 'Pers.', 'GRU', 'BO', 'Genie'], rotation=38,
                           ha='right', fontsize=7)
        ax.set_title(LEVCN[L].split('$')[0].strip() + '  ' + ('$r_0$=' + LEVCN[L].split('=')[1]),
                     fontsize=8)
        ax.set_ylim(0, 100)
        tidy(ax, grid_y=False)
        ax.yaxis.grid(True, color='0.85', lw=0.5, zorder=0)
    axes[0].set_ylabel('Frame share (%)')
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, ncol=5, frameon=False, loc='lower center',
               bbox_to_anchor=(0.5, -0.20), handlelength=1.1, columnspacing=1.2)
    fig.suptitle('Frame fate  (V4, 30 dB nominal)', y=1.03, fontsize=9)
    fig.subplots_adjust(bottom=0.30)
    save(fig, 'Fig_FrameFate_V4_30dB')


# ================= 图 3：k 扫描 =================
def fig_ksweep():
    ks = pd.read_csv(os.path.join(RES, '表_k扫描_V4_30dB.csv'))
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.7))
    ax = axes[0]
    short = {'weak': 'weak', 'moderate': 'mod.', 'strong': 'strong', 'very_strong': 'v. strong'}
    for L, ls, c in zip(LEV, ['-o', '-s', '-^', '-d'], ['#3C5488', '#E18727', '#4DAF4A', '#E64B35']):
        d = ks[ks.level == L]
        ax.plot(d.k, d.netThroughput, ls, ms=2.6, lw=1.2, color=c)
        ax.annotate(short[L], (d.k.iloc[-1], d.netThroughput.iloc[-1]),
                    xytext=(4, 0), textcoords='offset points', fontsize=6.5,
                    color=c, va='center')
    ax.axvline(3, color='0.5', ls=':', lw=0.9)
    ax.set_xlim(-0.2, 7.3)
    ax.set_xlabel('Back-off coefficient $k$')
    ax.set_ylabel('Goodput (bit / complex symbol)')
    ax.set_title('(a) Throughput vs $k$')
    tidy(ax)

    ax = axes[1]
    d = ks[ks.level == 'overall']
    ax.plot(d.k, d.wastePct, '-o', ms=2.8, lw=1.3, color=C['GRU-BO'])
    ax.axvline(3, color='0.5', ls=':', lw=0.9)
    ax.set_xlabel('Back-off coefficient $k$')
    ax.set_ylabel('Frame waste (%)')
    ax.set_title('(b) Waste vs $k$')
    tidy(ax)
    fig.suptitle('Sensitivity to $k$  (V4, 30 dB nominal)', y=1.02, fontsize=9)
    save(fig, 'Fig_ksweep_V4_30dB')


# ================= 图 4：净速率表 + 实际工作点 =================
def fig_ratetable():
    tb = pd.read_csv(os.path.join(RES, '表_速率表_V4.csv'))
    G = loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
    S = loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
    tt = S['trueTe'].ravel() + 15
    lid = S['lidTe'].ravel().astype(int)
    fig, ax = plt.subplots(figsize=(6.0, 3.0))
    ax.step(tb.gamma_dB, tb.R_ach, where='post', color='0.15', lw=1.6,
            label='$R_{ach}(\\gamma)=\\max\\{H-(1-r)m\\}$', zorder=4)
    ax.plot(tb.gamma_dB, np.minimum(8, np.interp(tb.gamma_dB, G['Sf'].ravel(), G['hf'].ravel())) * 5 / 6,
            '--', color='0.55', lw=1.1, label='previous  $H\\cdot r$')
    for x, lab in [(4.43, '4QAM'), (10.91, '16QAM'), (16.30, '64QAM'), (21.39, '256QAM')]:
        ax.axvline(x, color='0.85', lw=0.7, zorder=1)
        ax.text(x + 0.15, 5.95, lab, rotation=90, fontsize=6.5, color='0.45', va='top')
    # 四档实测 SNR 的分布（rug）+ 均值标记
    ax.plot(tt, np.full_like(tt, 0.10), '|', ms=2.6, color='0.55', alpha=0.45, zorder=2)
    for li, mk in zip(range(1, 5), ['o', 's', '^', 'D']):
        m = tt[lid == li].mean()
        ax.plot([m], [0.42], mk, ms=4.5, color=C['GRU-BO'], mec='white', mew=0.6, zorder=5)
        ax.plot([m, m], [0.10, 0.42], ':', color=C['GRU-BO'], lw=0.8, zorder=3)
    ax.set_xlim(-5, 33)
    ax.set_ylim(0, 7.2)
    ax.set_xlabel('Instantaneous SNR $\\gamma$ (dB)')
    ax.set_ylabel('Rate (bit / complex symbol)')
    ax.set_title('Achievable net-rate table vs previous model  (V4)')
    ax.legend(frameon=False, loc='upper left', handlelength=1.6)
    tidy(ax)
    save(fig, 'Fig_RateTable_V4')


# ================= 图 5：等失败率前沿 =================
def fig_pareto():
    ks = pd.read_csv(os.path.join(RES, '表_k扫描_V4_30dB.csv'))
    d = ks[ks.level == 'overall']
    import rerun_v4 as R
    # 常数速率族：扫 h，得到 (失败率, 吞吐)
    pts = []
    for h in np.arange(-2, 36.01, 0.5):
        j = R.jgrid(h)
        i = R.IDX[j]
        if i < 0:
            continue
        Rs = R.RACH[j]
        ok = np.array([1.0 if (x >= R.HARD and np.interp(x, R.Sg, R.MI[i]) >= Rs) else 0.0
                       for x in R.tt + 15])
        pts.append((100 * (1 - ok.mean()), ok.mean() * Rs))
    pts = np.array(pts)
    o = np.argsort(pts[:, 0])
    fig, ax = plt.subplots(figsize=(4.6, 3.1))
    ax.plot(pts[o, 0], pts[o, 1], '-', color='0.45', lw=1.4,
            label='constant rate (sweep)')
    ax.plot(d.wastePct, d.netThroughput, '-o', ms=2.8, lw=1.5, color=C['GRU-BO'],
            label='GRU + back-off ($k$ sweep)')
    k3 = d.iloc[(d.k - 3).abs().argmin()]
    ax.plot([k3.wastePct], [k3.netThroughput], '*', ms=9, color='#1F3B63', zorder=5)
    ax.annotate('$k=3$', (k3.wastePct, k3.netThroughput), textcoords='offset points',
                xytext=(6, 4), fontsize=7.5)
    ax.set_xlabel('Frame failure rate (%)')
    ax.set_ylabel('Goodput (bit / complex symbol)')
    ax.set_title('Throughput–reliability frontier  (V4, 30 dB)')
    ax.legend(frameon=False, loc='lower right')
    tidy(ax)
    save(fig, 'Fig_Frontier_V4_30dB')


if __name__ == '__main__':
    print('generating figures ...')
    fig_throughput()
    fig_fate()
    fig_ksweep()
    fig_ratetable()
    fig_pareto()
    print('done ->', FIG)
