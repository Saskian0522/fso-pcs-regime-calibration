# -*- coding: utf-8 -*-
"""写入两段：PAS 可行性约束 + 实现边界（采用审阅者的谨慎措辞）。"""
import copy
import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
d = docx.Document(P)


def st(p, t):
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
    st(para, text)
    return para


T1 = ('需要说明动作空间的可实现边界。实际 PAS 传输中，成形熵不能脱离 FEC 结构独立选择：'
      '在本文的速率记账模型下，动作须满足 H ≤ r_FEC·m（m = log₂M），对应的净速率上限为 '
      'R_max = r_FEC·m − (1−r_FEC)m = (2r_FEC−1)m。当 r_FEC = 5/6 时，256-QAM、64-QAM 与 16-QAM 的'
      '熵上限分别为 6.67、5.00 与 3.33 bit/复符号，对应净速率上限分别为 5.33、4.00 与 2.67 bit/复符号；'
      '考虑本文熵表 0.5 bit 的离散步长，实际可选动作还需向下取至最近网格点。'
      '该约束用于裁剪本文速率决策模型中的候选动作集合；其具体实现仍需与 DM 输入长度、'
      'FEC 系统位与符号位的分配方式保持一致。')

T2 = ('其四，本文采用连续成形熵描述 PCS 的速率调节，并通过离线可达熵表完成逐帧动作选择。'
      '该模型提供了细粒度的理想速率自适应描述，但不意味着任意连续熵值均已由固定码长、固定码率的'
      '实际 FEC 链路逐动作实现。真实系统中的可实现速率还受 FEC 码率档位、DM 有限长度、'
      '幅度标签映射以及 PAS 比特组装方式的共同约束。因此，本文的连续熵模型应理解为理想化的'
      '速率匹配模型；工程部署时需将其映射到实际可用的离散 FEC 配置，并通过端到端编码、调制与译码'
      '验证其有效吞吐。本文的单帧 PAS 测试验证了若干代表性成形工作点（如 256-QAM、H = 6.5 在 25 dB '
      '下译码成功，H = 7.0 因幅度熵越界而不可构造），但尚不足以证明全部闭环动作均已完成真实 FEC 链路验证。')

# 1) 放在 §III-A 的“I_{M,H}(t) ≥ R 等价于 R ≤ R_ach(t)”段之后
a = find('等价地，用包络表示即')
if a:
    insert_after(a, T1)
    print('① 可行性约束段已插入 §III-A')
else:
    print('✗ 未找到 §III-A 锚点')

# 2) 放在 §V 局限段的“其三”之后
b = find('其三，本文采用连续成形熵')
if b is None:
    b = find('其三，代理判据未计入码率量化')
if b:
    insert_after(b, T2)
    print('② 实现边界段已插入 §V')
else:
    print('✗ 未找到 §V 锚点')

d.save(P)
print('saved; 段落', len(d.paragraphs))
