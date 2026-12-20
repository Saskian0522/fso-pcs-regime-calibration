# -*- coding: utf-8 -*-
"""插入留出验证图与失败构成图；删图10；替换图4。"""
import os
import io
import re
import copy
import docx
from docx.oxml.ns import qn
from docx.shared import Cm
from docx.text.paragraph import Paragraph
from docx.enum.text import WD_ALIGN_PARAGRAPH

B = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码"
P = os.path.join(B, "2区基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A4版_二区修订.docx")
FIG = os.path.join(B, r"09_口径统一\结果_20dB\figs")
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


log = []

# ---------- ① 删图10（SNR 扫描）：题注 + 图 + 引用段 ----------
for p in d.paragraphs:
    if p.text.strip().startswith('最后把四档标称同步平移至'):
        p._p.getparent().remove(p._p); log.append('删SNR段'); break
cap10 = None
for p in d.paragraphs:
    if p.text.strip().startswith('图 10　标称信噪比扫描'):
        cap10 = p; break
if cap10 is not None:
    prev = cap10._p.getprevious()
    if prev is not None and prev.findall('.//' + qn('w:drawing')):
        prev.getparent().remove(prev)
    cap10._p.getparent().remove(cap10._p); log.append('删图10')

# ---------- ② 替换图4 ----------
shapes = d.inline_shapes
if len(shapes) >= 4:
    rid = shapes[3]._inline.graphic.graphicData.pic.blipFill.blip.embed
    d.part.related_parts[rid]._blob = open(os.path.join(FIG, 'Fig4_v2.png'), 'rb').read()
    log.append('替换图4')
for p in d.paragraphs:
    if p.text.strip().startswith('图 4　预测器选型'):
        st(p, '图 4　预测器选型：(a) 五类预测器的一步预测 RMSE（单位 dB）；(b) 18 组 (L, H) 结构消融，'
              '红星为选中的 L2-H8（657 参数）')
        log.append('图4题注'); break

# ---------- ③ 插入留出验证图（作为图 10，置于图 11 之前）----------
cap11 = None
for p in d.paragraphs:
    if p.text.strip().startswith('图 11　同一星座下改变成形深度'):
        cap11 = p; break
if cap11 is not None:
    img_par = cap11.insert_paragraph_before()
    img_par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    img_par.add_run().add_picture(os.path.join(FIG, 'Fig_holdout.png'), width=Cm(11.5))
    cap_par = cap11.insert_paragraph_before()
    st(cap_par, '图 10　主测试集与独立留出集上的译码吞吐对比：左为主测试集事后匹配工作点，右为未参与参数选择的'
                '10 个独立实现的留出结果；括号内为 PCS 相对限幅离散 MCS 的增益')
    log.append('插入图10')

# ---------- ④ 插入失败构成图（作为图 13，置于表5之后）----------
anchor = None
for p in d.paragraphs:
    if p.text.strip().startswith('本节把分档残差校准引入退避机制'):
        anchor = p; break
if anchor is not None:
    img2 = copy.deepcopy(anchor._p)
    for r in img2.findall(qn('w:r')):
        img2.remove(r)
    anchor._p.addnext(img2)
    par2 = Paragraph(img2, anchor._parent)
    par2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par2.add_run().add_picture(os.path.join(FIG, 'Fig_failcomp.png'), width=Cm(9.0))
    cap2 = copy.deepcopy(anchor._p)
    for r in cap2.findall(qn('w:r')):
        cap2.remove(r)
    img2.addnext(cap2)
    st(Paragraph(cap2, anchor._parent),
       '图 13　退避前后的整帧失败构成：引入分档校准退避后，选高报废由 17.5% 降至 3.6%，'
       '而主动未发由 8.6% 升至 12.2%，总失败率由 25.4% 降至 15.8%')
    log.append('插入图13')

d.save(P)
print('✓', log)
d2 = docx.Document(P)
print('图数', len(d2.inline_shapes), ' 段数', len(d2.paragraphs), ' 表', len(d2.tables))
for p in d2.paragraphs:
    m = re.match(r'^图\s*(\d+)　', p.text.strip())
    if m: print('  图', m.group(1), p.text.strip()[:34])
