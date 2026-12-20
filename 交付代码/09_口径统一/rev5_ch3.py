# -*- coding: utf-8 -*-
"""第5轮·第三章：III-A 标题与术语、MI/BMD 关系、III-B 压缩、III-C 参数分工、算法双模式。"""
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

# ① III-A 标题
A1 = 'A. 比特度量蒙特卡洛（BMC-MC）评估可达熵表'
B1 = 'A. 基于蒙特卡洛互信息计算的可达速率表'
for p in d.paragraphs:
    if p.text.strip() == A1:
        st(p, B1); log.append('III-A 标题'); break

# ② MI/BMD/GMI 关系段（明确主闭环用 MI）
OLD2 = None
for p in d.paragraphs:
    if p.text.strip().startswith('严格而言，式 (7) 计算的是比特级互信息之和'):
        OLD2 = p; break
NEW2 = ('本节需要区分三个相关但不等价的概念。式 (6) 给出的是输入分布与信道之间的联合互信息 MI；式 (7) 给出的是比特级互信息之和，'
        '即比特度量译码可达速率（BMD rate），部分文献亦称之为广义互信息（GMI）；两者满足 R_BMD ≤ I(X;Y)。'
        '对 256-QAM，二者在本文网格上的差异为 0–0.32 bit/符号。本文主闭环的速率判据采用 MI 包络，BMD/GMI 仅作为对照评价，'
        '用于检验结论对判据选择是否敏感（第 IV-C 节）。以 MI 为判据的物理含义是：只有所选配置在真实 SNR 处的互信息不低于'
        '所选净速率时，该帧才视为可交付；该选择相对 0.92log₂(1+γ) 的工程拟合曲线偏保守（后者仅为对照用的经验近似，'
        '并非严格容量上界）。每点 2.5×10³ 符号，在 −6~26 dB 网格上求包络（样本量与方差控制见[36]），并拟合为香农形式（式 (8)–(9)）；'
        '为抑制低 SNR 段的抽样波动，包络沿信噪比方向作单调平滑，拟合残差 RMSE 为 0.172 bit/符号。')
if OLD2 is not None:
    st(OLD2, NEW2); log.append('MI/BMD/GMI 关系')

# ③ 术语：可达熵 → 可达净速率（保留定义句）
REP3 = [('故取互信息包络作为可达熵：', '故取互信息包络作为可达净速率的上界：'),
        ('记各配置熵曲线的逐点上包络为 hach', '记各配置可达净速率的逐点上包络为'),
        ('可支持成形熵，', '可支持的最大成形熵，')]
c = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in REP3:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); c += 1
log.append(f'术语统一[{c}段]')

# ④ III-B 压缩 GRU 基础 + σ 界定（用建议表述替换）
OLD4 = None
for p in d.paragraphs:
    if p.text.strip().startswith('σ 反映的是训练初始化离散度而非观测噪声'):
        OLD4 = p; break
NEW4 = ('需要指出，上述 σ 反映的是模型初始化与训练过程引起的预测离散度，并不等同于经过概率校准的预测区间。'
        '其与一步预测误差的 Pearson/Spearman 相关为 0.43/0.48，k = 1.5 时的实际覆盖率为 77.6%，尚未达到名义水平。'
        '因此本文不将其解释为具有明确覆盖概率的统计置信区间，而仅作为帧间相对风险变化的辅助指标，用于动态调整退避裕量；'
        '对应的可靠性校准在第 III-C 节与第 IV-E 节另行讨论。')
if OLD4 is not None:
    st(OLD4, NEW4); log.append('III-B σ 界定')

# ⑤ III-C：参数分工前置 + 两种模式 + 算法 1
OLD5 = None
for p in d.paragraphs:
    if p.text.strip().startswith('退避门限、熵选择与帧交付指示定义为'):
        OLD5 = p; break
if OLD5 is not None:
    t = OLD5.text
    # 在引导句后立刻解释两个参数
    ANCH = '两种形式共用式 (15)–(17) 的选熵与交付判据：'
    ADD = ('两参数分工明确：固定裕量 m₀ 用于补偿预测器与代理判据的基础偏差（其取值由第 III-A 节的 LDPC 锚定给出），'
           '动态裕量 kσ 则依据不同预测种子间的分歧程度调整风险水平，二者的物理含义不应混为一谈。'
           '两种形式共用式 (15)–(17) 的选熵与交付判据：')
    t2 = t.replace(ANCH, ADD) if ANCH in t else t
    st(OLD5, t2); log.append('III-C 参数分工')

OLD6 = None
for p in d.paragraphs:
    if '算法 1 给出完整的速率决策流程' in p.text:
        OLD6 = p; break
if OLD6 is not None:
    t = OLD6.text
    pre = t.split('算法 1')[0]
    NEW6 = (pre + '本文的速率决策包含两种工作模式：代理评价模式用于分析预测与退避机制的潜在性能，'
            '不对全部动作施加 PAS 可实现约束；完整 PAS 验证模式则进一步施加熵与 FEC 码率约束，'
            '并通过实际编码与译码结果评价系统性能。第 IV-B、IV-C 节对应代理评价模式，第 IV-D 节对应完整 PAS 验证模式。\n'
            '算法 1（不确定度感知的 PCS 速率决策）步骤如下：(1) 获取最近 W 帧 SNR；(2) 由 GRU 集成预测下一帧均值 μ 与离散度 σ；'
            '(3) 计算安全 SNR，经验模式取 γ_safe = μ − m₀ − kσ，校准模式取 γ_safe = μ − m_q(ℓ)；'
            '(4) 在 γ_safe 处查询可达速率表；(5) 生成候选 (M, H, R) 配置集合；(6) 按当前评价模式执行可行性筛选'
            '（完整 PAS 模式施加 H ≤ r_FEC·log₂M）；(7) 在可行集合中选择净速率最大的配置；(8) 于下一帧发送前完成成形配置更新。\n'
            '【校准门限】' + t.split('【校准门限】')[1] if '【校准门限】' in t else '')
    st(OLD6, NEW6); log.append('算法 1 双模式')

d.save(P)
print('✓', log)
