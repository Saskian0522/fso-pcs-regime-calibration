# -*- coding: utf-8 -*-
"""第16轮（终）：七项统一。"""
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

REP = [
    # ① 16.1 → 15.8
    ('按帧数加权为 16.1%（由未取整数据计算，表 7 中的 15.8% 系取整后数值）',
     '按帧数加权为 15.8%（由四档原始失败帧数计算）'),
    # ② §IV-C 表4 旧数字
    ('三种判据下退避策略的有效吞吐分别为 2.82、3.05 与 3.05 bit/复符号，相对固定速率的增益为 +46.8%、+48.6% 与 +48.3%',
     '三种判据下退避策略的有效吞吐分别为 2.74、2.83 与 2.83 bit/复符号，相对固定速率的增益为 +42.4%、+38.0% 与 +37.8%'),
    # ③ BMD → 截断比特级互信息
    ('二是把判据由互信息换成比特度量互信息（BMD）',
     '二是把判据由互信息换成截断比特级互信息对照判据（R_used）'),
    ('MI 与 BMD 两行几乎重合', 'MI 与 R_used 两行几乎重合'),
    ('说明 BMD 在本文工作点上仅在少数点低于 MI', '说明 R_used 在本文工作点上仅在少数点低于 MI'),
    # ⑥ 固定速率小数统一
    ('固定速率吞吐为 2.053', '固定速率吞吐为 2.052'),
    ('依次为 2.053、2.813', '依次为 2.052、2.634'),
    ('2.053', '2.052'),
    # ⑦ 上界表述
    ('代理口径结果应作上界理解', '代理口径结果用于表征理想化可达性下的策略潜在性能，不直接等同于真实有限长度译码吞吐'),
]
cnt = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in REP:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); cnt += 1
log.append(f'批量替换[{cnt}段]')

# ④ 代理模式与 PAS 约束定义统一
for p in d.paragraphs:
    if '代理评价模式用于分析预测与退避机制的潜在性能' in p.text:
        st(p, p.text.replace(
            '代理评价模式用于分析预测与退避机制的潜在性能，不对全部动作施加 PAS 可实现约束；完整 PAS 验证模式则进一步施加熵与 FEC 码率约束，并通过实际编码与译码结果评价系统性能。',
            '代理评价模式下，PCS 候选配置已按 H ≤ r_FEC·log₂M 完成 PAS 可实现性筛选，但帧交付仍由互信息代理判据确定，未执行完整的分布匹配、比特组装与 LDPC 译码；'
            '完整 PAS 验证模式则在相同的可实现性约束下进一步执行实际比特组装、编码、调制与译码。'))
        log.append('代理模式定义'); break

# ⑤ 540 / 447 分母定义
for p in d.paragraphs:
    if '在上述 447 帧上得到增益点估计' in p.text or '447 个两臂均可评估的帧' in p.text:
        t = p.text
        ADD = ('需要明确两个统计集合的定义：540 帧为全部预先抽取的测试帧，其中未发送或译码失败的帧均按零吞吐计入；'
               '447 帧为两种策略在同一帧上均具有可评估配置的共同子集，成功率的配对差异检验与吞吐的配对聚类重采样均在该子集上进行。')
        if '需要明确两个统计集合的定义' not in t:
            st(p, t + ADD); log.append('540/447定义'); break

# ⑧ +22.9% 定位为探索性（摘要）
for p in d.paragraphs:
    if p.text.strip().startswith('摘　要'):
        t = p.text
        t2 = t.replace('进一步通过完整 PAS-DVB-S2 LDPC 链路验证，在译码成功率未观察到显著差异的条件下，',
                       '进一步通过完整 PAS-DVB-S2 LDPC 链路验证，在主测试集上事后匹配译码成功率工作点的条件下，')
        t2 = t2.replace('在主测试集上未观察到译码成功率显著差异的条件下，',
                        '在主测试集上事后匹配译码成功率工作点的条件下，')
        if t2 != t:
            st(p, t2); log.append('摘要定位'); break

d.save(P)
print('✓', log)
