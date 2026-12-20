# -*- coding: utf-8 -*-
"""第6轮：σ段、IV-C三层、IV-D/E、§V局限与未来工作、具体文字问题。"""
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

# ① σ 段落替换（从子串到段末）
for p in d.paragraphs:
    k = p.text.find('σ 反映的是训练初始化离散度而非观测噪声：')
    if k >= 0:
        NEW = ('需要指出，上述 σ 反映的是模型初始化与训练过程引起的预测离散度，并不等同于经过概率校准的预测区间。'
               '其与一步误差的 Pearson/Spearman 相关为 0.43/0.48，k = 1.5 时的实际覆盖率为 77.6%，尚未达到名义水平。'
               '因此本文不将其解释为具有明确覆盖概率的统计置信区间，而仅作为帧间相对风险变化的辅助指标，用于动态调整退避裕量；'
               '对应的可靠性校准在第 III-C 节与第 IV-E 节另行讨论。')
        st(p, p.text[:k] + NEW); log.append('σ 段'); break

# ② IV-C 三层结构
OLD = None
for p in d.paragraphs:
    if p.text.strip().startswith('退避系数 k 由物理下界与验证集上界共同确定'):
        OLD = p; break
if OLD is not None:
    t = OLD.text
    # 在 71.3% 之后补"门限偏差小≠帧级判决一致"
    A = '这说明第 III-A 节的门限锚定刻画的是“门限附近”的偏差'
    ADD = ('由此可见，门限锚定实验只能说明 MI 判据在单一调制配置的 AWGN 门限附近具有较小的 SNR 偏差；'
           '当该判据用于时变湍流信道的逐帧决策时，有限长度编码、成形增益近似与帧间信道变化会共同影响实际译码结果，'
           '门限层面的偏差较小并不意味着帧级判决能够完全一致。')
    t2 = t.replace(A, ADD + A) if A in t else t
    st(OLD, t2); log.append('IV-C 门限偏差澄清')

# ③ IV-C 边界结论软化
for p in d.paragraphs:
    if '预测驱动的自适应只在 Tframe/τc ≤ 1 的时间尺度窗口内有效，窗口之外退避的收益随之消失' in p.text:
        st(p, p.text.replace(
            '预测驱动的自适应只在 Tframe/τc ≤ 1 的时间尺度窗口内有效，窗口之外退避的收益随之消失',
            '帧级预测与退避的性能受信道时间相关性与预测不确定度有效性的共同影响：当帧周期与相干时间相匹配、历史帧仍包含下一帧的'
            '有效状态信息时，退避能够抑制过于乐观的速率选择；当信道变化加快或离散度无法反映实际误差时，退避的额外收益可能减弱甚至消失。'
            '因此 Tframe/τc 应作为判断预测有效性的时间尺度指标，而不能单独作为退避收益的充分判据'))
        log.append('IV-C 边界软化'); break

# ④ IV-D 标题
for p in d.paragraphs:
    if p.text.strip() == 'D. 成形星座上的判据验证与真实译码对照':
        st(p, 'D. 成形 PAS 验证与真实译码性能比较'); log.append('IV-D 标题'); break

# ⑤ 表6 对照条件精确化
for p in d.paragraphs:
    if '两臂采用同一形式的退避规则（k 可不同）' in p.text:
        st(p, p.text.replace('两臂采用同一形式的退避规则（k 可不同）',
                             '两臂采用相同形式的退避规则，并在相同速率上限下分别调整退避系数，以实现译码成功率基本一致的比较条件'))
        log.append('IV-D 条件精确化'); break

# ⑥ IV-E 标题与结尾
for p in d.paragraphs:
    if p.text.strip() == 'E. 分档可靠性校准与风险约束':
        st(p, 'E. 基于分档残差校准的可靠性约束'); log.append('IV-E 标题'); break
for p in d.paragraphs:
    if p.text.strip().startswith('性能上，按上述经验分位数标定后'):
        st(p, p.text + '这表明，分档校准的主要价值在于改善不同湍流条件下的可靠性折中，'
                       '而非单纯追求更高的平均吞吐——它在代理有效吞吐基本保持的同时，把“已发送但译码失败”的报废率由 12.1% 降至 3.6%。')
        log.append('IV-E 结尾'); break

# ⑦ §V 局限四类 + 未来工作去重
for p in d.paragraphs:
    if p.text.strip().startswith('本文的主要局限在于评价口径'):
        st(p, ('本文的局限主要有四类。其一，评价口径：闭环以离线可达速率表作为译码代理，DVB-S2 锚定显示其门限偏差不超过 0.75 dB，'
               '但 20 dB 下代理与真实译码的判决一致率仅为 71.3%，四档乐观幅度为 40/18/28/27 个百分点；因此代理有效吞吐主要用于分析'
               '不同速率决策策略的相对趋势，不能直接作为完整 PAS-DVB-S2 系统的实际吞吐预测。其二，不确定度刻画：多种子预测离散度'
               '并非严格校准的概率置信区间，仅用于帧间风险的相对排序。其三，工作点覆盖：当前 PAS 比特组装结构仅支持 64-QAM 与 256-QAM '
               '的部分成形工作点，4-QAM 与 16-QAM 未纳入完整译码验证。其四，硬件因素：等效基带模型尚未计入到达角抖动、器件非线性与'
               'MZM 频响等因素。'))
        log.append('§V 局限四类'); break

t_all = '\n'.join(p.text for p in d.paragraphs)
for p in d.paragraphs:
    if '并验证其对帧级预测下界与退避策略的改善作用' in p.text and p.text.count('并验证其对帧级预测下界与退避策略的改善作用') > 1:
        st(p, p.text.replace('并验证其对帧级预测下界与退避策略的改善作用', '', 1)); log.append('未来工作去重'); break

# ⑧ 具体文字问题
for p in d.paragraphs:
    t = p.text
    t2 = t.replace('的的主要原因', '的主要原因').replace('240 Hz − − 1.0%', '240 Hz 下为 −1.0%')
    if t2 != t:
        st(p, t2); log.append('文字问题'); break

d.save(P)
print('✓', log)
