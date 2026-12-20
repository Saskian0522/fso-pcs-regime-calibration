# -*- coding: utf-8 -*-
"""收尾 4 项：图 9 重画（20 dB A3）、表 4、表 5、§V 两处句子。"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import docx
from docx.oxml.ns import qn

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '结果_20dB')
FIGP = os.path.join(OUT, 'figs', 'Fig9_A3_20dB.png')

# ---- A3 @20 dB 实测 ----
lev = ['弱', '中', '强', '极强']
sur = np.array([92.96, 88.42, 75.79, 43.86])
dec = np.array([52.59, 67.57, 42.11, 16.96])
netS = np.array([5.448, 3.711, 2.332, 1.010])
netD = np.array([2.977, 2.776, 1.320, 0.452])
TOT_S, TOT_D = 3.355, 2.080

plt.rcParams.update({'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 9,
                     'axes.titlesize': 9.5, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
                     'legend.fontsize': 7, 'axes.linewidth': 0.8,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 300, 'pdf.fonttype': 42})
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.7))
ax = axes[0]
x = np.arange(4); w = 0.36
ax.bar(x - w/2, sur, w, color='#A8CFE2', edgecolor='black', lw=0.5, label='代理判据', zorder=3)
ax.bar(x + w/2, dec, w, color='#E99489', edgecolor='black', lw=0.5, label='真实译码', zorder=3)
for i in range(4):
    ax.text(x[i] + w/2, dec[i] + 2, '%.0f' % dec[i], ha='center', fontsize=6.5)
    ax.text(x[i] - w/2, sur[i] + 2, '%.0f' % sur[i], ha='center', fontsize=6.5)
ax.set_xticks(x); ax.set_xticklabels(lev)
ax.set_ylabel('帧成功率 / %'); ax.set_ylim(0, 108)
ax.set_title('(a) 逐档成功率')
ax.legend(frameon=False, ncol=2, loc='upper right', fontsize=6.5)
ax.yaxis.grid(True, color='0.9', lw=0.5); ax.set_axisbelow(True)
ax = axes[1]
ax.bar([0, 1], [TOT_S, TOT_D], 0.5, color=['#A8CFE2', '#E99489'], edgecolor='black', lw=0.5, zorder=3)
for i, v in enumerate([TOT_S, TOT_D]):
    ax.text(i, v + 0.05, '%.2f' % v, ha='center', fontsize=7)
ax.set_xticks([0, 1]); ax.set_xticklabels(['代理判据', '真实译码'])
ax.set_ylabel('有效吞吐 (bit/复符号)'); ax.set_ylim(0, TOT_S*1.25)
ax.set_title('(b) 总体吞吐：−38.0%')
ax.yaxis.grid(True, color='0.9', lw=0.5); ax.set_axisbelow(True)
for a in axes:
    for s in a.spines.values():
        s.set_visible(True); s.set_linewidth(0.8)
fig.tight_layout(w_pad=2.2)
fig.savefig(FIGP, bbox_inches='tight', facecolor='white')
fig.savefig(FIGP.replace('.png', '.pdf'), bbox_inches='tight', facecolor='white')
plt.close(fig)
print('fig9 saved')

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
d = docx.Document(P)


def set_text(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


# 图 9 替换（第 9 张图，index 8）
shape = d.inline_shapes[8]
rid = shape._inline.graphic.graphicData.pic.blipFill.blip.embed
d.part.related_parts[rid]._blob = open(FIGP, 'rb').read()
print('图 9 已替换')

# 表 4
t4 = d.tables[3]
for row in t4.rows:
    c0 = row.cells[0].text.strip()
    cells = [c.text.strip() for c in row.cells]
    if len(cells) < 4:
        continue
    L = {'总体': (71.3, '890/1080'), '弱': (52.6, 93.0), '中': (67.6, 88.4),
         '强': (42.1, 75.8), '极强': (17.0, 43.9)}
    if c0 in L:
        dec_v, sur_v = L[c0]
        if c0 == '总体':
            set_text(row.cells[1].paragraphs[0], '890/1080')
            set_text(row.cells[2].paragraphs[0], '71.3')
            set_text(row.cells[3].paragraphs[0], '28.7')
        else:
            set_text(row.cells[1].paragraphs[0], '%.1f' % sur_v)
            set_text(row.cells[2].paragraphs[0], '%.1f' % dec_v)
            set_text(row.cells[3].paragraphs[0], '%.1f' % (sur_v - dec_v))
print('表 4 已更新：', [c.text for c in d.tables[3].rows[1].cells])

# 表 5
t5 = d.tables[4]
NEW5 = {'0.5 m/s, 60 Hz': ['3.133', '3.172', '+1.2'], '0.5 m/s, 240 Hz': ['3.221', '3.190', '−1.0'],
        '慢衰落（主）': ['3.006', '3.049', '+1.4']}
for row in t5.rows:
    c0 = row.cells[0].text.strip()
    for k0, v in NEW5.items():
        if k0 in c0:
            for j in range(1, 4):
                set_text(row.cells[j].paragraphs[0], v[j-1])
print('表 5 已更新')

# §V 两处句子
pairs = [
    ('端到端对拍（表 4）进一步显示该代理在弱 / 中档的可信度为 100%/95%，但在强 / 极强档偏乐观 20/35 个百分点',
     '端到端对拍（表 4）进一步显示该代理在 20 dB 下的一致率降至 71.3%，四档的乐观幅度依次为 40/21/34/27 个百分点；'
     '其成因为两项已知偏差叠加——判据较实测门限乐观 0.26–0.67 dB，且对拍以均匀 QAM 近似成形星座、损失第 IV-G 节实测的 0.5 dB 成形增益，'
     '合计约 1.1 dB，恰为 20 dB 下多数帧所处的区间'),
    ('（k = 1.5 时覆盖率为 55.1%）', '（本文只利用其帧间相对大小完成尾部风险条件化，未做概率校准）'),
]
n = 0
for p in d.paragraphs:
    t = p.text
    for a, b in pairs:
        if a in t:
            t = t.replace(a, b)
            n += 1
    if t != p.text:
        set_text(p, t)
d.save(P)
print('句子改写', n, '处；saved')
