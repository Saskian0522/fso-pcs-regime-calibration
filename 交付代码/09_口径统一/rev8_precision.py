# -*- coding: utf-8 -*-
"""第8轮：MI/BMD概念、充要判据、基线公平性、真实译码统计说明、校准命名、§V文字。"""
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

# ① MI / BMD 概念（去掉“部分文献亦称 GMI”）
A1 = ('本节需要区分三个相关但不等价的概念。式 (6) 给出的是输入分布与信道之间的联合互信息 MI；式 (7) 给出的是比特级互信息之和，'
      '即比特度量译码可达速率（BMD rate），部分文献亦称之为广义互信息（GMI）；两者满足 R_BMD ≤ I(X;Y)。'
      '对 256-QAM，二者在本文网格上的差异为 0–0.32 bit/符号。本文主闭环的速率判据采用 MI 包络，BMD/GMI 仅作为对照评价，'
      '用于检验结论对判据选择是否敏感（第 IV-C 节）。')
B1 = ('本节需要区分两个不同的译码度量。式 (6) 给出输入符号与接收信号之间的联合互信息 I(X;Y)；式 (7) 给出各比特位置互信息之和，'
      '即比特度量译码可达速率（BMD rate）。两者对应不同的译码度量，通常满足 R_BMD ≤ I(X;Y)；对 256-QAM，二者在本文网格上的'
      '差异为 0–0.32 bit/符号。本文主闭环采用联合互信息构建可达速率包络，BMD rate 作为对照指标，用于考察速率选择结果对'
      '评价判据的敏感性（第 IV-C 节）。')
for p in d.paragraphs:
    if A1 in p.text:
        st(p, p.text.replace(A1, B1)); log.append('MI/BMD概念'); break

# ② 充要判据 → 代理可达判据
A2 = '该帧可译的充要判据为所选配置在真实 SNR 处的互信息不低于 R，即。'
B2 = ('本文采用互信息与净信息速率的比较构建代理可达判据：当所选配置在真实 SNR 下的互信息不低于其净信息速率时，'
      '将该帧判定为代理口径下可交付。需要指出，该判据反映的是理想化可达性条件，并不等同于有限长度 LDPC 译码的实际成功条件；'
      '两者之间的偏差在第 IV-C 与 IV-D 节通过真实译码实验进一步分析。形式化写作：')
for p in d.paragraphs:
    if A2 in p.text:
        st(p, p.text.replace(A2, B2)); log.append('充要判据改代理'); break

# ③ 固定均匀 QAM 基线公平性（表3 前正文）
A3 = '表 3 汇总了五种策略与两组离散 MCS 基线的总体有效吞吐与失败率。'
B3 = ('表 3 汇总了五种策略与两组离散 MCS 基线的总体有效吞吐与失败率。需要说明，表中的固定均匀 256-QAM 参考基线取 H = 8，'
      '而当前 PAS 结构下 256-QAM 的成形熵上限为 6.67 bit/复符号，两者并不处于严格同一的 PAS 动作空间；'
      '因此表 3 中相对固定速率的增益用于衡量帧级自适应相对于固定调制配置的代理性能变化，不应理解为完整 PAS 系统的实际吞吐增益。')
for p in d.paragraphs:
    if A3 in p.text:
        st(p, p.text.replace(A3, B3)); log.append('基线公平性'); break

# ④ 真实译码等可靠性统计说明 + 六策略说明
A4 = '结果列于表 6。当退避系数分别取 k = 2.5（连续臂）与 k = 1.0（MCS 臂）时，两臂的译码成功率为 52.0% 与 51.5%，可靠性基本对齐；'
B4 = ('结果列于表 6。当退避系数分别取 k = 2.5（连续臂）与 k = 1.0（MCS 臂）时，两臂的译码成功率为 52.0% 与 51.5%。'
      '两种策略的译码成功率相差 0.5 个百分点，本文将其作为观测可靠性近似匹配的工作点，而非严格统计等效性证明。'
      '此外，虽然同一批次上六种策略均完成了完整译码，表 6 仅列出与本文结论直接相关的连续 PCS 与限幅离散 MCS 两臂；'
      '其余策略的结果用于第 IV-D 节末的对照说明，不在表中重复呈现。540 帧按湍流档分层、自 1080 个测试帧中固定抽取，'
      '抽样在观察译码结果之前确定。')
for p in d.paragraphs:
    if A4 in p.text:
        st(p, p.text.replace(A4, B4)); log.append('等可靠性统计说明'); break

# ⑤ 覆盖率置信区间措辞弱化
A5 = '名义值 90% 落在各区间内，说明校准在统计误差范围内与目标一致，但受样本量限制尚不能给出严格的分布无关保证。'
B5 = ('总体及各档经验覆盖率的 95% 置信区间均包含名义覆盖率 90%，当前测试结果未显示出与目标覆盖率的显著偏离；'
      '但由于独立信道实现数量有限，该结果仍不足以建立严格的有限样本覆盖保证。')
for p in d.paragraphs:
    if A5 in p.text:
        st(p, p.text.replace(A5, B5)); log.append('覆盖率措辞'); break

# ⑥ §V 文字错误
for p in d.paragraphs:
    t = p.text
    t2 = (t.replace('校准，，并', '校准，用于')
            .replace('并验证其对帧级预测下界与退避策略的改善作用', '用于调整不同信道条件下的安全 SNR 裕量，并改善速率决策的可靠性折中'))
    if t2 != t:
        st(p, t2); log.append('§V文字修正'); break

d.save(P)
print('✓', log)
