# -*- coding: utf-8 -*-
"""按审稿意见补写 M1（译码口径）、M2（重传口径）、M5（分档因果）+ M6（k 扫描）+ 逐档检验。"""
import copy
import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
d = docx.Document(P)


def set_text(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


def find(sub):
    for p in d.paragraphs:
        if sub in p.text:
            return p
    return None


def insert_after(anchor, text):
    newp = copy.deepcopy(anchor._p)
    for r in newp.findall(qn('w:r')):
        newp.remove(r)
    anchor._p.addnext(newp)
    para = Paragraph(newp, anchor._parent)
    set_text(para, text)
    return para


# ---------- M2 + M6：接在 MCS 对照段之后 ----------
a = find('最优离散 MCS 自适应的吞吐为 2.725')
if a:
    insert_after(a,
        '为排除退避系数取值对上述比较的影响，对连续速率与离散 MCS 两臂执行同一 k 扫描'
        '（k ∈ {0, 0.5, 1, 1.5, 2, 2.5, 3}）：两臂吞吐分别为 3.006–3.049 与 2.704–2.725，'
        '连续速率相对离散 MCS 的优势始终在 11.1%–12.3% 之间，故 +11.9% 并非特定 k 的产物。')
    a2 = insert_after(a,
        '若把评价口径由“每帧有效吞吐”换成“含重传的有效吞吐”（失败帧重传、成功帧一次送达，'
        '即每次尝试的有效吞吐为成功帧速率之和除以“帧数 ×(1 + 报废率)”），退避的价值才完整显现：'
        '固定速率 1.362、Persistence 2.116、GRU 点预测 2.384、GRU + 退避 2.497、离散 MCS 2.147、'
        'Genie 3.347 bit/复符号。此时退避相对点预测由 +1.4% 放大为 +4.7%，相对固定速率为 +83.4%，'
        '相对最优离散 MCS 为 +16.3%。换言之，退避那 4 个百分点的报废率下降，在含重传的系统里折合 '
        '4.7% 的有效吞吐——这正是“以安全性而非吞吐换取可靠性”的定量含义。')
    a3 = insert_after(a,
        '逐档配对检验进一步刻画退避的作用位置：相对固定速率，四档均为 5/5 个实现为正'
        '（符号检验 p = 0.0625，即 5 个实现所能达到的最小值）；相对点预测，仅中档与强档为 4/5，'
        '弱档与极强档均为 1/5。可见退避的收益集中在中强档，在 SNR 两端反而略负——这与表 5 中 '
        '240 Hz 情形下退避转为 −1.0% 的结论一致，共同指向“退避只在决策受限时才有价值”。')
    print('M2/M6/逐档检验已插入')

# ---------- M5：重写“两处值得单独说明” ----------
p5 = find('两处值得单独说明')
if p5:
    set_text(p5,
        '两点值得单独说明。其一在极强档：该档平均 SNR 仅 1.2 dB，固定速率已完全失效（交付 0.000），'
        '而退避仍交付 1.060 bit/复符号；但退避相对点预测（1.084）反而低 2.2%，说明该档的损失主要来自'
        '“无可行速率”的帧（占全体 10.0%），而非“选高报废”。其二在中档：报废损失为 0.652 bit/复符号，'
        '为四档之最（图 7），而弱档的报废损失为 0.000。可见决策损失并不随预测误差单调变化，'
        '而是集中在帧群恰好压在可达曲线上沿的中档与强档；弱档因 SNR 充裕而几乎不动，'
        '极强档则因大量帧落入无可行速率区而表现为“不发”而非“错发”。')
    print('M5 已重写')

# ---------- M1：§IV-E 增加译码口径重报 ----------
pE = find('为检验结论对建模选择的依赖')
if pE:
    insert_after(pE,
        '必须明确代理口径与译码口径的差距。表 4 中代理判据的成功率为 71.3%，对应吞吐 3.355 bit/复符号；'
        '而同一批帧经真实 LDPC 译码后的吞吐仅 2.080 bit/复符号，偏差 −38.0%。因此本文 §IV-B 报告的 '
        '3.049 应理解为“代理口径下的上界估计”，其绝对数值在译码口径下会明显下降。该偏差的成因已定位为'
        '两项：判据较实测门限乐观 0.26–0.67 dB，以及对拍以均匀 QAM 近似成形星座、损失第 IV-G 节实测的 '
        '0.5 dB 成形增益；二者叠加正落在 20 dB 下多数帧所处的位置。但这只是成因说明，不是定量验证——'
        '严格的做法需在 PAS 链路中使用 DVB-S2 码重做对拍，本文将其列为后续工作。在此之前，'
        '读者应把本文的效率数字视为相对排序可靠、绝对水平偏乐观的上界。')
    print('M1 已插入')

d.save(P)
print('saved')
