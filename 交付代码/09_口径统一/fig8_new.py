# -*- coding: utf-8 -*-
"""
图 8 的升级版：帧级决策图（V4 + 30 dB）。

为什么换：30 dB 下硬中断/熵地板/弃发都归零，原"五类帧去向堆叠"退化成两色柱状，
信息量低。决策图把"为什么报废"直接画出来：
    x = 真实 SNR t，y = 发送端选定的净速率 R*
    黑线 = 可达上界 R_ach(t)；上方的浅红区 = 不可达区
    落在不可达区的点就是"预测冒进 → 整帧报废"
一张图同时解释失败机理与退避的作用。

同时给一个备选：逐帧净速率的经验 CDF（A/B 版本二选一）。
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
import rerun_v4 as R

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, '结果_V4_30dB', 'figs_draft_style')

plt.rcParams.update({
    'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 9,
    'axes.titlesize': 9.5, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
    'legend.fontsize': 7.5, 'axes.linewidth': 0.8,
    'xtick.direction': 'in', 'ytick.direction': 'in',
    'xtick.major.size': 3, 'ytick.major.size': 3,
    'savefig.dpi': 300, 'pdf.fonttype': 42,
})

LEVELS = ['weak', 'moderate', 'strong', 'very_strong']
TITLES = {'weak': '(a) weak  ($r_0$ = 20 mm)', 'moderate': '(b) moderate  ($r_0$ = 5 mm)',
          'strong': '(c) strong  ($r_0$ = 2 mm)', 'very_strong': '(d) very strong  ($r_0$ = 1 mm)'}
OK_C, BAD_C = '#2E7D32', '#C0392B'


def box(ax):
    for s in ax.spines.values():
        s.set_visible(True); s.set_linewidth(0.8)


def save(fig, name):
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(OUT, f'{name}.{ext}'), bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('  ->', name)


def frames():
    S = R.loadmat(os.path.join(ROOT, '修改V3', 'data', 'v3_sigma_step4.mat'))
    t = S['trueTe'].ravel() + 15
    mu = S['muTe'].ravel() + 15
    sg = S['sigTe'].ravel()
    lid = S['lidTe'].ravel().astype(int)
    g = mu - R.MARGIN - R.KDEF * sg
    jg = np.array([R.jgrid(x) for x in g])
    i = R.IDX[jg]
    ok = i >= 0
    Rs = np.zeros_like(t); Hs = np.zeros_like(t); Ms = np.zeros_like(t)
    Rs[ok] = R.RS[i[ok]]; Hs[ok] = R.HS[i[ok]]; Ms[ok] = R.MS[i[ok]]
    mi = np.array([np.interp(t[k], R.Sg, R.MI[i[k]]) if ok[k] else 0 for k in range(len(t))])
    deliv = ok & (t >= R.HARD) & (mi + 1e-9 >= Rs)
    waste = ok & (t >= R.HARD) & (~deliv)
    return t, Rs, deliv, waste, lid


def fig8_decision():
    t, Rs, deliv, waste, lid = frames()
    fig, axes = plt.subplots(2, 2, figsize=(8.6, 6.2))
    for k, L in enumerate(LEVELS):
        ax = axes.flat[k]
        s = lid == (k + 1)
        # 不可达区
        ax.fill_between(R.GRID, R.RACH, 7.2, color='#F7E4E1', lw=0, zorder=1)
        ax.plot(R.GRID, R.RACH, '-', color='black', lw=1.6, zorder=3,
                label='$R_{ach}(t)$')
        # Fixed 的速率为 R_ach(23)=6.667，与边界饱和段重合，改在图注说明
        ax.scatter(t[s & deliv], Rs[s & deliv], s=14, c=OK_C, alpha=0.60,
                   edgecolors='white', linewidths=0.25, zorder=4, label='delivered')
        ax.scatter(t[s & waste], Rs[s & waste], s=16, c=BAD_C, alpha=0.85,
                   edgecolors='none', zorder=5, label='wasted')
        nw = 100 * (s & waste).sum() / max(s.sum(), 1)
        ax.text(0.035, 0.06, 'waste %.1f%%' % nw, transform=ax.transAxes,
                fontsize=8, color=BAD_C if nw > 5 else '0.3', va='bottom',
                bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='none', alpha=0.85))
        ax.set_xlim(-6, 32); ax.set_ylim(0, 7.2)
        ax.set_xticks(range(-5, 31, 5)); ax.set_yticks(range(0, 8, 2))
        ax.set_title(TITLES[L], pad=3)
        if k % 2 == 0:
            ax.set_ylabel('Selected net rate $R^{*}$ (bit/sym)')
        if k >= 2:
            ax.set_xlabel('True SNR $t$ (dB)')
        ax.xaxis.grid(True, color='0.9', lw=0.5); ax.yaxis.grid(True, color='0.9', lw=0.5)
        ax.set_axisbelow(True)
        box(ax)
    h, l = axes.flat[0].get_legend_handles_labels()
    fig.legend(h, l, ncol=3, frameon=False, loc='upper center',
               bbox_to_anchor=(0.5, 1.015), handlelength=1.6, columnspacing=1.8)
    fig.tight_layout(rect=[0, 0, 1, 0.955], h_pad=1.4, w_pad=1.2)
    save(fig, 'Fig8_decision_map_V4_30dB')


def fig8_cdf():
    t, Rs, deliv, waste, lid = frames()
    S = R.loadmat(os.path.join(ROOT, '修改V3', 'data', 'v3_sigma_step4.mat'))
    mu = S['muTe'].ravel() + 15; sg = S['sigTe'].ravel(); pe = S['persTe'].ravel() + 15
    nets = {}
    nets['GRU-BO'] = R.closure_v4(mu - R.MARGIN - R.KDEF * sg, t)[0]
    nets['GRU'] = R.closure_v4(mu - R.MARGIN, t)[0]
    nets['Persistence'] = R.closure_v4(pe - R.MARGIN, t)[0]
    nets['Fixed'] = R.closure_v4(np.full_like(t, 23.0), t)[0]
    nets['Genie'] = R.closure_v4(t, t)[0]
    cols = {'Fixed': '#8FBF95', 'Persistence': '#A8CFE2', 'GRU': '#E99489',
            'GRU-BO': '#C0392B', 'Genie': '#2E2E2E'}
    fig, ax = plt.subplots(figsize=(5.4, 3.6))
    for m in ['Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie']:
        v = np.sort(nets[m])
        ax.step(v, np.arange(1, len(v) + 1) / len(v) * 100, where='post',
                color=cols[m], lw=1.6, label=m)
    ax.set_xlabel('Per-frame net rate (bit/sym)')
    ax.set_ylabel('Empirical CDF (%)')
    ax.set_xlim(0, 7); ax.set_ylim(0, 100)
    ax.xaxis.grid(True, color='0.9', lw=0.5); ax.yaxis.grid(True, color='0.9', lw=0.5)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc='lower right')
    box(ax)
    save(fig, 'Fig8_alt_CDF_V4_30dB')


if __name__ == '__main__':
    print('drawing decision map + CDF ...')
    fig8_decision(); fig8_cdf()
