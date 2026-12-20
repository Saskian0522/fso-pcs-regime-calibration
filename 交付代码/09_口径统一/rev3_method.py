# -*- coding: utf-8 -*-
"""第3轮：§II 物理过程与过渡句；§III 三部分化、可达熵定义、选型理由、退避机理、算法流程。"""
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

# ============ §II-A 过渡句 ============
A = '预测器以过去 W = 10 帧 SNR 为输入，输出下一帧均值 μ 与离散度 σ，构成退避门限并查熵表得到熵与速率（第 III 节）。'
B = (A + '因此，本文研究的关键并非依据当前帧的瞬时 SNR 进行速率选择，而是利用已观测的历史帧构建下一帧信道状态的预测，'
        '并在反馈时延约束下提前确定下一帧的成形配置——这正是 PCS 成形熵“必须提前锁定”这一约束所决定的。')
for p in d.paragraphs:
    if A in p.text:
        st(p, p.text.replace(A, B)); log.append('II-A 过渡句'); break

# ============ §II-B 物理链重排：补一句因果链说明，弱化星座示例的物理描述 ============
A2 = '相位屏由 FFT 叠加三级次谐波生成[32]，按 Taylor 冻结流平移。'
B2 = ('相位屏由 FFT 叠加三级次谐波生成[32]，按 Taylor 冻结流平移。由此形成的物理链条为：湍流相位屏随时间演化 → 相位屏随风平移使'
      '接收光场起伏 → 单模光纤耦合效率随光场起伏变化 → 由接收功率与等效噪声模型换算为逐帧等效 SNR。下述设计均围绕这一链条展开。')
for p in d.paragraphs:
    if A2 in p.text:
        st(p, p.text.replace(A2, B2)); log.append('II-B 因果链'); break

# ============ §II-C 压缩提示 ============
A3 = '归一化用 z-score'
if any(A3 in p.text for p in d.paragraphs):
    for p in d.paragraphs:
        if p.text.strip().startswith('每档生成 25 个独立相位屏实现'):
            st(p, p.text + '上述参数的完整取值统一列于表 1，正文不再重复。'); log.append('II-C 指向表1'); break

# ============ §III-A 可达熵定义 ============
A4 = '故取互信息包络作为可达熵：'
B4 = ('本文所称的可达熵，是指在给定调制阶数、成形分布及等效 SNR 条件下，由数值互信息评价得到的可支持成形熵，'
      '并进一步通过 FEC 冗余换算为对应的净信息速率；该指标用于速率选择与代理性能评价，不直接等同于具体有限长度编码器的实际译码门限。'
      '故取互信息包络作为可达熵：')
for p in d.paragraphs:
    if A4 in p.text:
        st(p, p.text.replace(A4, B4)); log.append('III-A 可达熵定义'); break

# ============ §III-B 选型理由 ============
A5 = 'σ 反映的是训练初始化离散度而非观测噪声：'
B5 = ('选择 GRU 而非 LSTM 或一维卷积网络的理由有三：其参数更少（657 个）、在同等参数量下精度相当（第 IV-A 节给出同参数量对照），'
      '且在 CPU 上的推理延迟满足 60 Hz 帧率要求。输入窗长取 10 帧，是在“覆盖约 1 个帧域相干时间（1.7–4.1 帧）”与'
      '“不使参数量与延迟上升”之间的折中，窗长消融见第 IV-A 节。采用 5 个随机种子，是因为单一网络的初始化波动无法反映'
      '预测的稳定性；多种子输出兼具两个功能：其均值 μ 用于估计下一帧信道状态，其离散度 σ 用于表征不同预测模型给出结果的分歧程度，'
      '即 u = σ，仅用于风险裕量的相对缩放，而不作为已校准的置信区间。'
      'σ 反映的是训练初始化离散度而非观测噪声：')
for p in d.paragraphs:
    if A5 in p.text:
        st(p, p.text.replace(A5, B5)); log.append('III-B 选型理由'); break

# ============ §III-C 退避机理 + m0/k 分工 + 算法流程 ============
A6 = '【校准门限】'
B6 = ('退避机制的物理含义如下：当不同预测种子对下一帧信道状态给出高度一致的结果时，σ 较小，退避裕量相应减小，'
      '系统可以选择更高的成形熵以利用信道容量；当各预测种子的结果分歧增大时，说明当前信道状态的预测稳定性下降，'
      '此时增大裕量以降低因预测偏乐观导致的速率选择失配。其中，固定裕量 m₀ 用于补偿预测器与判据的基础偏差'
      '（由第 III-A 节的 LDPC 锚定给出），离散度项 kσ 则提供随预测稳定性动态变化的风险裕量；二者分工明确，'
      '避免将式 (14) 理解为一个纯粹的经验参数组合。\n'
      '算法 1 给出完整的速率决策流程：输入最近 W 帧 SNR 序列、GRU 集成与可达熵表；输出下一帧的星座阶数 M* 与成形熵 H*。'
      '步骤为：(1) 读取最近 W 帧 SNR；(2) 由 GRU 集成预测下一帧均值 μ 与离散度 σ；(3) 计算安全 SNR γ_safe = μ − m₀ − kσ'
      '（或校准形式 μ − m_q(ℓ)）；(4) 在 γ_safe 处查询可达熵表；(5) 按 PAS 可实现约束 H ≤ r_FEC·log₂M 筛除不可实现候选；'
      '(6) 在可行集合中选择净速率最大的配置；(7) 于下一帧发送前完成配置更新。\n'
      '【校准门限】')
for p in d.paragraphs:
    if A6 in p.text:
        st(p, p.text.replace(A6, B6)); log.append('III-C 机理+算法流程'); break

d.save(P)
print('✓', log)
