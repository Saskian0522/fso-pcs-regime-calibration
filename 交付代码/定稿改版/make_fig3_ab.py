import os, sys

"""Regenerate the final two-panel Fig. 3 (a, b) from the archived ablation table."""
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman'],'mathtext.fontset':'stix','font.size':8.5,'axes.labelsize':9,'axes.titlesize':9,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':7.5,'axes.linewidth':0.8,'xtick.direction':'in','ytick.direction':'in','xtick.major.size':3.5,'ytick.major.size':3.5,'xtick.minor.size':2,'ytick.minor.size':2,'xtick.top':True,'ytick.right':True,'legend.frameon':True,'legend.framealpha':1.0,'legend.edgecolor':'0.55','legend.fancybox':False,'legend.handlelength':1.8,'savefig.dpi':600,'pdf.fonttype':42,'figure.facecolor':'white'})
GRAY, BLUE, ORANGE, RED, BLACK, GREEN, GOLD = '#8C8C8C', '#2F6DB5', '#E07B1A', '#C0392B', '#1A1A1A', '#3A9D75', '#B8860B'
LBLUE = '#9DC3E6'; LGRAY = '#BFBFBF'
B = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.55), gridspec_kw={'width_ratios':[1.05,1.0]})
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
abl = pd.read_csv(os.path.join(B, '修改V3', 'tables', 'ablation_18.csv'))
sty = {1: (LBLUE, 'o', '--'), 2: (ORANGE, 's', '-'), 3: (GREEN, '^', '-.')}
for L, (c, m, ls) in sty.items():
    s = abl[abl.L == L].sort_values('H')
    ax.errorbar(s.H, s.rmse, yerr=s.se, color=c, marker=m, ms=3.6, lw=1.1, ls=ls, mew=0.6, mec=BLACK, capsize=1.5, elinewidth=0.6, label='$L$=%d' % L, zorder=3)
sel = abl[abl.config == 'L2-H8'].iloc[0]
ax.axhline(sel.rmse, color='0.5', lw=0.7, ls=':')
ax.scatter([sel.H], [sel.rmse], s=110, marker='*', c=RED, edgecolors=BLACK, lw=0.5, zorder=5)
ax.annotate('L2-H8 (657)', (sel.H, sel.rmse), xytext=(20, 2.347), textcoords='data', fontsize=6.5, color=RED, arrowprops=dict(arrowstyle='-', color=RED, lw=0.6), zorder=6)
ax.set_xscale('log', base=2); ax.set_xticks([4,8,16,32,64,128]); ax.set_xticklabels([4,8,16,32,64,128])
ax.set_xlabel('Hidden units $H$'); ax.set_ylabel('Test RMSE (dB)'); ax.set_ylim(2.19, 2.375)
ax.set_title('(b) Architecture ablation (18 configs)', pad=3)
ax.grid(True, color='0.92', lw=0.5); ax.set_axisbelow(True)
ax.legend(loc='lower left', ncol=3, fontsize=6.5, handlelength=1.4, columnspacing=0.8)
fig.tight_layout(pad=0.4, w_pad=1.0)
outdir=os.path.join(B, '交付代码', '定稿改版', 'figs_unified')
os.makedirs(outdir, exist_ok=True)
out=os.path.join(outdir, 'Fig3')
fig.savefig(out+'.png', bbox_inches='tight', facecolor='white')
fig.savefig(out+'.pdf', bbox_inches='tight', facecolor='white')
plt.close(fig)
from PIL import Image
im=Image.open(out+'.png'); print(im.size, os.path.getsize(out+'.png'), os.path.getsize(out+'.pdf'))

