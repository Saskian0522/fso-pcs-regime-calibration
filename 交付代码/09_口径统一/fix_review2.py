# -*- coding: utf-8 -*-
"""按二审意见修正：摘要/英文摘要/单位/覆盖率/图10方向/§IV-F Genie/结论/表3。"""
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


def fix(i, pairs):
    p = d.paragraphs[i]
    t = p.text
    for a, b in pairs:
        t = t.replace(a, b)
    if t != p.text:
        st(p, t)
        print(f'  段 {i} 已改')


# 1 中文摘要
fix(1, [('6.9%/8.9%', '14.7%/25.0%'), ('20/35 个百分点', '40/21/34/27 个百分点'),
        ('1.1%–1.2%', '−1.0%～+1.2%'), ('闭环有效吞吐为 3.049', '闭环有效吞吐（代理判据口径）为 3.049')])
# 3 英文摘要
fix(3, [('the back-off scheme delivers 2.08 times, while the fixed rate collapses to zero the fixed rate in strong and very strong turbulence.',
         'the back-off scheme delivers 2.08 times the goodput of the fixed-rate scheme in the strong regime, whereas fixed-rate adaptation collapses to zero in the very strong regime.'),
        ('1.1%-1.2%', '-1.0% to +1.2%')])
# 24 符号
fix(24, [('wfib', 'w_fib'), ('win', 'w_in')])
# 30 单位
fix(30, [('10 cm 口径', '10 mm 口径')])
# 58 覆盖率
fix(58, [('k=1.5 时覆盖率仅 55.1%', 'k=1.5 时覆盖率 77.6%')])
# 108 方向
fix(108, [('判据若更严苛，退避优势只会更大', '判据越乐观（δ 越大），退避的相对优势越大')])
# 120 §IV-F Genie 恢复 30 dB 值
fix(120, [('增至 3.642', '增至 5.499')])
# 128 结论
fix(128, [('损失 15.5%', '损失 31.2%'), ('1.1%–1.2%', '−1.0%～+1.2%')])
# 129 重复句
fix(129, [('，本文仅利用其帧间相对大小完成尾部风险条件化。', '。')])

# 表 3：MCS 未退避改为 2.705 / 29.6
tb = d.tables[2]
for row in tb.rows:
    if '离散 MCS（同预测，未退避）' in row.cells[0].text:
        st(row.cells[1].paragraphs[0], '2.705')
        st(row.cells[2].paragraphs[0], '29.6')
        st(row.cells[3].paragraphs[0], '29.6')
        print('  表 3 MCS 未退避行已改')

# 表 3 题注加代理口径
for p in d.paragraphs:
    if p.text.strip().startswith('表 3 闭环有效吞吐'):
        st(p, p.text.replace('表 3 闭环有效吞吐（bit/复符号，1080 帧）与失败率（%）',
                             '表 3 闭环有效吞吐（bit/复符号，1080 帧，代理判据口径）与失败率（%）'))
        print('  表 3 题注已标注口径')

d.save(P)
print('saved')
