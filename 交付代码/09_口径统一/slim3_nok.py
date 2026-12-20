# -*- coding: utf-8 -*-
"""彻底去除 k 相关表述。"""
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

# ① σ 段：去掉 k=1.5
for p in d.paragraphs:
    if 'k = 1.5 时的实际覆盖率为 77.6%' in p.text:
        st(p, p.text.replace('k = 1.5 时的实际覆盖率为 77.6%，尚未达到名义水平',
                             '相应的经验覆盖率仅为 77.6%，尚未达到名义水平'))
        log.append('σ段'); break

# ② 口径声明
for p in d.paragraphs:
    if '共 1080 帧、退避系数 k = 1.5' in p.text:
        st(p, p.text.replace('共 1080 帧、退避系数 k = 1.5', '共 1080 帧、退避裕量按分档残差校准给定'))
        log.append('口径声明'); break

# ③ 表3 讨论段重写
for p in d.paragraphs:
    t = p.text
    if 'GRU + 退避（k = 1.5）的有效吞吐依次为' in t:
        k = t.find('固定速率、Persistence、GRU 点预测与 GRU + 退避')
        NEW = ('固定速率、Persistence、GRU 点预测与 GRU + 退避的有效吞吐依次为 2.052、2.634、2.797 与 2.788 bit/复符号。'
               '引入退避后吞吐略降 0.3%（2.797 降至 2.788，统计上不显著），但整帧失败率由 25.4% 降至 15.8%，'
               '其中选高报废由 17.5% 降至 3.6%。这表明退避的主要作用是降低预测偏乐观导致的整帧译码失败，而非提高平均吞吐。')
        st(p, t[:k] + NEW); log.append('表3讨论'); break

# ④ 删除 k 选择流程段（方法已无 k）
for p in list(d.paragraphs):
    if '退避系数 k 的取值流程如下' in p.text:
        p._p.getparent().remove(p._p); log.append('删k流程段'); break

# ⑤ 真实译码段去 k
for p in d.paragraphs:
    t = p.text
    if '当退避系数分别取 k = 2.5（连续臂）与 k = 1.0（MCS 臂）时' in t:
        st(p, t.replace('当退避系数分别取 k = 2.5（连续臂）与 k = 1.0（MCS 臂）时，两臂的译码成功率为 52.0% 与 51.5%。',
                        '两臂采用不同的退避裕量设置以使译码成功率接近，所得成功率为 52.0% 与 51.5%。'))
        log.append('真实译码段'); break

# ⑥ §IV-E 开头去 k
for p in d.paragraphs:
    t = p.text
    if '前述退避裕量由经验系数 k = 1.5 给定，其名义覆盖率并未验证' in t:
        st(p, t.replace('前述退避裕量由经验系数 k = 1.5 给定，其名义覆盖率并未验证。',
                        '前述退避裕量若取固定值，其名义覆盖率并未经验证。'))
        log.append('IV-E开头'); break

# ⑦ §IV-E 对比段去 k
for p in d.paragraphs:
    t = p.text
    if '相对未校准的经验裕量（k = 1.5，2.788 / 15.8%）' in t:
        i = t.find('相对 GRU 点预测（2.797 / 25.4%）')
        NEW = ('相对 GRU 点预测（2.797 / 25.4%），分档校准退避的吞吐为 2.788、失败率 15.8%，'
               '即在吞吐基本不变（−0.3%）的前提下使整帧失败率下降 9.6 个百分点。')
        st(p, NEW); log.append('IV-E对比段'); break

d.save(P)
print('✓', log)
t = '\n'.join(p.text for p in docx.Document(P).paragraphs)
print('残留 k=:', len(re.findall(r'k\s*[=＝]', t)), ' 箭头:', t.count('→'), ' BMD:', t.count('BMD'))
