# -*- coding: utf-8 -*-
"""第10轮：第一章范围与创新收敛、第二章物理链解释、图11措辞限定、IV-A结尾、§V口径。"""
import docx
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

# ① 第一章：收紧“普遍假设”
A1 = '它们普遍假设发送端已知瞬时信道状态信息'
B1 = '其中部分研究假设发送端已知瞬时信道状态信息'
for p in d.paragraphs:
    if A1 in p.text:
        st(p, p.text.replace(A1, B1)); log.append('普遍→部分'); break

# ② 第一章：研究范围限定（加在贡献段末）
A2 = '与已有工作相比，本文的差异不在预测器结构，而在决策层与评价层。'
B2 = ('与已有工作相比，本文的差异不在预测器结构，而在决策层与评价层。需要限定本文的研究范围：'
      '全文验证基于模型驱动的帧级等效 SNR 与 PAS 译码闭环，即由相位屏传播与单模光纤耦合计算得到等效信噪比、'
      '再经 LDPC 译码验证，尚未开展实际 FSO 光链路的硬件实验；相应地，本文结论适用于该建模框架下的系统设计，'
      '而非对某一具体链路的现场性能预测。')
for p in d.paragraphs:
    if A2 in p.text and '研究范围' not in p.text:
        st(p, p.text.replace(A2, B2)); log.append('研究范围限定'); break

# ③ 第二章：式(3)(4)后补物理量关系
A3 = '仿真设 r₀ = 20/5/2/1 mm 四档。'
B3 = ('上述两式的物理含义可拆解为四步：其一，湍流相位扰动使接收面上的光场产生附加相位起伏与强度调制，破坏理想平面波前的相干性；'
      '其二，受扰光场与 SMF 的 LP01 模做重叠积分，重叠份额越高则耦合效率 ηc 越接近 1，波前畸变与光斑漂移都会降低该份额；'
      '其三，耦合进光纤的光功率与 ηc 成正比，并叠加接收机噪声；其四，由该功率与噪声功率之比即得逐帧等效 SNR。'
      '因此，帧间 SNR 的起伏本质上源于光场在湍流中的时间演化，而非人为添加的随机扰动。'
      '仿真设 r₀ = 20/5/2/1 mm 四档。')
for p in d.paragraphs:
    if A3 in p.text and '物理含义可拆解' not in p.text:
        st(p, p.text.replace(A3, B3)); log.append('物理链解释'); break

# ④ 图11 措辞限定
A4 = '这表明 MI 判据对成形星座同样成立，其精度不随成形程度变化。'
B4 = ('这表明在本文验证的成形工作点与所用码结构下，MI 判据对应的译码门限对成形深度不敏感；'
      '该观察限于已覆盖的 64-QAM 与 256-QAM 成形配置，不外推至其他调制阶数或码结构。')
for p in d.paragraphs:
    if A4 in p.text:
        st(p, p.text.replace(A4, B4)); log.append('图11措辞'); break

# ⑤ IV-A 结尾：精度≠决策安全
A5 = '这说明本文方法的性能提升并非依赖某一特定网络结构，而主要来自预测结果与风险退避机制联合形成的决策规则。'
B5 = (A5 + '还需强调，预测精度较高并不等于速率决策安全：即使一步 RMSE 较低，若预测偏乐观，仍可能选出超出信道支撑能力的'
         '成形配置而导致整帧失败，这一分离现象在第 IV-B 与第 IV-D 节分别以失败率与真实译码结果给出。')
for p in d.paragraphs:
    if A5 in p.text and '预测精度较高并不等于' not in p.text:
        st(p, p.text.replace(A5, B5)); log.append('IV-A 精度≠安全'); break

# ⑥ §V：16.0% 明确为代理口径 + 退避结论收敛
for p in d.paragraphs:
    t = p.text
    if '分档校准后进一步降至 16.0%' in t:
        st(p, t.replace('分档校准后进一步降至 16.0%', '分档经验校准后该代理口径失败率进一步降至 16.0%（注意该值为代理判据口径，非真实 LDPC 译码失败率）'))
        log.append('§V 16.0%口径'); break

for p in d.paragraphs:
    if '第三，不确定度退避具有适用条件' in p.text:
        t = p.text
        if '其主要价值在于改善速率选择的可靠性' not in t:
            st(p, t.replace('第三，不确定度退避具有适用条件：',
                            '第三，不确定度退避具有适用条件，其主要价值在于改善速率选择的可靠性，而非普遍提高吞吐：'))
            log.append('§V 退避收敛'); break

d.save(P)
print('✓', log)
