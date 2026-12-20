# -*- coding: utf-8 -*-
"""生成新稿：原稿不动，另存并按方案 A+B 增补共形校准章节。"""
import os
import shutil
import copy
import docx
from docx.oxml.ns import qn
from docx.shared import Cm
from docx.text.paragraph import Paragraph

B = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码"
SRC = os.path.join(B, "基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261127.docx")
DST = os.path.join(B, "基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_共形校准版.docx")
FIG = os.path.join(B, r"09_口径统一\结果_20dB\figs\Fig_conformal.png")
shutil.copy2(SRC, DST)
d = docx.Document(DST)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


# 找 V 节标题作为插入锚点
anchor = None
for p in d.paragraphs:
    if p.text.strip() == 'V. 讨论与结论':
        anchor = p; break
assert anchor is not None


def insert_after(node, text, tmpl):
    newp = copy.deepcopy(tmpl._p)
    for r in newp.findall(qn('w:r')):
        newp.remove(r)
    node.addnext(newp)
    par = Paragraph(newp, tmpl._parent)
    if text is not None:
        st(par, text)
    return newp, par


# 模板段落（正文）
body_tmpl = None
head_tmpl = None
cap_tmpl = None
for p in d.paragraphs:
    t = p.text.strip()
    if body_tmpl is None and len(t) > 200:
        body_tmpl = p
    if head_tmpl is None and t.startswith('D. 成形星座上的判据验证'):
        head_tmpl = p
    if cap_tmpl is None and t.startswith('表 6　'):
        cap_tmpl = p
assert body_tmpl is not None and head_tmpl is not None and cap_tmpl is not None

cur = anchor._p
# 标题
cur, hp = insert_after(cur, 'E. 共形校准与分档退避', head_tmpl)
# 正文1
P1 = ('前述退避裕量由经验系数 k = 1.5 给定，其名义覆盖率并未验证。本节改用共形预测标定裕量：以验证集'
      '残差 s = μ − t 分位数作为裕度，则对测试帧有 P(t ≥ μ − m) ≥ 1 − α。由于四档的可预测性差异显著，'
      '单一全局裕量无法同时满足各档，故按湍流档分别标定（Mondrian 共形）：取 α = 0.90 时，'
      '弱、中、强、极强四档的裕量分别为 0.39、3.68、3.04 与 1.47 dB，实测覆盖率依次为 86.3%、90.7%、'
      '88.5% 与 87.0%，与名义值偏差不超过 3.7 个百分点；而若采用全局裕量 2.32 dB，四档覆盖率将分散在 '
      '81.9%–100% 之间，最差档偏差达 18 个百分点。')
cur, bp = insert_after(cur, P1, body_tmpl)
# 正文2
P2 = ('性能上，分档共形退避的有效吞吐为 3.015 bit/复符号、整帧失败率 16.0%。相对 GRU 点预测'
      '（3.006 / 26.1%），吞吐基本持平（+0.3%）而失败率下降 10.1 个百分点；相对未校准的经验裕量'
      '（k = 1.5，3.049 / 22.1%），吞吐仅降 1.1% 而失败率下降 6.1 个百分点。可见经校准的退避'
      '几乎不牺牲有效性，却显著提升可靠性——这正是“以可靠性而非吞吐为风险定价”的定量含义。'
      '此外，失败率的构成也发生变化：熵地板 8.5%、无可行速率 4.0%、选高报废 3.6%，'
      '“预测偏乐观导致的白传”已从 12.1% 降至 3.6%。')
cur, bp2 = insert_after(cur, P2, body_tmpl)

# 表 7
DATA = [['档位', '共形裕量/dB', '实测覆盖率/%', '有效吞吐', '失败率/%', '相对 Genie 效率/%'],
        ['弱', '0.39', '86.3', '6.024', '1.1', '98.0'],
        ['中', '3.68', '90.7', '3.283', '7.8', '71.5'],
        ['强', '3.04', '88.5', '1.762', '17.4', '67.6'],
        ['极强', '1.47', '87.0', '0.990', '37.8', '78.5'],
        ['总体', '—', '88.1', '3.015', '16.0', '82.6']]
tb = d.add_table(rows=len(DATA), cols=6)
try:
    tb.style = d.tables[0].style
except Exception:
    pass
for i, row in enumerate(DATA):
    for j, v in enumerate(row):
        st(tb.cell(i, j).paragraphs[0], v)
bp2._p.addnext(tb._tbl)

# 表注 + 图
cap_p, _ = insert_after(tb._tbl, '表 7　分档共形校准（α = 0.90）下的闭环结果（1080 帧，代理判据口径）', cap_tmpl)
img_p, ip = insert_after(cap_p, None, cap_tmpl)
ip.add_run().add_picture(FIG, width=Cm(13.5))
cap2, _ = insert_after(img_p, '图 12　共形校准的可靠性—有效性前沿：全局裕量与 σ 归一化裕量在不同目标覆盖率下的表现', cap_tmpl)

d.save(DST)
print('✓ 新稿已生成:', os.path.basename(DST))
d2 = docx.Document(DST)
import re
print('图', len(d2.inline_shapes), '表', len(d2.tables), '段', len(d2.paragraphs))
for p in d2.paragraphs:
    m = re.match(r'^(图|表)\s*(\d+)　', p.text.strip())
    if m: print('  ', m.group(1)+m.group(2), p.text.strip()[:30])
