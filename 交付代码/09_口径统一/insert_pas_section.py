# -*- coding: utf-8 -*-
"""① 重画 PAS 图（横轴 MI−R）；② 在定稿中插入 §IV-G 并改写 §V 的 DM 段。"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import docx, copy
from docx.oxml.ns import qn
from docx.shared import Inches
from docx.text.paragraph import Paragraph

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '结果_PAS')
dd = pd.read_csv(os.path.join(OUT, 'pas_variantB_final.csv'))

plt.rcParams.update({'font.family': 'Arial', 'font.size': 8, 'axes.labelsize': 9,
                     'axes.titlesize': 9.5, 'xtick.labelsize': 7.5, 'ytick.labelsize': 8,
                     'legend.fontsize': 6.4, 'axes.linewidth': 0.8,
                     'xtick.direction': 'in', 'ytick.direction': 'in',
                     'savefig.dpi': 300, 'pdf.fonttype': 42})
cols = {64: '#E18727', 256: '#C0392B'}
mk = {64: 's', 256: '^'}
fig, ax = plt.subplots(figsize=(4.4, 3.0))
for (M, H), d in dd.groupby(['M', 'H']):
    ax.semilogy(d.gap, d.FER.clip(1e-3), '-' + mk[M], ms=3.5, lw=1.3,
                color=cols[M], alpha=0.5 + 0.18 * (H % 2.5),
                label=f'{M}-QAM, H={H:.1f}')
ax.axvline(1.44, ls=':', color='0.4', lw=1.0)
ax.text(1.46, 0.5, 'code gap\n(64-QAM)', fontsize=6, color='0.35')
ax.set_xlabel('$\\mathrm{MI} - R$  (bit/sym)')
ax.set_ylabel('FER')
ax.set_title('Threshold vs criterion margin (same code)')
ax.grid(True, which='both', color='0.9', lw=0.5); ax.set_axisbelow(True)
for s in ax.spines.values():
    s.set_visible(True); s.set_linewidth(0.8)
ax.legend(frameon=False, fontsize=5.9, loc='lower left')
fig.tight_layout()
FIG = os.path.join(OUT, 'FigPAS_validation_final.png')
for ext in ('png', 'pdf'):
    fig.savefig(FIG.replace('.png', f'.{ext}'), bbox_inches='tight', facecolor='white')
plt.close(fig)
print('figure saved')

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
d = docx.Document(P)


def set_text(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


def find(sub, startswith=False):
    for p in d.paragraphs:
        t = p.text.strip()
        if (t.startswith(sub) if startswith else sub in t):
            return p
    return None


hV = find('V. 讨论与结论', startswith=True)
# 标题模板
hF = find('F. 标称信噪比的作用范围', startswith=True)
tpl_h = copy.deepcopy(hF._p)
tpl_cap = copy.deepcopy(find('图 12　', startswith=True)._p)
tpl_body = copy.deepcopy(find('前述结果均在 30 dB 标称下获得')._p)

# ---- 标题 ----
new_h = copy.deepcopy(tpl_h)
for r in new_h.findall(qn('w:r')):
    new_h.remove(r)
hV._p.addprevious(new_h)
set_text(Paragraph(new_h, hV._parent), 'G. 判据在成形星座上的有效性')

# ---- 正文 ----
BODY = ('前述吞吐结果均以第 III-A 节的 MI 判据判定交付，而该判据此前只用均匀 QAM 的译码实验间接检验。'
        '本节用完整的 PAS 链路直接验证它在成形星座上的有效性。链路为：CCDM（组合数索引，每轴 4–8 个幅度电平）'
        '→ PAS 比特组装（幅度位来自 DM，符号位承载系统与校验比特）→ 低密度奇偶校验编码 → 成形 M-QAM 映射 → '
        'AWGN → 比特级 LLR 与最小和译码 → CCDM 逆映射。为避免码的影响混入横轴，全部曲线使用同一码（N = 1008），'
        '只改变 DM 的成形熵 H 来改变星座的成形程度。图 12 给出 FER 随判据余量 MI − R 的变化：64-QAM 的 H = 3.5 与 '
        '4.0 两支、256-QAM 的 H = 5.0/6.0/6.5 三支，其译码门限在 MI − R 坐标上分别聚于 1.44 与 1.2–1.3 bit/符号，'
        '与 H 无关；只有换码（64-QAM 用 (3,12)、256-QAM 用 (3,18)）时该常数才改变。这说明两点：其一，'
        '第 III-A 节的 MI 判据对成形星座同样成立，其精度不受成形程度影响；其二，判据与真实译码之间只差一个由码决定的'
        '常数，可用第 III-A 节的 LDPC 锚定一次性标定——本文自建码较 DVB-S2 弱约 1.5 dB，对应此处 1.2–1.4 bit 的'
        '余量，而 DVB-S2 的对应值经锚定为 0.26–0.67 dB。需要说明，256-QAM 三支的 MI 在 H 附近饱和，'
        '其门限读数存在压缩，故该组只用于确认“与 H 无关”，不用于标定绝对余量。')
pb = copy.deepcopy(tpl_body)
for r in pb.findall(qn('w:r')):
    pb.remove(r)
hV._p.addprevious(pb)
set_text(Paragraph(pb, hV._parent), BODY)

# ---- 图 + 图注 ----
pf = copy.deepcopy(tpl_cap)
for r in pf.findall(qn('w:r')):
    pf.remove(r)
hV._p.addprevious(pf)
Paragraph(pf, hV._parent).add_run().add_picture(FIG, width=Inches(4.2))

pc = copy.deepcopy(tpl_cap)
for r in pc.findall(qn('w:r')):
    pc.remove(r)
hV._p.addprevious(pc)
set_text(Paragraph(pc, hV._parent),
         '图 13　同一码下改变成形程度的 PAS 译码门限：横轴为判据余量 MI − R，纵轴为误帧率；'
         '同星座的曲线在横轴上重合，说明 MI 判据与成形程度无关')

# ---- 改写 §V 的 DM 段 ----
for p in d.paragraphs:
    if p.text.strip().startswith('关于分布匹配（DM）的有限长损失'):
        set_text(p, (
            '关于分布匹配（DM），第 IV-G 节已用完整的 PAS 链路（含 CCDM、PAS 比特组装与成形译码）完成端到端验证，'
            '不再依赖解析界定。该实验同时给出 DM 的有限长损失：本文采用的 1D CCDM 在块长 n = 1800 时速率损失为 '
            '0.020 bit/轴，折合 2D 符号 0.040 bit，在本文工作点附近等价于 0.08 dB，远小于判据标定的 0.75 dB；'
            '若改用 2D 联合 DM（K = 64）或缩短块长（n = 500），该损失升至 0.33 bit（约 0.66 dB），已不可忽略——'
            '因此工程实现应采用 1D DM 且 n ≥ 1800。'))
        print('§V DM 段已改写')
        break

d.save(P)
print('saved')
