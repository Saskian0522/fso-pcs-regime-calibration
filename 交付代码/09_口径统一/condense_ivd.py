# -*- coding: utf-8 -*-
"""精简 §IV-D：删六策略对拍、同裕量对照、按帧重采样对比等。"""
import re
import glob
import docx
from docx.oxml.ns import qn

P = glob.glob(r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\2区基于帧级GRU预测*.docx")[0]
d = docx.Document(P)


def set_text(p, t):
    rpr = None
    for r in p.runs:
        if r._element.find(qn('w:rPr')) is not None:
            rpr = r._element.find(qn('w:rPr'))
            break
    for e in p._p.findall('.//' + qn('w:r')):
        e.getparent().remove(e)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


def find(prefix):
    for p in d.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    return None


def drop(prefix):
    p = find(prefix)
    if p is not None:
        p._p.getparent().remove(p._p)
        return True
    return False


log = []

# ① 判据验证段
p = find('本节回答：代理判据在成形星座与真实译码下是否成立')
if p is not None:
    set_text(p, '本节检验代理判据在成形星座上是否成立，并给出真实译码下的性能对比。'
                '构造完整 PAS 链路：信息比特经 CCDM 映射为幅度标签，与符号位组装为系统位，经 LDPC 编码后映射为成形 M-QAM 符号，'
                '再经 AWGN、比特级 LLR 计算与最小和译码，最后由 CCDM 逆映射还原。为排除码结构的影响，同一星座的各支采用同一码'
                '（N = 1008），仅改变成形熵。图 9 给出误帧率随判据余量 MI − R 的变化：64-QAM 两支（H = 3.5、4.0）与 '
                '256-QAM 三支（H = 5.0、6.0、6.5）在 FER = 10⁻² 处的门限分别聚于 1.44 与 1.29 bit/符号，支间差异仅 '
                '0.02–0.03 bit，说明门限位置与成形深度无关，仅当更换码时才发生改变。该结论限于已覆盖的 64-QAM 与 '
                '256-QAM 成形配置——4-QAM 无成形自由度，16-QAM 因比特组装结构要求 log₂M ≥ 6 而不适用。')
    log.append('改判据验证段')

# ② 三步回答 → 公平对照（合并原“结果列于表4”段）
p = find('本节分三步回答')
if p is not None:
    set_text(p, '**公平对照。** 两臂采用同一批 540 帧、同一 DVB-S2 码族与同一速率上限（R ≤ 5.17 bit/复符号），'
                '各自完成完整链路并逐帧记录译码成败；连续臂经 CCDM 成形与 PAS 比特组装，离散 MCS 臂采用均匀映射，'
                '两臂采用相同形式的退避规则并分别调整裕量以实现等可靠性。结果列于表 4：两臂译码成功率为 52.0% 与 51.5%，'
                '在 447 个两臂均可评估的帧上差值为 −0.2 个百分点，配对重采样 95% 置信区间 [−3.6, +3.1] 包含零，'
                '故可视为近似等可靠性对照。')
    log.append('改公平对照段')

# ③ 删除“结果列于表 4”（已并入上段）
if drop('结果列于表 4'):
    log.append('删原表4引导段')

# ④ 删除“此外，同一批次上六种策略”
if drop('此外，同一批次上六种策略'):
    log.append('删六策略对拍段')

# ⑤ 口径段 → 主结果段
p = find('上述三个数字的差异来自统计口径')
if p is not None:
    set_text(p, '**主结果。** 在此条件下，连续 PCS 的译码吞吐为 2.220 bit/复符号，离散 MCS 为 1.807，相对增益 +22.9%；'
                '以 20 个独立测试实现为聚类单位的配对重采样在 447 帧上给出 +22.6%，95% 置信区间 [+14.9%, +27.9%]，不含零。'
                '该增益并非源于更激进的速率配置——两臂速率上限相同、成功率无显著差异——而来自成形熵对净速率的细粒度调节，'
                '即降低速率量化带来的损失。')
    log.append('改主结果段')

# ⑥ 删除“在主测试集上未观察到...”解读段（已并入主结果）
if drop('在主测试集上未观察到译码成功率显著差异的条件下'):
    log.append('删重复解读段')

# ⑦ 留出验证段压缩 + 加 Genie 说明
p = find('为检验两臂退避系数的选取是否依赖于测试集')
if p is not None:
    set_text(p, '**独立留出验证。** 为检验两臂裕量的选取是否依赖测试集，在每个湍流档内按实现编号奇偶划分为校准半集与留出半集'
                '（各 5 个实现），仅在校准半集上选取裕量组合，所得取值与主实验一致。在留出半集（223 个可评估帧）上，'
                'PCS 吞吐 2.418、成功率 57.6%，限幅 MCS 为 2.116、60.5%，增益 +14.3%，聚类 bootstrap 的 95% 置信区间 '
                '[+11.1%, +29.5%]，不含零。留出集两臂成功率相差 2.9 个百分点，可靠性未完全对齐，故该结果应理解为'
                '增益的方向与量级在未见实现上得到复现，而非精确的等可靠性增益。'
                '需说明，Genie 以零裕量选速，恰落在编码缺口之内，不能作为译码口径的上界；真正的上界应为 Rach(t − Δ)，'
                '其中 Δ 由独立校准确定，本文留作后续工作。')
    log.append('改留出验证段')

d.save(P)
print('✓', log)
