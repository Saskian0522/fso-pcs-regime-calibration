# -*- coding: utf-8 -*-
"""正文精简：去k、去BMD、去箭头、数字同步、语气收紧。"""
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

# ---------- ① §III-C 改为纯校准型（去掉 k） ----------
OLD1 = find = None
for p in d.paragraphs:
    if '式 (14) 中的退避裕量有两种取法' in p.text:
        OLD1 = p; break
if OLD1 is not None:
    t = OLD1.text
    k0 = t.find('退避门限、熵选择与帧交付指示定义为')
    NEW1 = ('退避门限、熵选择与帧交付指示定义为（式 (14)–(16)）。式 (14) 中的退避裕量由验证集残差在所属湍流档内的'
            '(1 − α) 经验分位数确定，即 m = m_q(ℓ)，ℓ 为该帧所属湍流档；式 (15)–(17) 给出成形熵选择、帧交付指示'
            '与闭环有效吞吐的定义：')
    st(OLD1, NEW1); log.append('III-C 去k')

# 删除“两参数分工”句与“经验形式”段
for p in list(d.paragraphs):
    t = p.text
    if '两参数分工明确' in t:
        i = t.find('两参数分工明确'); j = t.find('两种形式共用式')
        if j > i:
            st(p, t[:i] + t[j:]); log.append('删参数分工')
        break
for p in list(d.paragraphs):
    if '经验形式中的 m₀ 与 k 为经验常数' in p.text:
        k = p.text.find('经验形式中的 m₀ 与 k 为经验常数')
        j = p.text.find('为此本文以分档校准形式确定退避裕量')
        if j > k:
            st(p, p.text[:k] + p.text[j:]); log.append('删经验形式说明')
        break

# ---------- ② 去箭头 ----------
for p in d.paragraphs:
    t = p.text
    if '→' in t:
        t2 = (t.replace('湍流相位屏随时间演化 → 相位屏随风平移使接收光场起伏 → 单模光纤耦合效率随光场起伏变化 → 由接收功率与等效噪声模型换算为逐帧等效 SNR',
                        '湍流相位屏随时间演化，相位屏随风平移使接收光场起伏，单模光纤耦合效率随光场起伏变化，最终由接收功率与等效噪声模型换算为逐帧等效 SNR')
                .replace('（80.1%→89.6%）', '（由 80.1% 升至 89.6%）'))
        if t2 != t:
            st(p, t2); log.append('去箭头')

# ---------- ③ 去 BMD ----------
c = 0
for p in d.paragraphs:
    t = p.text
    t2 = (t.replace('比特度量译码可达速率（BMD rate）', '比特级互信息之和')
            .replace('部分文献亦称其为广义互信息（GMI）；', '')
            .replace('R_BMD', 'R_b')
            .replace('BMD rate', '比特级互信息之和')
            .replace('BMD', 'R_used'))
    if t2 != t:
        st(p, t2); c += 1
log.append(f'去BMD[{c}段]')

# ---------- ④ 数字同步：退避主结果 2.832→2.788 ----------
REP = [
    ('2.832', '2.788'),
    ('3.9%', '2.3%'),
    ('21.9%', '15.8%'),
    ('加权为 15.8%，与表 7 一致', '加权为 15.8%，与表 5 一致'),
]
c2 = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in REP:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); c2 += 1
log.append(f'数字同步[{c2}段]')

# ---------- ⑤ 语气收紧 ----------
CAS = [
    ('这不是单纯的经验参数组合', '该式由验证数据标定'),
    ('价值在于以极小吞吐代价换取可靠性', '结果表明其提高了传输可靠性'),
    ('其价值在于安全性而非吞吐', '其主要作用是降低整帧译码失败风险'),
    ('并不是为了' , '并非'),
]
c3 = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in CAS:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); c3 += 1
log.append(f'语气[{c3}段]')

d.save(P)
print('✓', log)
