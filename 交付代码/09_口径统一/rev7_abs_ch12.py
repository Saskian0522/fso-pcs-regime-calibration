# -*- coding: utf-8 -*-
"""第7轮：摘要（中英）、第一章合并研究缺口、第二章固定速率定位与20dB表述。"""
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

# ============ 中文摘要（按新建议版） ============
ABS = ('摘　要：大气湍流引起的信道衰落使自由空间光通信（FSO）链路的接收信噪比（SNR）呈现时变波动，'
'给概率星座整形（PCS）系统的帧级速率自适应带来挑战。由于成形配置需要在数据帧发送前确定，预测误差可能导致发送端'
'选择超出当前信道可支持范围的成形参数，进而引起整帧译码失败。针对这一问题，本文提出一种基于帧级 SNR 预测与'
'风险感知退避的 FSO-PCS 速率自适应方法。首先，建立考虑大气湍流相位扰动和单模光纤耦合效应的逐帧等效 SNR 模型，'
'并通过数值互信息计算构建不同调制阶数和成形熵下的可达速率表；其次，利用轻量级门控循环单元（GRU）预测下一帧 SNR，'
'并根据多种子预测结果的离散度构造动态退避裕量，实现面向未来帧信道状态的成形配置选择。仿真结果表明，GRU 一步预测'
'RMSE 为 2.214 dB；在代理可达率判据下，所提闭环方法的有效吞吐达到 3.049 bit/复符号，较离散 MCS 基线提高 11.9%。'
'进一步通过完整 PAS-DVB-S2 LDPC 链路验证，在译码成功率基本一致的条件下，连续 PCS 的译码吞吐较施加相同速率上限的'
'离散 MCS 提高 22.9%，配对重采样得到的 95% 置信区间为 [18.1%, 27.9%]。此外，基于湍流档位的残差分位数校准将'
'代理判据下的整帧失败率由 22.1% 降至 16.0%，有效吞吐为 3.015 bit/复符号。研究表明，结合帧级信道预测与风险感知退避，'
'有助于发挥 PCS 细粒度速率调节的优势，并改善时变湍流条件下的速率选择可靠性。')
for p in d.paragraphs:
    if p.text.strip().startswith('摘　要'):
        st(p, ABS); log.append('中文摘要'); break

# ============ 英文摘要 ============
EN = ('Abstract: Channel fades induced by atmospheric turbulence make the received signal-to-noise ratio (SNR) of free-space optical '
'(FSO) links fluctuate over time, which challenges frame-level rate adaptation in probabilistic constellation shaping (PCS) systems. '
'Because the shaping configuration must be fixed before a data frame is transmitted, prediction errors may lead the transmitter to '
'select shaping parameters beyond what the current channel can support, resulting in whole-frame decoding failure. This paper proposes '
'an FSO-PCS rate adaptation method based on frame-level SNR prediction and risk-aware back-off. First, a frame-level effective SNR '
'model accounting for turbulent phase perturbation and single-mode-fiber coupling is established, and a numerical achievable-rate table '
'is constructed by mutual-information calculation for different modulation orders and shaping entropies. Second, a lightweight gated '
'recurrent unit (GRU) predicts the next-frame SNR, and a dynamic back-off margin is constructed from the dispersion among multi-seed '
'predictions, enabling shaping-configuration selection oriented to the future frame state. Simulations show a one-step prediction RMSE '
'of 2.214 dB. Under the surrogate achievable-rate criterion, the proposed closed loop attains a goodput of 3.049 bit/complex symbol, '
'11.9% above a discrete-MCS baseline. The scheme is further verified on a complete PAS-DVB-S2 LDPC chain: under nearly identical '
'decoding success rates, continuous PCS improves the decoded goodput by 22.9% over discrete MCS subject to the same maximum-rate '
'constraint, with a 95% confidence interval of [18.1%, 27.9%] obtained by paired resampling. In addition, per-regime residual-quantile '
'calibration reduces the overall frame failure rate under the surrogate criterion from 22.1% to 16.0%, while the goodput remains '
'3.015 bit/complex symbol. These results indicate that combining frame-level channel prediction with risk-aware back-off helps '
'exploit the fine-grained rate tunability of PCS and improves the reliability of rate selection over time-varying turbulent channels.')
for p in d.paragraphs:
    if p.text.strip().startswith('Abstract'):
        st(p, EN); log.append('英文摘要'); break

# ============ 第一章：合并两段研究现状 ============
# 删除“现有工作沿三条路线”段，并把三层缺口段改写为唯一的缺口总结
OLD_ROUTES = None
for p in d.paragraphs:
    if p.text.strip().startswith('现有工作沿三条路线'):
        OLD_ROUTES = p; break
OLD_GAP = None
for p in d.paragraphs:
    if p.text.strip().startswith('综上，现有研究在三个层面存在缺口'):
        OLD_GAP = p; break

MERGED = ('现有研究沿三条路线展开。其一是慢变量建链预测，其时间分辨率在分钟量级[14],[15]，无法支撑逐帧决策；'
          '其二是帧级预测与速率决策[16]–[18]，虽已逼近帧级节拍，但决策动作仍限于链路切换、功率回退或离散调制编码方案（MCS）[19]；'
          '其三是 PCS 自适应研究[9],[10]，它们普遍假设发送端已知瞬时信道状态信息，且由点预测均值直接驱动选熵。'
          '检测[20]–[22]与波前补偿[23],[24]属不同研究方向，射频领域“预测与不确定度结合”的范式[25]–[27]亦未在 FSO-PCS 闭环中验证。'
          '由此可归纳出本文关注的三个层面缺口。信道感知层面：慢变量预测的时间分辨率与 FSO 帧级等效信噪比的显著波动[11]–[13]不匹配。'
          '速率决策层面：与传统离散 MCS 相比，PCS 的成形熵能提供更细粒度的净速率调节，但其优势依赖于发送端对下一帧信道状态的准确判断；'
          '当预测结果偏乐观时，成形熵可能超过实际信道所能支持的范围，从而导致整帧译码失败。因此，仅优化 SNR 点预测误差并不足以保证'
          '速率自适应系统的可靠性，还需将预测不确定度纳入速率决策过程。性能评价层面：可达速率多采用香农近似加手调系数，'
          '数据按帧随机切分导致序列泄漏[28]，且缺乏从代理指标到真实译码的分层验证。')
if OLD_ROUTES is not None:
    st(OLD_ROUTES, MERGED); log.append('合并研究现状')
if OLD_GAP is not None:
    st(OLD_GAP, ''); log.append('删除重复缺口段')

# ============ 贡献段凝练 ============
NEW14 = ('针对上述缺口，本文把速率自适应建模为“预测—退避—选熵”的帧级闭环，主要贡献如下。'
         '（1）建立面向湍流 FSO 链路的帧级 SNR 预测与 PCS 速率自适应框架，将相位屏演化、单模光纤耦合与下一帧成形配置选择'
         '纳入统一闭环，并采用独立信道实现划分数据集。'
         '（2）提出基于多种子 GRU 预测离散度的风险感知退避方法，将预测模型间的分歧程度引入安全 SNR 计算，'
         '降低预测偏乐观引起的速率选择失配。'
         '（3）建立代理可达率评价与完整 PAS-DVB-S2 LDPC 译码相结合的分层验证流程，通过等可靠性对照分析 PCS 相对于离散 MCS '
         '的实际译码吞吐优势，并考察退避策略的时间尺度适用边界。'
         '与已有工作相比，本文的差异不在预测器结构，而在决策层与评价层。')
for p in d.paragraphs:
    if p.text.strip().startswith('针对上述三个层面的缺口，本文把速率自适应建模为'):
        st(p, NEW14); log.append('贡献凝练'); break

# ============ 第二章：固定速率定位 ============
A = '固定速率策略取 M = 256、H = 8 bit 的均匀 256-QAM，净速率 6.667 bit/复符号。'
B = (A + '需说明，固定速率策略作为传统均匀 QAM 参考基线，用于表征固定调制配置下的性能；其与成形 PCS 动作空间在 PAS 可实现性方面'
        '并不完全等价，故相关结果主要用于系统级参考比较。')
for p in d.paragraphs:
    if A in p.text:
        st(p, p.text.replace(A, B)); log.append('固定速率定位'); break

# ============ 第二章：20 dB 表述谨慎化 ============
A2 = '本文取 20 dB 作为标称工作点（对应 1 km 晴空链路在 100 mW 发射、10 mm 口径、APD 接收下的常见电平），并在第 IV-C 节给出 15/20/25/30 dB 的完整扫描'
B2 = '本文选择 20 dB 作为标称仿真工作点，并在 15–30 dB 范围内开展敏感性分析，以考察主要结论对标称 SNR 选择的依赖性（第 IV-C 节）'
for p in d.paragraphs:
    if A2 in p.text:
        st(p, p.text.replace(A2, B2)); log.append('20dB表述'); break

d.save(P)
print('✓', log)
