# -*- coding: utf-8 -*-
"""插入三判据对比表（新表5），原表5顺移为表6；改写替换实验段。"""
import re
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261127.docx"
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


# ① 原表 5 → 表 6（单次正则，避免级联）
def bump(m):
    k = int(m.group(1))
    return '表 %d' % (k + 1 if k == 5 else k)


cnt = 0
for p in d.paragraphs:
    t = p.text
    t2 = re.sub(r'表\s*(\d+)', bump, t)
    if t2 != t:
        st(p, t2); cnt += 1
print('✓ 表5→表6 段落', cnt)

# ② 改写“建模替换”段
NEW = ('为检验结论对建模选择的依赖，在同一闭环上替换两处建模：一是把 BMC-MC 可达熵表换回带效率因子 0.92 的'
       '香农近似，二是把判据由互信息换成比特度量互信息（BMD/GMI）。结果列于表 5：三种判据下退避策略的'
       '有效吞吐分别为 2.82、3.05 与 3.10 bit/复符号，相对固定速率的增益为 +46.9%、+48.8% 与 +45.2%，'
       '相对 Genie 的效率为 83.1%、83.6% 与 83.3%，分档瓶颈均出现在强档。可见三种判据给出的绝对值相差'
       '不足 10%，而策略排序（退避 > 点预测 > 固定）、退避相对点预测的关系以及分档瓶颈位置完全一致——'
       '说明结论取决于决策规则本身而非“用哪张熵表”，工作点远离熵地板时，代理表的误差只影响边界附近的少数帧。')
anchor = None
for p in d.paragraphs:
    if p.text.strip().startswith('为检验结论对建模选择的依赖'):
        anchor = p; break
assert anchor is not None
st(anchor, NEW)
print('✓ 替换实验段已改写')

# ③ 插入新表（表5）
DATA = [['判据', '固定速率', '点预测', '退避', '相对固定速率', '相对 Genie 效率'],
        ['香农 0.92', '1.92', '2.76', '2.82', '+46.9%', '83.1%'],
        ['MI（本文）', '2.05', '3.01', '3.05', '+48.8%', '83.6%'],
        ['BMD/GMI', '2.13', '3.08', '3.10', '+45.2%', '83.3%']]
tb = d.add_table(rows=4, cols=6)
try:
    tb.style = d.tables[0].style
except Exception:
    pass
for i, row in enumerate(DATA):
    for j, val in enumerate(row):
        st(tb.cell(i, j).paragraphs[0], val)
# 表注
cap_p = d.add_paragraph()
st(cap_p, '表 5　三种判据下的闭环结果对比（20 dB 标称，1080 帧，k = 1.5，均为代理口径）')
anchor._p.addnext(cap_p._p)
cap_p._p.addnext(tb._tbl)
print('✓ 表 5 已插入')
d.save(P)
d2 = docx.Document(P)
print('图', len(d2.inline_shapes), '表', len(d2.tables))
for p in d2.paragraphs:
    m = re.match(r'^表\s*(\d+)　', p.text.strip())
    if m: print('  表', m.group(1), p.text.strip()[:36])
