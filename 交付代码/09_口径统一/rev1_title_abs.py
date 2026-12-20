# -*- coding: utf-8 -*-
"""第1轮：题目、中英摘要、关键词、评价指标定义段、全局表达替换。"""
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
ps = d.paragraphs
# ---------- 题目 ----------
T_CN = '基于帧级信噪比预测与风险感知退避的自由空间光通信概率星座整形速率自适应'
T_EN = 'Frame-Level SNR Prediction and Risk-Aware Back-off for Probabilistic Constellation Shaping in Free-Space Optical Links'
for i, p in enumerate(ps[:4]):
    t = p.text.strip()
    if t.startswith('基于帧级') and '自由空间光通信' in t:
        st(p, T_CN); log.append('中文题目')
    elif t.startswith('Frame-Level') and 'Continuous-Rate' in t:
        st(p, T_EN); log.append('英文题目1')
    elif t.startswith('in Free-Space Optical Links'):
        st(p, ''); log.append('英文题目2清空')

# ---------- 中文摘要 ----------
ABS = ('摘　要：大气湍流引起的信道衰落会导致自由空间光通信（FSO）链路的接收信噪比（SNR）发生时变波动，'
'传统基于瞬时信道估计或离散调制编码方案的速率自适应方法难以充分利用概率星座整形（PCS）的细粒度速率调节能力；'
'此外，预测误差可能使发送端选择超出信道可支持范围的成形配置，从而引起整帧译码失败。针对上述问题，本文提出一种'
'基于帧级 SNR 预测与不确定度感知退避的 FSO-PCS 速率自适应方法。首先，基于比特度量蒙特卡洛方法构建不同调制阶数'
'及成形熵下的数值可达熵表，建立统一的净信息速率评价准则；其次，利用轻量级门控循环单元（GRU）预测下一帧 SNR，'
'并根据多种子预测离散度构造风险感知退避裕量，实现面向未来帧信道状态的成形熵选择。仿真结果表明，所设计的 GRU '
'预测器一步预测 RMSE 为 2.214 dB；在代理判据口径下，所提闭环方法的有效吞吐达到 3.049 bit/复符号，'
'较离散 MCS 基线提高 11.9%。进一步通过完整 PAS-DVB-S2 LDPC 链路进行验证，在译码成功率基本一致的条件下，'
'连续 PCS 的译码吞吐较速率受限的离散 MCS 提高 22.9%，配对重采样得到的 95% 置信区间为 [18.1%, 27.9%]。'
'此外，分档退避校准使代理口径下的整帧失败率由 22.1% 降至 16.0%，同时有效吞吐保持在 3.015 bit/复符号。'
'研究结果表明，结合帧级信道预测与风险感知速率决策，有助于发挥 PCS 的细粒度速率调节能力，'
'并改善湍流信道下的传输可靠性。')
for p in ps:
    if p.text.strip().startswith('摘　要'):
        st(p, ABS); log.append('中文摘要'); break

# ---------- 关键词 ----------
KW = '关键词：自由空间光通信；概率星座整形；帧级信噪比预测；风险感知退避；速率自适应'
for p in ps:
    if p.text.strip().startswith('关键词'):
        st(p, KW); log.append('中文关键词'); break

# ---------- 英文摘要 ----------
EN = ('Abstract: Channel fades induced by atmospheric turbulence cause time-varying fluctuations of the received signal-to-noise '
'ratio (SNR) in free-space optical (FSO) links, and rate adaptation based on instantaneous channel estimation or discrete '
'modulation and coding schemes cannot fully exploit the fine-grained rate tuning capability of probabilistic constellation '
'shaping (PCS). Moreover, prediction errors may lead the transmitter to select a shaping configuration beyond what the channel '
'can support, resulting in whole-frame decoding failure. This paper proposes an FSO-PCS rate adaptation method based on '
'frame-level SNR prediction and uncertainty-aware back-off. First, a numerical achievable-entropy table is constructed by '
'bit-metric Monte-Carlo simulation for different modulation orders and shaping entropies, establishing a unified net information '
'rate criterion. Second, a lightweight gated recurrent unit (GRU) predicts the next-frame SNR, and a risk-aware back-off margin '
'is constructed from the multi-seed prediction dispersion, enabling shaping-entropy selection oriented to the future frame state. '
'Simulation results show a one-step prediction RMSE of 2.214 dB. Under the surrogate criterion, the proposed closed loop attains '
'a goodput of 3.049 bit/complex symbol, 11.9% above a discrete-MCS baseline. The scheme is further verified on a complete '
'PAS-DVB-S2 LDPC chain: under nearly identical decoding success rates, continuous PCS improves the decoded goodput by 22.9% '
'over rate-capped discrete MCS, with a 95% confidence interval of [18.1%, 27.9%] obtained by paired resampling. In addition, '
'per-regime back-off calibration reduces the frame failure rate under the surrogate criterion from 22.1% to 16.0% while '
'maintaining a goodput of 3.015 bit/complex symbol. These results indicate that combining frame-level channel prediction with '
'risk-aware rate decision helps exploit the fine-grained rate tunability of PCS and improves transmission reliability over '
'turbulent channels.')
for p in ps:
    if p.text.strip().startswith('Abstract'):
        st(p, EN); log.append('英文摘要'); break
for p in ps:
    if p.text.strip().startswith('Index Terms'):
        st(p, 'Index Terms: free-space optical communication; probabilistic constellation shaping; frame-level SNR prediction; '
              'risk-aware back-off; rate adaptation'); log.append('英文关键词'); break

# ---------- 全局表达替换 ----------
REPL = [
    ('连续速率旋钮', '细粒度速率调节机制'),
    ('整帧白传', '所选速率超出可译码范围'),
    ('贴着可达曲线上沿取值', '选择接近代理可达率边界的速率配置'),
    ('预测器未过拟合', '当前训练设置下未观察到明显过拟合'),
    ('必然结果，也解释了', '的主要原因，也解释了'),
    ('是“预测偏乐观导致整帧白传”的必然结果', '反映了“预测偏乐观导致所选速率超出可译码范围”这一主要成因'),
]
cnt = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in REPL:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); cnt += 1
log.append(f'表达替换[{cnt}段]')

# ---------- 评价指标定义段（§II 末尾） ----------
MENT = ('为统一后文的表述，此处明确四类评价指标：代理有效吞吐指由可达熵判据 MI ≥ R 判定的交付帧净速率均值，'
        '用于评估策略的潜在收益；译码吞吐指由真实 LDPC 译码成败判定的交付帧净速率均值，用于评估实际链路性能；'
        '报废率为已发送但译码失败的帧所占比例；未发率为无可行速率因而未发送的帧所占比例；'
        '整帧失败率为报废率与未发率之和。除特别说明外，本文所报“有效吞吐”均指代理有效吞吐。')
anchor = None
for p in d.paragraphs:
    if p.text.strip().startswith('归一化用 z-score') or '需区分三个统计层面' in p.text:
        anchor = p; break
if anchor is not None:
    st(anchor, anchor.text + MENT); log.append('指标定义段')

d.save(P)
print('✓', log)
