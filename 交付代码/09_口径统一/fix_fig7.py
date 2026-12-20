# -*- coding: utf-8 -*-
"""按 V3_A3_bylevel_v4.csv 修正图7 与相关数字。"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import docx
from docx.oxml.ns import qn

FIG = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\09_口径统一\结果_20dB\figs"
P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261127.docx"

# ---- 重画散点（用 CSV 值）----
LV = ['weak', 'moderate', 'strong', 'v. strong']
SUR = np.array([92.963, 85.714, 70.000, 43.860])
DEC = np.array([52.593, 67.568, 42.105, 16.959])
POS = {'weak': (-13, 2, 'right'), 'moderate': (9, 8, 'left'),
       'strong': (-13, 6, 'right'), 'v. strong': (13, -2, 'left')}
plt.rcParams.update({'font.family': 'Arial', 'font.size': 8.4, 'axes.labelsize': 9.2,
                     'axes.titlesize': 9.0, 'xtick.labelsize': 8, 'ytick.labelsize': 8.2,
                     'legend.fontsize': 7.2, 'axes.linewidth': 0.9,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 350, 'pdf.fonttype': 42})
fig, ax = plt.subplots(figsize=(4.5, 4.5))
ax.plot([0, 100], [0, 100], 'k--', lw=1.0, zorder=2, label=r'$y=x$ (no bias)')
ax.fill_between([0, 100], [0, 100], [100, 100], color='#FBE9E7', alpha=0.8, zorder=0, linewidth=0)
for i in range(4):
    ax.plot([DEC[i], DEC[i]], [DEC[i], SUR[i]], ':', color='0.55', lw=0.9, zorder=1)
ax.scatter(DEC, SUR, s=76, c='#C0392B', edgecolors='black', lw=0.6, zorder=3, label='regime')
for i in range(4):
    dx, dy, ha = POS[LV[i]]
    ax.annotate('%s (%+.0f pp)' % (LV[i], SUR[i]-DEC[i]), (DEC[i], SUR[i]),
                textcoords='offset points', xytext=(dx, dy), fontsize=7.2, ha=ha)
ax.set_xlim(0, 100); ax.set_ylim(0, 100)
ax.set_aspect('equal', adjustable='box')
ax.set_xlabel('Decoded frame success (%)'); ax.set_ylabel('Surrogate frame success (%)')
ax.set_title('Surrogate vs decoded: all regimes lie above $y=x$')
ax.legend(frameon=True, edgecolor='0.6', framealpha=0.95, loc='lower right', fontsize=7.2)
ax.grid(True, color='0.94', lw=0.45); ax.set_axisbelow(True)
for sp in ax.spines.values():
    sp.set_visible(True); sp.set_linewidth(0.9)
fig.tight_layout()
F = os.path.join(FIG, 'Fig7_LDPC_scatter_v2.png')
fig.savefig(F, bbox_inches='tight', facecolor='white')
fig.savefig(F.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
print('saved fig7 v2')

# ---- 改文档 ----
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


# 换图
for p in d.paragraphs:
    if p.text.strip().startswith('图 7 以各档的译码成功率'):
        blip = p._p.getnext().findall('.//' + qn('a:blip'))[0]
        d.part.related_parts[blip.get(qn('r:embed'))]._blob = open(F, 'rb').read()
        print('✓ 图7 已换')
        break

REPL = [
    ('中档由 88.4% 降至 67.6%（+21），强档由 75.8% 降至 42.1%（+34）',
     '中档由 85.7% 降至 67.6%（+18），强档由 70.0% 降至 42.1%（+28）'),
    ('四档分别偏乐观 40/21/34/27 个百分点', '四档分别偏乐观 40/18/28/27 个百分点'),
    ('四档乐观幅度为 40/21/34/27 个百分点', '四档乐观幅度为 40/18/28/27 个百分点'),
    ('相对 GMI 判据略乐观（≤0.1 bit/符号）',
     '相对 GMI 判据的差异在 ±0.3 bit/符号以内（两者由同一生成符号集分别估计）'),
]
cnt = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in REPL:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); cnt += 1
print('✓ 修改段落', cnt)
d.save(P)
print('saved')
