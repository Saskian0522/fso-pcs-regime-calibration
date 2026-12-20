# -*- coding: utf-8 -*-
"""图 9（离散化）与 A3（端到端对拍）的成图。数据来自 tables_V4 的 MATLAB 输出。"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
T = os.path.join(ROOT, '修改V3', 'tables_V4')
FIG = os.path.join(HERE, '结果_V4_30dB', 'figs')
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 8.5,
    'axes.titlesize': 9, 'xtick.labelsize': 7.5, 'ytick.labelsize': 8,
    'legend.fontsize': 7.5, 'axes.linewidth': 0.8,
    'xtick.direction': 'out', 'ytick.direction': 'out',
    'savefig.dpi': 300, 'pdf.fonttype': 42,
})
C = {'cont': '#3C5488', 'd1': '#4DBBD5', 'd2': '#E18727', 'm4': '#E64B35'}


def tidy(ax, grid_y=True):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    if grid_y:
        ax.yaxis.grid(True, color='0.85', lw=0.6)
        ax.set_axisbelow(True)


def save(fig, name):
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(FIG, f'{name}.{ext}'), bbox_inches='tight')
    plt.close(fig)
    print('  ->', name)


def fig_discrete():
    d = pd.read_csv(os.path.join(T, 'V3_G07_discrete_v4.csv'))
    ov = d[d.level == 0].copy()
    order = ['continuous (0.5 step, H>=2)', 'step 1.0, H>=2', 'step 2.0, H>=2',
             'step 0.5, H>=4', 'step 1.0, H>=4']
    lab = ['cont.\n(0.5, $H\\geq$2)', '1.0\n$H\\geq$2', '2.0\n$H\\geq$2',
           '0.5\n$H\\geq$4', '1.0\n$H\\geq$4']
    ov = ov.set_index('config').loc[order].reset_index()
    base = ov.netThroughput.iloc[0]
    cols = [C['cont'], C['d1'], C['d2'], C['m4'], C['m4']]

    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.7))
    ax = axes[0]
    x = np.arange(len(ov))
    ax.bar(x, ov.netThroughput, 0.62, color=cols, edgecolor='white', linewidth=0.5, zorder=3)
    for i, v in enumerate(ov.netThroughput):
        ax.text(i, v + 0.03, '%.3f' % v, ha='center', fontsize=6.5)
        if i > 0:
            ax.text(i, v - 0.055, '%+.1f%%' % (100 * (v / base - 1)), ha='center',
                    va='top', fontsize=6.8, color='white', fontweight='bold')
    ax.set_xticks(x); ax.set_xticklabels(lab, fontsize=7)
    ax.set_ylim(4.55, 4.98)
    ax.set_ylabel('Goodput (bit / complex symbol)')
    ax.set_title('(a) Continuous vs discrete entropy')
    tidy(ax)

    ax = axes[1]
    ax.bar(x, ov.wastePct, 0.62, color=cols, edgecolor='white', linewidth=0.5, zorder=3)
    for i, v in enumerate(ov.wastePct):
        ax.text(i, v + 0.12, '%.1f%%' % v, ha='center', fontsize=6.5)
    ax.set_xticks(x); ax.set_xticklabels(lab, fontsize=7)
    ax.set_ylabel('Frame waste (%)')
    ax.set_ylim(0, 10)
    ax.set_title('(b) Frame waste')
    tidy(ax)
    fig.suptitle('Cost of discretizing the shaping entropy  (V4, 30 dB)', y=1.03, fontsize=9)
    save(fig, 'Fig_Discrete_V4_30dB')


def fig_a3():
    b = pd.read_csv(os.path.join(T, 'V3_A3_bylevel_v4.csv'))
    s = pd.read_csv(os.path.join(T, 'V3_A3_endtoend_v4.csv')).iloc[0]
    lev = ['weak', 'moderate', 'strong', 'very_strong']
    b = b.set_index('level').loc[lev].reset_index()

    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.7))
    ax = axes[0]
    x = np.arange(4); w = 0.36
    ax.bar(x - w / 2, b.sur_ok_pct, w, color='#4DBBD5', edgecolor='white',
           linewidth=0.5, label='MI surrogate', zorder=3)
    ax.bar(x + w / 2, b.dec_ok_pct, w, color='#E64B35', edgecolor='white',
           linewidth=0.5, label='LDPC decoded', zorder=3)
    for i in range(4):
        ax.text(x[i], max(b.sur_ok_pct[i], b.dec_ok_pct[i]) + 2,
                '−%.1f pp' % (b.sur_ok_pct[i] - b.dec_ok_pct[i]), ha='center', fontsize=6.5)
    ax.set_xticks(x); ax.set_xticklabels(['weak', 'moderate', 'strong', 'v. strong'])
    ax.set_ylim(0, 112)
    ax.set_ylabel('Frame success rate (%)')
    ax.set_title('(a) Surrogate vs real decoding')
    ax.legend(frameon=False, loc='lower left', ncol=1)
    tidy(ax)

    ax = axes[1]
    ax.bar(x, b.netSurrogate, 0.36, color='#4DBBD5', edgecolor='white', linewidth=0.5,
           label='surrogate', zorder=3)
    ax.bar(x + 0.38, b.netDecoded, 0.36, color='#E64B35', edgecolor='white', linewidth=0.5,
           label='decoded', zorder=3)
    ax.set_xticks(x + 0.19); ax.set_xticklabels(['weak', 'moderate', 'strong', 'v. strong'])
    ax.set_ylabel('Goodput (bit / complex symbol)')
    ax.set_title('(b) Goodput under both criteria')
    ax.legend(frameon=False, loc='upper right')
    tidy(ax)
    fig.suptitle('End-to-end LDPC check  (V4, 30 dB; %d/%d frames usable, agreement %.1f%%)'
                 % (s['nUsable'], s['nFrames'], s['agreePct']), y=1.03, fontsize=8.5)
    save(fig, 'Fig_A3_endtoend_V4')


def fig_table5():
    d = pd.read_csv(os.path.join(HERE, '结果_V4_30dB', '..', '..', '..', '..', '修改V3', 'tables_V4',
                                 'V3_F10_fixedv_v4.csv')) if False else None
    p = os.path.join(T, 'V3_F10_fixedv_v4.csv')
    d = pd.read_csv(p)
    ov = d[d.level == 'overall']
    fig, ax = plt.subplots(figsize=(4.4, 2.6))
    x = np.arange(len(ov)); w = 0.36
    ax.bar(x - w / 2, ov.GRU_point, w, color='#F39B7F', edgecolor='white',
           linewidth=0.5, label='GRU point', zorder=3)
    ax.bar(x + w / 2, ov.GRU_BO, w, color='#E64B35', edgecolor='white',
           linewidth=0.5, label='GRU + back-off', zorder=3)
    for i in range(len(ov)):
        ax.text(x[i] + w / 2, ov.GRU_BO.iloc[i] + 0.03,
                '+%.1f%%' % (100 * (ov.GRU_BO.iloc[i] / ov.GRU_point.iloc[i] - 1)),
                ha='center', fontsize=6.5)
    ax.set_xticks(x)
    ax.set_xticklabels(['slow fading\n(main)', 'fixed v\n60 Hz', 'fixed v\n240 Hz'], fontsize=7)
    ax.set_ylim(4.5, 5.2)
    ax.set_ylabel('Goodput (bit / complex symbol)')
    ax.legend(frameon=False, loc='upper right')
    ax.set_title('Table 5 scenarios  (V4, 30 dB)')
    tidy(ax)
    save(fig, 'Fig_Table5_scenarios_V4')


if __name__ == '__main__':
    fig_discrete()
    fig_a3()
    fig_table5()
