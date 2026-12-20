# -*- coding: utf-8 -*-
"""恢复决策图（图6）、图号顺移、替换图3/图7/图8。"""
import copy
import docx
from docx.oxml.ns import qn
from docx.shared import Cm
from docx.text.paragraph import Paragraph
import re

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
FIG = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\09_口径统一\结果_20dB\figs"
F_DEC = FIG + r"\Fig6_decision_compact.png"
F3 = FIG + r"\Fig3_entropy_hi.png"
F7 = FIG + r"\Fig7_LDPC_scatter_sq.png"
F8 = FIG + r"\Fig8_matched_bias_v2.png"
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


# ---------- 1) 图号 6-10 → 7-11 ----------
def bump(m):
    k = int(m.group(1))
    return '图 %d' % (k + 1 if 6 <= k <= 10 else k)
cnt = 0
for p in d.paragraphs:
    t = p.text
    t2 = re.sub(r'图\s*(\d+)', bump, t)
    if t2 != t:
        st(p, t2); cnt += 1
print('✓ 图号顺移段落', cnt)

# ---------- 2) 在“图 5”图注后插入决策图块 ----------
cap5 = None
for p in d.paragraphs:
    if p.text.strip().startswith('图 5　分档闭环有效吞吐'):
        cap5 = p; break
assert cap5 is not None
BODY = ('图 6 把每一帧画成（真实 SNR t，选定净速率 R*）平面上的一个点，并叠加可达上界与不可达区。'
        '交付帧落在曲线下方，报废帧紧贴上沿；中、强、极强三档的报废率分别为 20.4%、32.2% 与 35.9%'
        '（弱档为零），按帧数加权即表 3 的 22.1%。这种分布说明报废并非随机发生，而是“预测偏乐观导致整帧白传”'
        '的必然结果，也解释了为何退避只需把工作点整体下移 0.3–1.0 bit 即可显著降低报废。')
CAP = ('图 6　帧级决策图：每点为一条帧（横轴真实 SNR t，纵轴发送端选定的净速率 R*），黑线为可达上界 '
       'R_ach(t)，浅红区为不可达区；绿点为交付帧，红叉为报废帧，位于 R*=0 的叉号为无可行速率、整帧未发的帧')

p1 = copy.deepcopy(cap5._p)
for r in p1.findall(qn('w:r')):
    p1.remove(r)
cap5._p.addnext(p1)
st(Paragraph(p1, cap5._parent), BODY)

p2 = copy.deepcopy(cap5._p)
for r in p2.findall(qn('w:r')):
    p2.remove(r)
p1.addnext(p2)
par2 = Paragraph(p2, cap5._parent)
par2.alignment = cap5.paragraphs[0].alignment if False else None
par2.add_run().add_picture(F_DEC, width=Cm(15.2))

p3 = copy.deepcopy(cap5._p)
for r in p3.findall(qn('w:r')):
    p3.remove(r)
p2.addnext(p3)
st(Paragraph(p3, cap5._parent), CAP)
print('✓ 决策图已恢复为图 6')

# ---------- 3) 替换图 3 / 图 7 / 图 8 ----------
def swap(idx, path, tag):
    sh = d.inline_shapes[idx]
    rid = sh._inline.graphic.graphicData.pic.blipFill.blip.embed
    d.part.related_parts[rid]._blob = open(path, 'rb').read()
    print('✓', tag, '已替换')
swap(2, F3, '图3')
swap(6, F7, '图7(散点)')
swap(7, F8, '图8(退避对照)')

# ---------- 4) 口径声明 ----------
for p in d.paragraphs:
    if p.text.strip().startswith('本节结果涉及四套口径'):
        st(p, '本节结果涉及四套口径，其绝对值不可直接比较，跨口径只讨论方向与排序。第 IV-A 至 IV-C 的'
              '图 5、图 6、图 8 至图 10 与表 3、表 4 均为代理判据口径，即以 MI ≥ R 查表判定交付，共 1080 帧、'
              '退避系数 k = 1.5；图 7 为均匀 QAM 近似的译码口径，统计 890 个具备可用码率的帧，'
              '用于检验代理是否偏乐观；图 11 为自建码下 PAS 的相对验证；表 5 为完整 DVB-S2 PAS 的译码口径，'
              '抽取 540 帧，为对齐两臂可靠性分别取 k = 2.5 与 1.0。')
        print('✓ 口径声明已更新'); break

d.save(P)
d2 = docx.Document(P)
print('\n最终: 图%d 表%d 段%d' % (len(d2.inline_shapes), len(d2.tables), len(d2.paragraphs)))
for p in d2.paragraphs:
    m = re.match(r'^图\s*(\d+)　', p.text.strip())
    if m: print('  图', m.group(1), p.text.strip()[:38])
