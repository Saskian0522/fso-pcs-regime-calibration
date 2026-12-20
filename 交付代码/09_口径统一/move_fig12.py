# -*- coding: utf-8 -*-
"""把图 12（失败构成）移到 §IV-B 表3之后，并重编号。"""
import re
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\2区基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A4版_二区修订.docx"
d = docx.Document(P)
ps = d.paragraphs

# 定位：图5题注、图12图片段、图12题注段
idx5 = idx_img12 = idx_cap12 = None
for i, p in enumerate(ps):
    t = p.text.strip()
    if t.startswith('图 5　分档闭环有效吞吐'):
        idx5 = i
    if t.startswith('图 12　退避前后的整帧失败构成'):
        idx_cap12 = i
if idx_cap12 is not None:
    # 图片段应为题注前一段（含 drawing）
    prev = ps[idx_cap12 - 1]
    if prev._p.findall('.//' + qn('w:drawing')):
        idx_img12 = idx_cap12 - 1
print('图5题注', idx5, '图12图片', idx_img12, '图12题注', idx_cap12)

if None not in (idx5, idx_img12, idx_cap12):
    anchor = ps[idx5]._p
    img_el = ps[idx_img12]._p
    cap_el = ps[idx_cap12]._p
    # 从原位置摘出
    img_el.getparent().remove(img_el)
    cap_el.getparent().remove(cap_el)
    # 插到图5题注之后
    anchor.addnext(img_el)
    img_el.addnext(cap_el)
    print('✓ 已移动到表3/图5之后')
    d.save(P)
else:
    print('⚠ 定位失败，未移动')
