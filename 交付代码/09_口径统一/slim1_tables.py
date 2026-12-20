# -*- coding: utf-8 -*-
"""精简重构：删表4/表5、去k、去BMD、去箭头。"""
import docx
import re
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\2区基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A4版_二区修订.docx"
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


log = []

# ---------- ① 删除表5 及其题注、引用段 ----------
def find_par(pred):
    for p in d.paragraphs:
        if pred(p.text.strip()):
            return p
    return None


def del_par(p):
    if p is not None:
        p._p.getparent().remove(p._p)


# 表5：题注 + 表格 + 其后的分析段
cap5 = find_par(lambda t: t.startswith('表 5　适用边界对照'))
if cap5 is not None:
    # 表格通常在题注之后
    tbl5 = None
    nxt = cap5._p.getnext()
    if nxt is not None and nxt.tag.endswith('tbl'):
        tbl5 = nxt
    # 删除引用表5的分析段
    for p in list(d.paragraphs):
        if '表 5 给出退避相对点预测的额外增益' in p.text or ('表 5' in p.text and '240 Hz' in p.text):
            del_par(p); log.append('删表5引用段')
    del_par(cap5)
    if tbl5 is not None:
        tbl5.getparent().remove(tbl5)
    log.append('删表5')

# 表4：题注 + 表格 + §IV-C 的三判据段
cap4 = find_par(lambda t: t.startswith('表 4　三种判据'))
if cap4 is not None:
    tbl4 = None
    nxt = cap4._p.getnext()
    if nxt is not None and nxt.tag.endswith('tbl'):
        tbl4 = nxt
    for p in list(d.paragraphs):
        if '为检验结论对建模选择的依赖' in p.text:
            del_par(p); log.append('删表4引用段')
    del_par(cap4)
    if tbl4 is not None:
        tbl4.getparent().remove(tbl4)
    log.append('删表4')

# ---------- ② 表3：删 k 行，重命名校准行 ----------
for tb in d.tables:
    h = [c.text.strip() for c in tb.rows[0].cells]
    if h and h[0] == '策略' and '未发率/%' in ' '.join(h):
        for row in list(tb.rows):
            k0 = row.cells[0].text.strip()
            if 'GRU+退避 (k=1.5)' in k0:
                row._tr.getparent().remove(row._tr); log.append('表3删k行'); continue
            if '分档残差校准退避' in k0:
                for r in list(row.cells[0].paragraphs[0].runs):
                    r._element.getparent().remove(r._element)
                row.cells[0].paragraphs[0].add_run('GRU+退避（分档残差校准）')
                for j, v in enumerate(['2.788', '3.6', '12.2', '15.8'], start=1):
                    c = row.cells[j]
                    for r in list(c.paragraphs[0].runs):
                        r._element.getparent().remove(r._element)
                    c.paragraphs[0].add_run(v)
        break

# ---------- ③ 表6：删 k 列 ----------
for tb in d.tables:
    h = [c.text.strip() for c in tb.rows[0].cells]
    if '退避系数 k' in h:
        j = h.index('退避系数 k')
        for row in tb.rows:
            tbl = row._tr
            tcs = row.cells
            tcs[j]._tc.getparent().remove(tcs[j]._tc)
        log.append('表6删k列')
        break

d.save(P)
print('✓', log)
print('表数', len(docx.Document(P).tables))
