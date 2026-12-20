# -*- coding: utf-8 -*-
"""Regenerate Figs. 7 and 8 from the equal-average-power / symmetric-q results."""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

B = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(B, r"交付代码\定稿改版\figs_sym")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    'font.family': 'serif', 'font.serif': ['Times New Roman'], 'mathtext.fontset': 'stix',
    'font.size': 8.5, 'axes.labelsize': 9, 'axes.titlesize': 9,
    'xtick.labelsize': 8, 'ytick.labelsize': 8, 'legend.fontsize': 7.5,
    'axes.linewidth': 0.8, 'xtick.direction': 'in', 'ytick.direction': 'in',
    'xtick.major.size': 3.5, 'ytick.major.size': 3.5, 'xtick.minor.size': 2, 'ytick.minor.size': 2,
    'xtick.top': True, 'ytick.right': True, 'legend.frameon': True, 'legend.framealpha': 1.0,
    'legend.edgecolor': '0.55', 'legend.fancybox': False, 'legend.handlelength': 1.8,
    'savefig.dpi': 600, 'pdf.fonttype': 42, 'figure.facecolor': 'white'})

GRAY, BLUE, ORANGE, RED, BLACK, GREEN, GOLD = '#8C8C8C', '#2F6DB5', '#E07B1A', '#C0392B', '#1A1A1A', '#3A9D75', '#B8860B'


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + '.png'), bbox_inches='tight', facecolor='white')
    fig.savefig(os.path.join(OUT, name + '.pdf'), bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('saved', name)


def fig7():
    o = pd.read_csv(os.path.join(B, r"交付代码\09_口径统一\结果_sym\Major3_sym_overall540.csv")).iloc[0]
    p = pd.read_csv(os.path.join(B, r"交付代码\09_口径统一\结果_sym\Major3_sym_paired.csv")).iloc[0]
    n_pair = int(p['n'])
    fig, ax = plt.subplots(figsize=(4.2, 3.2))
    x = np.arange(2); w = 0.34
    pcs = [o.pcs_gp, p.pcs_gp]
    mcs = [o.mcs_gp, p.mcs_gp]
    ax.bar(x - w / 2, pcs, w, color=RED, edgecolor=BLACK, lw=0.5, label='Quasi-continuous PCS', zorder=3)
    ax.bar(x + w / 2, mcs, w, color=BLUE, edgecolor=BLACK, lw=0.5, label='Rate-capped MCS', zorder=3)
    top = max(max(pcs), max(mcs))
    for i in range(2):
        ax.text(x[i] - w / 2, pcs[i] + 0.05, '%.3f' % pcs[i], ha='center', fontsize=7.5)
        ax.text(x[i] + w / 2, mcs[i] + 0.05, '%.3f' % mcs[i], ha='center', fontsize=7.5)
        ax.text(x[i], max(pcs[i], mcs[i]) + 0.32, '+%.1f%%' % (100 * (pcs[i] / mcs[i] - 1)),
                ha='center', fontsize=8.5, color=BLACK, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(['Overall\n540 frames', 'Paired\n%d frames' % n_pair])
    ax.set_ylabel('Decoded goodput (bit/sym)')
    ax.set_ylim(0, top * 1.22 + 0.35)
    ax.legend(loc='upper center', ncol=2, fontsize=7)
    ax.yaxis.grid(True, color='0.92', lw=0.5)
    ax.set_axisbelow(True)
    fig.tight_layout(pad=0.3)
    save(fig, 'Fig7')
    print('  Fig7 gains: %.1f%% / %.1f%%' % (100 * (pcs[0] / mcs[0] - 1), 100 * (pcs[1] / mcs[1] - 1)))


def fig8():
    arms = pd.read_csv(os.path.join(B, r"修改V3\tables_V4\V3_M3_sym_arms.csv")).set_index('arm')
    eff = pd.read_csv(os.path.join(B, r"交付代码\09_口径统一\结果_sym\Major3_sym_decomp_effects.csv")).set_index('effect')['abs']
    cont = pd.read_csv(os.path.join(B, r"修改V3\tables_V4\V3_M3_sym_log.csv"))
    quant = pd.read_csv(os.path.join(B, r"修改V3\tables_V4\V3_M3_quant2_sym.csv"))
    cont = cont[cont.arm == 'cont_pcs'].copy()
    quant = quant[quant.arm == 'quant2_pcs'].copy()
    common = np.intersect1d(cont.frame.values, quant.frame.values)
    cont = cont[cont.frame.isin(common)].sort_values('frame')
    quant = quant[quant.frame.isin(common)].sort_values('frame')
    gran_gp = [float((cont.ok * cont.R).mean()), float((quant.ok * quant.R).mean())]
    fig, axes = plt.subplots(2, 2, figsize=(6.2, 4.9))
    a = arms.loc
    x = np.arange(2); w = 0.36

    # (a)
    ax = axes[0, 0]
    pcs = [a['pcs_nobo', 'goodput'], a['pcs_bo', 'goodput']]
    mcs = [a['mcs_nobo', 'goodput'], a['mcs_bo', 'goodput']]
    ax.bar(x - w / 2, pcs, w, color=RED, edgecolor=BLACK, lw=0.5, label='PCS', zorder=3)
    ax.bar(x + w / 2, mcs, w, color=BLUE, edgecolor=BLACK, lw=0.5, label='MCS', zorder=3)
    for i in range(2):
        ax.text(x[i] - w / 2, pcs[i] + 0.04, '%.3f' % pcs[i], ha='center', fontsize=7)
        ax.text(x[i] + w / 2, mcs[i] + 0.04, '%.3f' % mcs[i], ha='center', fontsize=7)
    ax.set_xticks(x); ax.set_xticklabels(['No back-off', 'With back-off'])
    ax.set_ylabel('Goodput (bit/sym)')
    ax.set_ylim(0, max(max(pcs), max(mcs)) * 1.22 + 0.2)
    ax.set_title('(a) 2×2 goodput', pad=3)
    ax.legend(loc='upper left', fontsize=7)
    ax.yaxis.grid(True, color='0.92', lw=0.5)
    ax.set_axisbelow(True)

    # (b)
    ax = axes[0, 1]
    g0, gm, gp = mcs[0], eff['method(MCS)'], eff['PCS_vs_MCS_BO']
    xs = np.arange(4)
    ax.bar(xs[0], g0, 0.6, color=GRAY, edgecolor=BLACK, lw=0.5, zorder=3)
    ax.bar(xs[1], g0, 0.6, color=GRAY, edgecolor=BLACK, lw=0.5, zorder=3)
    ax.bar(xs[1], gm, 0.6, bottom=g0, color=ORANGE, edgecolor=BLACK, lw=0.5, zorder=3)
    ax.bar(xs[2], g0, 0.6, color=GRAY, edgecolor=BLACK, lw=0.5, zorder=3)
    ax.bar(xs[2], gm, 0.6, bottom=g0, color=ORANGE, edgecolor=BLACK, lw=0.5, zorder=3)
    ax.bar(xs[2], gp, 0.6, bottom=g0 + gm, color=RED, edgecolor=BLACK, lw=0.5, zorder=3)
    ax.bar(xs[3], g0, 0.6, color=GRAY, edgecolor=BLACK, lw=0.5, zorder=3)
    ax.bar(xs[3], gm, 0.6, bottom=g0, color=ORANGE, edgecolor=BLACK, lw=0.5, zorder=3)
    ax.bar(xs[3], gp, 0.6, bottom=g0 + gm, color=RED, edgecolor=BLACK, lw=0.5, zorder=3)
    for i, v in enumerate([g0, g0 + gm, g0 + gm + gp, g0 + gm + gp]):
        ax.text(xs[i], v + 0.04, '%.3f' % v, ha='center', fontsize=7)
    ax.text(xs[1], g0 + gm + 0.3, '+%.3f' % gm, ha='center', fontsize=7.5, color=ORANGE, fontweight='bold')
    ax.text(xs[2], g0 + gm + gp + 0.3, '+%.3f' % gp, ha='center', fontsize=7.5, color=RED, fontweight='bold')
    ax.axhline(g0 + gm, color='0.4', lw=0.7, ls=':')
    ax.text(xs[3] + 0.35, g0 + gm, 'MCS BO\n%.3f' % (g0 + gm), fontsize=6.3, color='0.35', va='center')
    ax.set_xticks(xs); ax.set_xticklabels(['MCS\nno BO', '+method\n(MCS)', '+PCS\neffect', 'PCS\nBO'])
    ax.set_ylabel('Goodput (bit/sym)')
    ax.set_ylim(0, (g0 + gm + gp) * 1.18)
    ax.set_xlim(-0.6, 4.35)
    ax.set_title('(b) Gain bridge', pad=3)
    ax.yaxis.grid(True, color='0.92', lw=0.5)
    ax.set_axisbelow(True)

    # (c)
    ax = axes[1, 0]
    ps = [a['pcs_nobo', 'succPct'], a['pcs_bo', 'succPct']]
    ms = [a['mcs_nobo', 'succPct'], a['mcs_bo', 'succPct']]
    ax.bar(x - w / 2, ps, w, color=RED, edgecolor=BLACK, lw=0.5, label='PCS', zorder=3)
    ax.bar(x + w / 2, ms, w, color=BLUE, edgecolor=BLACK, lw=0.5, label='MCS', zorder=3)
    for i in range(2):
        ax.text(x[i] - w / 2, ps[i] + 0.8, '%.1f%%' % ps[i], ha='center', fontsize=7)
        ax.text(x[i] + w / 2, ms[i] + 0.8, '%.1f%%' % ms[i], ha='center', fontsize=7)
    ax.set_xticks(x); ax.set_xticklabels(['No back-off', 'With back-off'])
    ax.set_ylabel('Success rate (%)')
    ax.set_ylim(0, max(max(ps), max(ms)) * 1.18 + 2)
    ax.set_title('(c) Reliability', pad=3)
    ax.legend(loc='upper left', fontsize=7)
    ax.yaxis.grid(True, color='0.92', lw=0.5)
    ax.set_axisbelow(True)

    # (d) independent controls: equal-rate and granularity runs, not additive with (a)-(c)
    ax = axes[1, 1]
    shape_gp = [float(a['shape_pcs', 'goodput']), float(a['shape_mcs', 'goodput'])]
    vals = shape_gp + gran_gp
    xs = np.array([0.0, 1.0, 2.5, 3.5])
    colors = [RED, BLUE, ORANGE, GREEN]
    ax.bar(xs, vals, 0.62, color=colors, edgecolor=BLACK, lw=0.5, zorder=3)
    for x, v in zip(xs, vals):
        ax.text(x, v + 0.035, '%.3f' % v, ha='center', fontsize=7)
    ax.axvline(1.75, color='0.55', lw=0.6, ls='--', zorder=1)
    ax.set_xticks(xs)
    ax.set_xticklabels(['PCS', 'MCS', 'continuous', 'quantized'], fontsize=7)
    ax.set_ylabel('Goodput (bit/sym)')
    ax.set_ylim(0, max(vals) * 1.30)
    ax.set_xlim(-0.6, 4.1)
    ax.text(0.25, 0.92, 'equal rate\n(n=408)', transform=ax.transAxes, ha='center', va='center',
            fontsize=6.4, color='0.35')
    ax.text(0.77, 0.92, 'granularity\n(n=314)', transform=ax.transAxes, ha='center', va='center',
            fontsize=6.4, color='0.35')
    ax.set_title('(d) Independent controls', pad=3)
    ax.yaxis.grid(True, color='0.92', lw=0.5)
    ax.set_axisbelow(True)
    fig.tight_layout(pad=0.4, w_pad=1.0, h_pad=1.2)
    save(fig, 'Fig8')


# Final Fig. 8 artwork was subsequently restyled; the authoritative files are in
# figures_final/. This script regenerates final Fig. 7 only.
if __name__ == '__main__':
    fig7()
