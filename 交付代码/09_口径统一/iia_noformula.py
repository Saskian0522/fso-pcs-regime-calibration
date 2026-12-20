# -*- coding: utf-8 -*-
"""§II-A 去公式化：保留描述性文字，公式统一到第三章。"""
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\2区基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A4版_二区修订.docx"
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    for tag in (qn('m:oMath'), qn('m:oMathPara')):
        for m in p._p.findall('.//' + tag):
            m.getparent().remove(m)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


log = []

# ① [15] 发送端段：去所有公式，改纯描述
for p in d.paragraphs:
    if p.text.strip().startswith('发送端信息比特经分布匹配'):
        st(p, '发送端信息比特经分布匹配映射为 Maxwell–Boltzmann 成形 QAM 符号，最高为 256-QAM，即每符号 8 bit；'
              '低速率时回退至 64-QAM 或 16-QAM。成形熵与星座阶数共同决定净速率，标称码率取 5/6。'
              '由于成形熵须受 FEC 码率约束，4-QAM 的熵上限低于成形熵下限，故 4-QAM 不存在可行的成形配置，本文不予采用。'
              '固定速率策略在所有帧上采用同一配置，该配置由可达速率表在标称工作点处选定，为 256-QAM、成形熵 5.5 bit/复符号、'
              '净速率 4.167 bit/复符号，用于表征不进行帧级速率自适应的系统性能。若强制采用均匀 256-QAM，'
              '则在本测试集信噪比范围内互信息始终达不到其净速率，交付率为零，故不构成有意义的基线。'
              '净速率的定义与成形熵的可实现边界统一在第 III-A 节给出。')
        log.append('II-A 发送端去公式')
        break

# ② 删除“净速率统一按计算”及其后的说明段（内容已在 III-A）
for p in list(d.paragraphs):
    t = p.text.strip()
    if t.startswith('净速率统一按') or t.startswith('式中编码冗余对每个已用比特计一次开销'):
        p._p.getparent().remove(p._p)
        log.append('删除与III-A重复的净速率段')

d.save(P)
print('✓', log)
d2 = docx.Document(P)
import re
print('公式号:', [p.text.strip() for p in d2.paragraphs if re.fullmatch(r'\(\d+\)', p.text.strip())])
t = '\n'.join(p.text for p in d2.paragraphs)
print('$ 残留:', t.count('$'), ' 段数', len(d2.paragraphs))
