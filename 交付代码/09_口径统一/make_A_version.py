# -*- coding: utf-8 -*-
"""方案A：把主结果切到分档共形工作点，另存第三稿。"""
import os
import shutil
import docx
from docx.oxml.ns import qn

B = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码"
SRC = os.path.join(B, "基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_共形校准版.docx")
DST = os.path.join(B, "基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A版_共形工作点.docx")
shutil.copy2(SRC, DST)
d = docx.Document(DST)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


# ① 表3 增加一行“分档共形退避”
t3 = None
for t in d.tables:
    if t.rows[0].cells[0].text.strip() == '策略' and len(t.columns) == 5:
        t3 = t; break
if t3 is not None:
    import copy
    newrow = copy.deepcopy(t3.rows[-1]._tr)
    t3._tbl.append(newrow)
    vals = ['分档共形退避（α = 0.9）', '3.015', '3.6', '12.5', '16.0']
    for j, v in enumerate(vals):
        cell = t3.rows[-1].cells[j]
        for r in list(cell.paragraphs[0].runs):
            r._element.getparent().remove(r._element)
        cell.paragraphs[0].add_run(v)
    print('✓ 表3 已加共形行:', vals)

# ② 摘要补一句
ABS = ('此外，将退避裕量按湍流档做共形标定后，在 90% 覆盖率目标下有效吞吐为 3.015 bit/复符号、'
       '整帧失败率降至 16.0%，即吞吐仅降 1.1% 而失败率下降 6.1 个百分点。')
n = 0
for p in d.paragraphs:
    if p.text.strip().startswith('摘　要') and '共形标定' not in p.text:
        st(p, p.text + ABS); n += 1
        print('✓ 摘要已补'); break

# ③ §V 结论补一句
CON = ('若把退避裕量改为按湍流档共形标定，则在 90% 覆盖率目标下有效吞吐为 3.015 bit/复符号、'
       '失败率 16.0%——吞吐仅降 1.1%，失败率下降 6.1 个百分点，且“选高报废”占失败的比例由 55% 降至 22%。')
for p in d.paragraphs:
    if p.text.strip().startswith('针对大气湍流引起的帧级深衰落与决策滞后') and '共形' not in p.text:
        st(p, p.text + CON); n += 1
        print('✓ §V 已补'); break

d.save(DST)
print('✓ A 版已生成:', os.path.basename(DST))
d2 = docx.Document(DST)
print('图', len(d2.inline_shapes), '表', len(d2.tables), '段', len(d2.paragraphs))
for t in d2.tables:
    if t.rows[0].cells[0].text.strip() == '策略' and len(t.columns) == 5:
        print([c.text for c in t.rows[-1].cells])
