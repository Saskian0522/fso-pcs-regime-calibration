# -*- coding: utf-8 -*-
"""按最新稿重写摘要（中/英）与结论，并清除“旧稿/15 dB 对比”类表述。"""
import docx
from docx.oxml.ns import qn

PATH = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\修改R公式_已对齐V4_20261124_r2.docx"
d = docx.Document(PATH)


def set_text(p, text):
    runs = p.runs
    rpr = runs[0]._element.find(qn('w:rPr')) if runs else None
    for r in list(runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


ABS_CN = ('摘　要：大气湍流引起的帧级信噪比深衰落严重制约自由空间光通信（FSO）性能，而概率星座整形（PCS）的'
          '成形熵与星座阶数须在发送前依据历史信道选定，偏乐观的点预测极易高估可达速率并造成整帧译码报废。'
          '为此，本文提出一种基于帧级“预测—退避—选熵”闭环的连续速率自适应方法。首先，用比特度量蒙特卡洛构建 '
          'Maxwell–Boltzmann 成形 M-QAM 的实测可达熵表，以净速率 R = H − (1 − r_FEC)log₂M 统一评价口径，'
          '并用 DVB-S2 LDPC 实测译码门限把判据偏差标定在 0.75 dB 以内；其次，将 657 参数轻量级门控循环单元（GRU）'
          '的多种子预测离散度显式引入退避门限，使速率选择具备风险感知能力。基于修正 von Kármán 相位屏构建四档'
          '湍流信道，按独立实现切分数据集以杜绝序列泄漏，并经 cluster bootstrap 显著性检验。仿真表明，GRU 一步'
          '预测 RMSE 为 2.214 dB；闭环有效吞吐由固定速率的 3.481 提升至 4.929 bit/复符号，达到同口径 Genie 上界'
          '的 89.6%，强湍流档为固定速率的 2.47 倍、极强档达 32 倍；退避把整帧报废率由点预测的 16.1% 压降至 8.2%，'
          '而吞吐只增加 3.4%（配对符号检验 p = 0.50），说明其价值在于以极小代价换取可靠性，而非提升吞吐。'
          '吞吐的高低取决于“有多少帧落在速率上限以下”而非预测误差本身：弱档与中档分别有 100%、82% 的帧已饱和于'
          '6.667 bit/复符号的上限，强档仅 25%，故瓶颈出现在强档。端到端 LDPC 对拍进一步表明，代理判据在弱/中档'
          '与实测一致（偏差 ≤4.5 个百分点），在强/极强档偏乐观 20/35 个百分点。此外，对比实验证实该退避增益依赖'
          '帧周期不超过信道相干时间的慢衰落前提，在固定风速下退化为 1.1%–1.2%，提示工程部署中退避系数宜按湍流'
          '档位配置。')

ABS_EN = ('Abstract: Atmospheric turbulence induces deep, frame-level signal-to-noise ratio (SNR) fades in '
          'free-space optical (FSO) links. Because both the shaping entropy and the constellation order of '
          'probabilistic constellation shaping (PCS) must be fixed before transmission using only past channel '
          'states, over-optimistic point predictions readily overestimate the achievable rate and cause '
          'whole-frame decoding failures. We therefore propose a frame-level "predict–back-off–select" '
          'continuous rate-adaptation scheme. A bit-metric Monte Carlo achievable-entropy table for '
          'Maxwell–Boltzmann shaped M-QAM replaces the empirical Shannon approximation, the net rate is defined '
          'as R = H − (1 − r_FEC)log2M, and the resulting criterion is calibrated against measured DVB-S2 LDPC '
          'thresholds to within 0.75 dB. The multi-seed prediction dispersion of a lightweight 657-parameter '
          'gated recurrent unit (GRU) is then folded into the back-off threshold for risk-aware rate selection. '
          'Over a four-regime modified von Kármán channel with realization-wise splitting and cluster-bootstrap '
          'significance testing, the GRU attains a one-step RMSE of 2.214 dB. Closed-loop goodput rises from '
          '3.481 to 4.929 bit/symbol, i.e. 89.6% of the same-criterion Genie bound, 2.47 times the fixed rate in '
          'strong turbulence and 32 times in very strong turbulence. Back-off reduces whole-frame waste from '
          '16.1% to 8.2% while changing goodput by only 3.4% (paired sign test, p = 0.50), so its value lies in '
          'reliability rather than throughput. Regime goodput is governed by the fraction of frames below the '
          'rate ceiling rather than by prediction error: 100% and 82% of frames are already saturated at '
          '6.667 bit/symbol in the weak and moderate regimes but only 25% in the strong regime, so the bottleneck '
          'is the strong regime. An end-to-end LDPC comparison shows the surrogate criterion agrees with real '
          'decoding in the weak/moderate regimes (within 4.5 percentage points) but is optimistic by 20/35 '
          'percentage points at strong/very strong turbulence. Finally, the back-off gain requires slow fading '
          'with the frame period not exceeding the coherence time and degrades to 1.1%–1.2% at fixed wind speed, '
          'which calls for regime-specific configuration.')

CONCL = ('针对大气湍流引起的帧级深衰落与决策滞后问题，本文构建了基于轻量级 GRU 与不确定度退避的 FSO-PCS 连续速率'
         '自适应闭环，并以实测锚定的 BMC-MC 可达熵表统一了评价口径。仿真结果表明：657 参数 GRU 的一步预测 RMSE 为 '
         '2.214 dB；闭环有效吞吐由固定速率的 3.481 提升至 4.929 bit/复符号（达同口径 Genie 上界的 89.6%，强湍流档 '
         '2.47 倍、极强档 32 倍），整帧报废率由点预测的 16.1% 压降至 8.2%。三项归因结论如下。其一，“预测准确”并不'
         '等价于“决策安全”：30 dB 标称下各档位的点预测均不低于固定速率，但报废率仍高达 16.1%，退避以 +3.4%'
         '（不显著）的吞吐变化将其压至 8.2%，即以安全性而非吞吐换取可靠性。其二，分档吞吐的高低由“有多少帧落在'
         '速率上限以下”决定，而非由预测误差本身决定：弱档与中档分别有 100%、82% 的帧已饱和于 6.667 bit/复符号的'
         '上限，强档仅 25%，因此瓶颈出现在强档（相对上界效率 79.4%）而不是预测误差最大的中档。其三，连续选熵的价值'
         '主要体现在低 SNR 端的服务范围：离散化步长本身只损失 0–2.9%，但把最低熵由 2 抬到 6 bit 会损失 15.5%，'
         '并把熵地板由 −2.15 dB 推到 16.3 dB。此外，退避的额外增益依赖慢衰落前提，在固定风速下退化为 1.1%–1.2%，'
         '工程部署中退避系数宜按湍流档位配置。')

# 摘要与结论
for p in d.paragraphs:
    t = p.text.strip()
    if t.startswith('摘　要：'):
        set_text(p, ABS_CN)
    elif t.startswith('Abstract:'):
        set_text(p, ABS_EN)
    elif t.startswith('针对大气湍流引起的帧级深衰落与决策滞后问题'):
        set_text(p, CONCL)
    elif '旧的“点预测不如固定速率”现象不再出现' in t:
        set_text(p, t.replace(
            '该档也因此成为后文闭环中预测最不可靠的位置。不过在 30 dB 标称下整体工作点被抬高，'
            '其点预测吞吐（5.673）仍高于固定速率（5.481），旧的“点预测不如固定速率”现象不再出现。',
            '该档也因此成为后文闭环中预测误差最大的位置——但预测误差并不等于决策损失，'
            '其原因见第 IV-B 节：该档 82% 的帧已顶到速率上限，决策对这些帧不再起作用。'))
    elif '这与 15 dB 标称下香农近似造成 10.7%–11.6% 损失形成鲜明对比' in t:
        set_text(p, t.split('两项结果表明')[0] +
                 '两项结果表明，结论对“用哪张表”并不敏感：判据与效率因子的选择只带来几个百分点的整体平移，'
                 '不改变任何排序——工作点远离熵地板时，代理表的误差只影响边界附近的少数帧。')

d.save(PATH)
print('saved')
