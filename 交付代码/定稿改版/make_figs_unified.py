# -*- coding: utf-8 -*-
"""统一重绘论文图 1–9（Times New Roman、黑框白底、刻度朝内、统一配色）。
图 4/5 用 rerun_v4 按表 3 口径重算；其余图直接读结果 CSV。"""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
import matplotlib.image as mpimg

B = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(B, r"交付代码\09_口径统一")
sys.path.insert(0, HERE)
import rerun_v4 as R

OUT = os.path.join(B, r"交付代码\定稿改版\figs_unified")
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
LBLUE, LGRAY = '#9DC3E6', '#BFBFBF'


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + '.png'), bbox_inches='tight', facecolor='white')
    fig.savefig(os.path.join(OUT, name + '.pdf'), bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('saved', name)


# ============================================================ Fig. 1 系统框图
def fig1():
    PS_DIR = r"F:\GRU-BO实验相关材料\GRU-BO-PCS代码+结果\1028组会修改"
    BLK = '#1A1A1A'
    fig, ax = plt.subplots(figsize=(7.1, 3.95))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis('off')

    def box(x, y, w, h, text, fc='white', ec=BLK, fs=6.2, lw=0.8, weight='normal'):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.6',
                                    fc=fc, ec=ec, lw=lw))
        ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, color=BLK, fontweight=weight)

    def arr(p1, p2, color=BLK, lw=0.9, ls='-'):
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle='-|>', mutation_scale=7, color=color,
                                     lw=lw, linestyle=ls, shrinkA=1, shrinkB=1))

    fs_t = 7.2
    # (a) Transmitter
    ax.text(2, 97, '(a) Transmitter', fontsize=fs_t, fontweight='bold')
    box(2.5, 86, 14, 6, 'Bits')
    box(2.5, 73, 14, 9, 'MB-shaped DM\n($H^*$ from feedback)', fc='#FDECEA', ec=RED, weight='bold')
    box(2.5, 61, 14, 8, 'LDPC FEC\n($r_{\\mathrm{FEC}}=5/6$)')
    box(2.5, 50, 14, 6, 'QAM map')
    arr((9.5, 86), (9.5, 82.2)); arr((9.5, 73), (9.5, 69.2)); arr((9.5, 61), (9.5, 56.2))

    # (b) Channel
    ax.text(21, 97, '(b) Turbulent channel', fontsize=fs_t, fontweight='bold')
    ax.add_patch(FancyBboxPatch((21, 66), 13, 28, boxstyle='round,pad=0.2,rounding_size=1.0',
                                fc='#FAFAFA', ec='#6E6E6E', lw=0.7))
    ax.text(27.5, 91.3, 'phase screens', ha='center', fontsize=5.6, color=GREEN, style='italic')
    r0s = ['$r_0$=20 mm', '$r_0$=5 mm', '$r_0$=2 mm', '$r_0$=1 mm']
    for i in range(4):
        py = 70.5 + (3 - i) * 4.9
        ax.imshow(mpimg.imread(os.path.join(PS_DIR, f'ps_{i+1}.png')), extent=[22, 27, py, py + 3.9],
                  aspect='auto', zorder=3)
        ax.text(27.6, py + 1.95, r0s[i], ha='left', va='center', fontsize=5.2, color=GREEN)
    box(21, 57, 13, 5.5, 'SMF coupling', ec=GREEN, fs=6)
    box(21, 49, 13, 5.5, 'AWGN (eq. SNR)', ec=GREEN, fs=6)
    arr((27.5, 66), (27.5, 62.7), GREEN); arr((27.5, 57), (27.5, 54.7), GREEN)
    # Tx -> channel; channel -> Rx
    arr((16.5, 53), (20.8, 53), BLK, 1.0)
    arr((34, 51.7), (40.5, 51.7), GREEN, 1.0); arr((40.5, 51.7), (40.5, 88), GREEN, 1.0)
    arr((40.5, 88), (46.8, 88), GREEN, 1.0)

    # (c) Receiver
    ax.text(47, 97, '(c) Receiver', fontsize=fs_t, fontweight='bold')
    box(47, 84, 17.5, 8, 'SNR measure + buffer\n$W$=10', ec=BLUE, fc='#EAF2FB')
    box(52.5, 70, 12, 9, 'Lightweight GRU\npredictor (replaceable)', fc='#FDECEA', ec=RED, weight='bold', fs=5.8)
    arr((58.5, 84), (58.5, 79.2), BLUE, 1.0)
    # buffer -> W=10 window (dashed blue)
    arr((49.5, 84), (49.5, 48.3), BLUE, 0.8, ls='--')

    # Callout
    ax.add_patch(FancyBboxPatch((43.5, 26), 55, 39.5, boxstyle='round,pad=0.2,rounding_size=0.8',
                                fill=False, ec=RED, lw=0.8, ls='--'))
    ax.text(44.5, 61.8, 'GRU predictor internal structure', fontsize=6.2, color=RED, fontweight='bold')
    arr((54, 70), (47, 65.8), RED, 0.7, ls='--'); arr((63, 70), (70, 65.8), RED, 0.7, ls='--')
    box(45.5, 40, 7.5, 8, '$W$=10', fc='#EAF2FB', ec=BLUE, fs=6.2)
    arr((53.2, 44), (54.8, 44), RED)
    box(55, 40, 6.5, 8, 'GRU-1\n$h$=8', fc='#FADBD8', ec=RED, fs=5.8)
    arr((61.7, 44), (63.3, 44), RED)
    box(63.5, 40, 6.5, 8, 'GRU-2\n$h$=8', fc='#FADBD8', ec=RED, fs=5.8)
    arr((70.2, 44), (71.8, 44), RED)
    box(72, 40, 4.5, 8, 'FC', fc='#FDECEA', ec=RED, fs=6.2)
    arr((76.7, 44), (78.3, 44), RED)
    box(78.5, 40, 8, 8, '$\\mu$\n(5-seed mean)', fc='#FDECEA', ec=RED, fs=5.0)
    arr((86.7, 44), (88.3, 44), RED)
    box(88.5, 39, 9.5, 10, '$\\gamma_{\\mathrm{th}}(t)=\\mu(t)-m_q(t)$\n$m_q(\\ell)$: per-regime quantile',
        fc='#FDECEA', ec=RED, fs=3.9)
    box(88.5, 27.5, 9.5, 8, 'offline rate table\n$\\gamma_{\\mathrm{th}}\\to H^*, R$', fc='#F4F1E8', ec=GOLD, fs=5.0)
    arr((93.2, 39), (93.2, 35.7), RED, 0.8)
    box(88.5, 17, 9.5, 7, '$z^{-1}$  one-frame\ndelay', fc='#FFF8E1', ec=GOLD, fs=5.0)
    arr((93.2, 26), (93.2, 24.2), GOLD, 1.0)
    # feedback loop (left of everything, into the DM block)
    arr((93.2, 17), (93.2, 11.5), GOLD, 1.1); ax.plot([93.2, 1.0], [11.5, 11.5], color=GOLD, lw=1.1)
    ax.plot([1.0, 1.0], [11.5, 77.5], color=GOLD, lw=1.1); arr((1.0, 77.5), (2.3, 77.5), GOLD, 1.1)
    ax.text(46, 12.6, '$H^*$ for frame $t$, decided at $t-1$', ha='center', color=GOLD, fontsize=5.8, style='italic')
    # legend
    items = [(BLK, 'forward data'), (GREEN, 'channel internal'), (RED, 'prediction (proposed)'),
             (GOLD, 'control feedback'), (BLUE, 'measurement')]
    x0 = 1.5
    for k, (c, t) in enumerate(items):
        xx = x0 + k * 15.3
        ax.plot([xx, xx + 2.2], [3.2, 3.2], color=c, lw=1.4)
        ax.text(xx + 2.8, 3.2, t, fontsize=5.5, va='center')
    save(fig, 'Fig1')


# ============================================================ Fig. 2 可达速率表
def fig2():
    # 与原图相同口径：每种阶数取终值最接近 log2(M) 的配置的 MI 曲线；包络 hAch_coarse；拟合系数 etaM
    Sg, MI, env = R.Sg, R.MI, R.G['hAch_coarse'].ravel()
    eta = float(R.G['etaM'].ravel()[0]); hmin = 2.0
    ms = np.unique(R.MS.astype(int))
    rows = {M: int(np.argmin(np.abs(MI[:, -1] - np.log2(M)))) for M in ms}
    g = Sg
    cols = {4: BLUE, 16: GREEN, 64: ORANGE, 256: RED}
    fig, ax = plt.subplots(figsize=(5.5, 3.9))
    def draw(a, lw=1.0, markers=False):
        for M in ms:
            a.plot(g, MI[rows[M], :], color=cols[M], lw=1.3 * lw, zorder=3)
        a.plot(g, env, color=BLACK, lw=2.4 * lw, zorder=4)
        lin = 10 ** (g / 10)
        a.plot(g, 0.92 * np.log2(1 + lin), color=GRAY, lw=1.3 * lw, ls='--', zorder=2)
        a.plot(g, eta * np.log2(1 + lin), color=BLUE, lw=1.3 * lw, ls=':', zorder=2)
        a.axhline(hmin, color=GOLD, lw=1.3 * lw, ls='-.', zorder=1)
    draw(ax)
    for M in ms:
        ax.plot([], [], color=cols[M], lw=1.3, label='%d-QAM' % M)
    ax.plot([], [], color=BLACK, lw=2.4, label='envelope $h_{\\mathrm{ach}}$ (BMC-MC)')
    ax.plot([], [], color=GRAY, lw=1.3, ls='--', label=r'Shannon $0.92\log_2(1+\gamma)$')
    ax.plot([], [], color=BLUE, lw=1.3, ls=':', label=r'fitted $%.3f\log_2(1+\gamma)$' % eta)
    ax.plot([], [], color=GOLD, lw=1.3, ls='-.', label='$H_{\\min}=2$ (4-QAM floor)')
    g0 = -2.15
    ax.axvline(g0, color=GOLD, lw=0.8, ls=':', zorder=1)
    ax.annotate('$R_{\\mathrm{ach}}=0$ at %.2f dB' % g0, xy=(g0, hmin), xytext=(1.0, 3.1), fontsize=7, color=GOLD,
                arrowprops=dict(arrowstyle='->', color=GOLD, lw=0.8))
    ax.set_xlim(-6, 26); ax.set_ylim(0, 8.4)
    ax.set_xlabel('Effective SNR $\\gamma$ (dB)'); ax.set_ylabel('Achievable entropy (bit/complex symbol)')
    ax.legend(loc='lower right', fontsize=6.6)
    axins = ax.inset_axes([0.11, 0.56, 0.34, 0.36])
    draw(axins, 0.85)
    axins.set_xlim(0, 5); axins.set_ylim(0.85, 2.2); axins.set_title('zoom: 0–5 dB', fontsize=6.5, pad=2)
    axins.tick_params(labelsize=6, top=False, right=False); axins.set_yticks([1.0, 1.5, 2.0])
    ax.add_patch(Rectangle((0, 0.85), 5, 1.35, fill=False, ec='0.6', lw=0.6, ls='--', zorder=1))
    save(fig, 'Fig2')
    print('  Fig2 eta=%.4f hmin=%.2f env@26dB=%.3f' % (eta, hmin, env[-1]))


# ============================================================ Fig. 3 预测器选型
def fig3():
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.55), gridspec_kw={'width_ratios': [1.05, 1.0]})
    ax = axes[0]
    names = ['KF (1st)', 'Persist.', 'Linear AR', 'AR-KF', 'GRU']
    vals = [2.816, 2.816, 2.545, 2.547, 2.214]
    cols = [LGRAY, LGRAY, LBLUE, LBLUE, RED]
    ax.bar(range(5), vals, 0.62, color=cols, edgecolor=BLACK, lw=0.5, zorder=3)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.03, '%.3f' % v, ha='center', fontsize=6.8)
    ax.set_xticks(range(5)); ax.set_xticklabels(names, rotation=20, ha='right', fontsize=6.8)
    ax.set_ylabel('Test RMSE (dB)'); ax.set_ylim(2.0, 2.95)
    ax.set_title('(a) Predictor comparison', pad=3)
    ax.yaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)

    ax = axes[1]
    abl = pd.read_csv(os.path.join(B, r"修改V3\tables\ablation_18.csv"))
    sty = {1: (LBLUE, 'o', '--'), 2: (ORANGE, 's', '-'), 3: (GREEN, '^', '-.')}
    for L, (c, m, ls) in sty.items():
        q = abl[abl.L == L].sort_values('H')
        ax.errorbar(q.H, q.rmse, yerr=q.se, color=c, marker=m, ms=3.6, lw=1.1, ls=ls, mew=0.6, mec=BLACK,
                    capsize=1.5, elinewidth=0.6, label='$L$=%d' % L, zorder=3)
    sel = abl[abl.config == 'L2-H8'].iloc[0]
    ax.axhline(sel.rmse, color='0.5', lw=0.7, ls=':')
    ax.scatter([sel.H], [sel.rmse], s=110, marker='*', c=RED, edgecolors=BLACK, lw=0.5, zorder=5)
    ax.annotate('L2-H8 (657)', (sel.H, sel.rmse), xytext=(20, 2.347), textcoords='data', fontsize=6.5,
                color=RED, arrowprops=dict(arrowstyle='-', color=RED, lw=0.6), zorder=6)
    ax.set_xscale('log', base=2); ax.set_xticks([4, 8, 16, 32, 64, 128]); ax.set_xticklabels([4, 8, 16, 32, 64, 128])
    ax.set_xlabel('Hidden units $H$'); ax.set_ylabel('Test RMSE (dB)'); ax.set_ylim(2.19, 2.375)
    ax.set_title('(b) Architecture ablation (18 configs)', pad=3)
    ax.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
    ax.legend(loc='lower left', ncol=3, fontsize=6.5, handlelength=1.4, columnspacing=0.8)
    fig.tight_layout(pad=0.4, w_pad=1.0)
    save(fig, 'Fig3')


# ============================================================ 闭环数据（表 3 口径）
S = R.S
mu = S['muTe'].ravel() + 5; tt = S['trueTe'].ravel() + 5
pe = S['persTe'].ravel() + 5; lid = S['lidTe'].ravel().astype(int); imp = S['impTe'].ravel().astype(int)
muV = S['muVa'].ravel() + 5; ttV = S['trueVa'].ravel() + 5; lidV = S['lidVa'].ravel().astype(int)
m_lv = {k: float(np.quantile((muV - ttV)[lidV == k], 0.90)) for k in range(1, 5)}


def closure(gamma, fixed=None):
    n = len(tt); net = np.zeros(n); hard = np.zeros(n); flo = np.zeros(n); un = np.zeros(n); vio = np.zeros(n)
    for i in range(n):
        if tt[i] < R.HARD:
            hard[i] = 1; continue
        if R.IDX[R.jgrid(tt[i])] < 0:
            flo[i] = 1; continue
        i2 = fixed if fixed is not None else R.IDX[R.jgrid(gamma[i])]
        if i2 is None or i2 < 0:
            un[i] = 1; continue
        if float(np.interp(tt[i], R.Sg, R.MI[i2], left=0, right=R.MI[i2, -1])) + 1e-9 >= R.RS[i2]:
            net[i] = R.RS[i2]
        else:
            vio[i] = 1
    return net, hard, flo, un, vio


FIX60 = int(np.argmin(np.abs(R.RS - (6.0 - (1 - R.R_FEC) * 8)) + 10 * (R.MS != 256)))
gam = {'Fixed': None, 'Persistence': pe - R.MARGIN, 'GRU point': mu - R.MARGIN,
       'GRU+back-off': np.array([mu[i] - m_lv[lid[i]] for i in range(len(mu))]), 'Genie': tt - R.MARGIN}
RES = {k: closure(v, FIX60 if k == 'Fixed' else None) for k, v in gam.items()}
NET0 = {k: RES[k][0] for k in RES}
print('\n== Table-3 口径复核 ==')
for k in RES:
    net, hard, flo, un, vio = RES[k]
    print('  %-12s goodput %.3f  fail %.2f%%  waste %.2f%%  withheld %.2f%%  floor %.2f%%' % (
        k, net.mean(), 100 * (hard + flo + un + vio).mean(), 100 * vio.mean(), 100 * un.mean(), 100 * flo.mean()))
print('  per-regime back-off:', [round(NET0['GRU+back-off'][lid == k].mean(), 3) for k in range(1, 5)])
print('  margins q=0.90:', {k: round(v, 3) for k, v in m_lv.items()})


# ============================================================ Fig. 4 四档吞吐
def fig4():
    LV = ['weak', 'moderate', 'strong', 'very strong']
    LVK = {'weak': 'weak', 'moderate': 'moderate', 'strong': 'strong', 'very strong': 'very_strong'}
    NET = {'Fixed': NET0['Fixed'], 'Persistence': NET0['Persistence'], 'GRU': NET0['GRU point'],
           'GRU-BO': NET0['GRU+back-off'], 'Genie': NET0['Genie']}
    ci = R.cluster_ci(NET, lid, imp, B=4000, seed=20261124).set_index(['level', 'method'])
    keys = ['Fixed', 'Persistence', 'GRU', 'GRU-BO', 'Genie']
    cols = [GRAY, BLUE, ORANGE, RED, BLACK]
    fig, axes = plt.subplots(2, 2, figsize=(6.0, 4.1))
    for ax, lv, k in zip(axes.ravel(), LV, range(1, 5)):
        means = [NET[m][lid == k].mean() for m in keys]
        lo = [max(0.0, means[j] - ci.loc[(LVK[lv], m), 'ci_lo']) for j, m in enumerate(keys)]
        hi = [max(0.0, ci.loc[(LVK[lv], m), 'ci_hi'] - means[j]) for j, m in enumerate(keys)]
        ax.bar(range(5), means, 0.64, color=cols, edgecolor=BLACK, lw=0.5, zorder=3)
        ax.errorbar(range(5), means, yerr=[lo, hi], fmt='none', ecolor=BLACK, elinewidth=0.7, capsize=2, zorder=4)
        top = max(v + h for v, h in zip(means, hi))
        for j, v in enumerate(means):
            ax.text(j, v + hi[j] + 0.045 * top, '%.2f' % v, ha='center', va='bottom', fontsize=6.8)
        ax.set_title('(%s) %s' % ('abcd'[k - 1], lv), pad=3)
        ax.set_xticks(range(5)); ax.set_xticklabels(['Fixed', 'Persist.', 'GRU', 'Back-off', 'Genie'], fontsize=7)
        ax.set_ylabel('Goodput (bit/sym)'); ax.set_ylim(0, top * 1.30)
        ax.yaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
        print('  Fig4 %s: %s' % (lv, [round(x, 3) for x in means]))
    fig.tight_layout(pad=0.4, w_pad=0.8, h_pad=1.0)
    save(fig, 'Fig4')


# ============================================================ Fig. 5 失败构成
def fig5():
    rows = []
    for k in ['GRU point', 'GRU+back-off']:
        net, hard, flo, un, vio = RES[k]
        rows.append([100 * flo.mean(), 100 * vio.mean(), 100 * un.mean()])
    r = np.array(rows)
    print('  Fig5 [floor, wasted, withheld]:', np.round(r, 2).tolist(), 'total', np.round(r.sum(1), 2).tolist())
    fig, ax = plt.subplots(figsize=(3.6, 3.1))
    x = [0, 1]; w = 0.5
    ax.bar(x, r[:, 0], w, label='Entropy floor', color=GRAY, edgecolor=BLACK, lw=0.5, zorder=3)
    ax.bar(x, r[:, 1], w, bottom=r[:, 0], label='Over-selection (wasted)', color=RED, edgecolor=BLACK, lw=0.5, zorder=3)
    ax.bar(x, r[:, 2], w, bottom=r[:, 0] + r[:, 1], label='Withheld (no feasible rate)', color=LBLUE, edgecolor=BLACK,
           lw=0.5, zorder=3)
    for i in range(2):
        y0 = 0
        for arr_, col in [(r[:, 0], 'white'), (r[:, 1], 'white'), (r[:, 2], 'black')]:
            if arr_[i] > 1.2:
                ax.text(x[i], y0 + arr_[i] / 2, '%.1f' % arr_[i], ha='center', va='center', fontsize=7, color=col)
            y0 += arr_[i]
        ax.text(x[i], y0 + 0.7, 'Total %.1f%%' % r[i].sum(), ha='center', fontsize=7.2)
    ax.set_xticks(x); ax.set_xticklabels(['GRU point', 'GRU+back-off\n(calibrated)'])
    ax.set_ylabel('Failure composition (%)'); ax.set_ylim(0, r.sum(1).max() * 1.28)
    ax.set_xlim(-0.6, 1.6)
    ax.legend(loc='upper right', fontsize=6.8)
    ax.yaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
    fig.tight_layout(pad=0.3)
    save(fig, 'Fig5')


# ============================================================ Fig. 6 判据偏差
def fig6():
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.8))
    ax = axes[0]
    bl = pd.read_csv(os.path.join(B, r"修改V3\tables_V4\V3_A3_bylevel_v4.csv"))
    ax.fill_between([0, 100], [0, 100], [100, 100], color='#FBE9E7', lw=0, zorder=1)
    ax.plot([0, 100], [0, 100], 'k--', lw=1.0, label='$y=x$ (no bias)', zorder=2)
    nm = ['weak', 'moderate', 'strong', 'v. strong']
    offs = [(8, 5), (8, 3), (8, 3), (8, 3)]
    for k in range(4):
        d, s = bl.dec_ok_pct[k], bl.sur_ok_pct[k]
        ax.scatter([d], [s], s=42, color=RED, edgecolors=BLACK, lw=0.5, zorder=5)
        ax.annotate('%s (%+.0f pp)' % (nm[k], s - d), (d, s), textcoords='offset points', xytext=offs[k], fontsize=6.8)
    ax.set_xlim(0, 100); ax.set_ylim(0, 100)
    ax.set_xlabel('Decoded frame success (%)'); ax.set_ylabel('Surrogate frame success (%)')
    ax.set_title('(a) Surrogate vs. decoded', pad=4)
    ax.legend(loc='lower right')
    ax.grid(True, color='0.94', lw=0.45); ax.set_axisbelow(True)

    ax = axes[1]
    tb = pd.read_csv(os.path.join(HERE, '结果_20dB', 'table_bias_perregime.csv'))
    ax.axvspan(0.26, 0.67, color='#FBE9E7', lw=0, zorder=1)
    ax.plot(tb.delta, tb.point, '-', color=ORANGE, lw=1.4, marker='s', ms=3.4, mec=BLACK, mew=0.4,
            label='GRU point', zorder=3)
    ax.plot(tb.delta, tb.BO, '-', color=RED, lw=1.4, marker='o', ms=3.4, mec=BLACK, mew=0.4,
            label='GRU + back-off', zorder=4)
    yl = ax.get_ylim()
    ax.text(0.465, yl[0] + 0.05 * (yl[1] - yl[0]), 'measured\n0.26–0.67 dB', ha='center', fontsize=6.2, color='#8E3B20')
    ax.set_xlabel(r'Criterion bias $\delta$ (dB);  $\delta>0$: optimistic')
    ax.set_ylabel('Goodput (bit/sym)')
    ax.set_title('(b) Sensitivity to criterion bias', pad=4)
    ax.legend(loc='lower left')
    ax.grid(True, color='0.94', lw=0.45); ax.set_axisbelow(True)
    fig.tight_layout(pad=0.4, w_pad=1.5)
    save(fig, 'Fig6')


# ============================================================ Fig. 7 译码吞吐
def fig7():
    o = pd.read_csv(os.path.join(HERE, '结果_valselect', 'Major3_overall540.csv')).iloc[0]
    p = pd.read_csv(os.path.join(HERE, '结果_valselect', 'Major3_paired454.csv')).iloc[0]
    fig, ax = plt.subplots(figsize=(4.2, 3.2))
    x = np.arange(2); w = 0.34
    pcs = [o.pcs_gp, p.pcs_gp]; mcs = [o.mcs_gp, p.mcs_gp]
    ax.bar(x - w / 2, pcs, w, color=RED, edgecolor=BLACK, lw=0.5, label='Quasi-continuous PCS', zorder=3)
    ax.bar(x + w / 2, mcs, w, color=BLUE, edgecolor=BLACK, lw=0.5, label='Rate-capped MCS', zorder=3)
    for i in range(2):
        ax.text(x[i] - w / 2, pcs[i] + 0.05, '%.3f' % pcs[i], ha='center', fontsize=7.5)
        ax.text(x[i] + w / 2, mcs[i] + 0.05, '%.3f' % mcs[i], ha='center', fontsize=7.5)
        ax.text(x[i], max(pcs[i], mcs[i]) + 0.32, '+%.1f%%' % (100 * (pcs[i] / mcs[i] - 1)), ha='center',
                fontsize=8.5, color=BLACK, fontweight='bold')
    ax.set_xticks(x); ax.set_xticklabels(['Overall\n540 frames', 'Paired\n454 frames'])
    ax.set_ylabel('Decoded goodput (bit/sym)'); ax.set_ylim(0, 3.5)
    ax.legend(loc='upper center', ncol=2, fontsize=7)
    ax.yaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
    fig.tight_layout(pad=0.3)
    save(fig, 'Fig7')
    print('  Fig7 gains: %.1f%% / %.1f%%' % (100 * (pcs[0] / mcs[0] - 1), 100 * (pcs[1] / mcs[1] - 1)))


# ============================================================ Fig. 8 四臂消融
def fig8():
    arms = pd.read_csv(os.path.join(B, r"修改V3\tables_V4\V3_M3_arms.csv")).set_index('arm')
    eff = pd.read_csv(os.path.join(HERE, '结果_valselect', 'Major3_decomp_effects.csv')).set_index('effect')['abs']
    fig, axes = plt.subplots(2, 2, figsize=(6.2, 4.9))
    a = arms.loc
    x = np.arange(2); w = 0.36
    # (a)
    ax = axes[0, 0]
    pcs = [a['pcs_nobo', 'goodput'], a['pcs_bo', 'goodput']]; mcs = [a['mcs_nobo', 'goodput'], a['mcs_bo', 'goodput']]
    ax.bar(x - w / 2, pcs, w, color=RED, edgecolor=BLACK, lw=0.5, label='PCS', zorder=3)
    ax.bar(x + w / 2, mcs, w, color=BLUE, edgecolor=BLACK, lw=0.5, label='MCS', zorder=3)
    for i in range(2):
        ax.text(x[i] - w / 2, pcs[i] + 0.04, '%.3f' % pcs[i], ha='center', fontsize=7)
        ax.text(x[i] + w / 2, mcs[i] + 0.04, '%.3f' % mcs[i], ha='center', fontsize=7)
    ax.set_xticks(x); ax.set_xticklabels(['No back-off', 'With back-off'])
    ax.set_ylabel('Goodput (bit/sym)'); ax.set_ylim(0, 2.7)
    ax.set_title('(a) 2×2 goodput', pad=3); ax.legend(loc='upper left', fontsize=7)
    ax.yaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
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
    ax.set_ylabel('Goodput (bit/sym)'); ax.set_ylim(0, 2.75); ax.set_xlim(-0.6, 3.9)
    ax.set_title('(b) Gain bridge', pad=3)
    ax.yaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
    # (c)
    ax = axes[1, 0]
    ps = [a['pcs_nobo', 'succPct'], a['pcs_bo', 'succPct']]; ms = [a['mcs_nobo', 'succPct'], a['mcs_bo', 'succPct']]
    ax.bar(x - w / 2, ps, w, color=RED, edgecolor=BLACK, lw=0.5, label='PCS', zorder=3)
    ax.bar(x + w / 2, ms, w, color=BLUE, edgecolor=BLACK, lw=0.5, label='MCS', zorder=3)
    for i in range(2):
        ax.text(x[i] - w / 2, ps[i] + 0.8, '%.1f%%' % ps[i], ha='center', fontsize=7)
        ax.text(x[i] + w / 2, ms[i] + 0.8, '%.1f%%' % ms[i], ha='center', fontsize=7)
    ax.set_xticks(x); ax.set_xticklabels(['No back-off', 'With back-off'])
    ax.set_ylabel('Success rate (%)'); ax.set_ylim(0, 65)
    ax.set_title('(c) Reliability', pad=3); ax.legend(loc='upper left', fontsize=7)
    ax.yaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
    # (d)
    ax = axes[1, 1]
    items = [('Method\n(MCS)', eff['method(MCS)'], ORANGE, 28.6), ('Shaping', eff['shaping'], RED, 42.5),
             ('Granularity', eff['granularity'], BLUE, -2.5), ('Residual', eff['residual'], GRAY, 31.4)]
    ys = np.arange(4)[::-1]
    for y, (nm, v, c, pc) in zip(ys, items):
        ax.barh(y, v, 0.6, color=c, edgecolor=BLACK, lw=0.5, zorder=3)
        ax.text((v + 0.01) if v >= 0 else 0.012, y, '%+.3f\n(%.1f%%)' % (v, pc), va='center',
                ha='left', fontsize=6.8)
    ax.axvline(0, color=BLACK, lw=0.8)
    ax.set_yticks(ys); ax.set_yticklabels([i[0] for i in items])
    ax.set_xlabel('Contribution (bit/sym)'); ax.set_xlim(-0.06, 0.37)
    ax.set_title('(d) Share of total (+%.3f)' % eff['total(MCS_noBO->PCS_BO)'], pad=3)
    ax.xaxis.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
    fig.tight_layout(pad=0.4, w_pad=1.0, h_pad=1.2)
    save(fig, 'Fig8')


# ============================================================ Fig. 9 可靠性–有效性前沿
def fig9():
    bl = pd.read_csv(os.path.join(HERE, '结果_20dB', 'Table_conformal_bylevel.csv'))
    cf = pd.read_csv(os.path.join(HERE, '结果_20dB', 'Table_conformal.csv'))
    per = bl[(bl['mode'] == 'per-regime') & (bl['level'] == 'overall')].sort_values('alpha')
    glo = cf[cf['mode'] == 'global'].sort_values('alpha')
    sig = cf[cf['mode'] == 'sigma'].sort_values('alpha')
    fig, ax = plt.subplots(figsize=(3.9, 3.2))
    ax.plot(glo.failPct, glo.goodput, 's--', color=BLUE, ms=4, mfc='white', mew=0.8, lw=1.2, label='Global margin', zorder=3)
    ax.plot(sig.failPct, sig.goodput, 'o-', color=ORANGE, ms=4, mfc='white', mew=0.8, lw=1.2,
            label=r'$\sigma$-normalized', zorder=3)
    ax.plot(per.failPct, per.goodput, '^-', color=GREEN, ms=5, mfc=GREEN, mew=0.6, lw=1.6, label='Per-regime (proposed)', zorder=4)
    for _, rr in per.iterrows():
        ax.annotate('%d%%' % (rr.alpha * 100), (rr.failPct, rr.goodput), textcoords='offset points',
                    xytext=(5, -9), fontsize=6.3, color=GREEN, fontweight='bold')
    ax.set_xlabel('Frame failure rate (%)'); ax.set_ylabel('Goodput (bit/sym)')
    ax.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
    ax.legend(loc='lower left', fontsize=6.8)
    fig.tight_layout(pad=0.3)
    save(fig, 'Fig9')


# Final Fig. 1, Fig. 7 and Fig. 8 artwork was subsequently finalized separately;
# see figures_final/ and the README. This script regenerates final-styled Figs. 2-6 and 9.
if __name__ == '__main__':
    fig2(); fig3(); fig4(); fig5(); fig6(); fig9()
