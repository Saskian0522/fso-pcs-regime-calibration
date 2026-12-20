# -*- coding: utf-8 -*-
"""生成 2 区 / 3 区两个版本：
   Q2 = 主稿原样（保留 §IV-G 自建码验证 + §IV-H 真 PAS 对照）
   Q3 = 主稿基础上删 §IV-G 的图与验证段、压成一段（保留 §IV-H）
"""
import os
import shutil
import copy
import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

BASE = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码"
SRC = os.path.join(BASE, "基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx")
Q2 = os.path.join(BASE, "基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_投稿版_二区_OptExpress.docx")
Q3 = os.path.join(BASE, "基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_投稿版_三区_PhotonicsJournal.docx")

shutil.copy2(SRC, Q2)
shutil.copy2(SRC, Q3)
print("已复制两份")


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


def has_pic(p):
    return bool(p._p.findall('.//' + qn('w:drawing')))


d = docx.Document(Q3)

# 找到 §IV-G 标题与 §IV-H 标题之间的所有段落
# Q3：仅删除图 13 与其图注（图注的上一段即图片段）
cap = None
for q in d.paragraphs:
    if q.text.strip().startswith('图 13'):
        cap = q; break
if cap is not None:
    prev = cap._p.getprevious()
    cap._p.getparent().remove(cap._p)
    if prev is not None:
        prev.getparent().remove(prev)
    print('Q3 已删图 13 与图注')
    # 同步修掉正文里对图 13 的文字引用
    for q in d.paragraphs:
        if '图 13' in q.text:
            st(q, q.text.replace('图 13 给出 FER 随判据余量 MI − R 的变化',
                                 '同码扫熵的逐点结果见补充材料'))
            print('Q3 图13 文字引用已改为指向补充材料')
else:
    print('Q3 未找到图 13 图注')
d.save(Q3)

for f in (Q2, Q3):
    dd = docx.Document(f)
    print(os.path.basename(f), '| 段落', len(dd.paragraphs), '图', len(dd.inline_shapes),
          '表', len(dd.tables), '字', sum(len(p.text) for p in dd.paragraphs))
