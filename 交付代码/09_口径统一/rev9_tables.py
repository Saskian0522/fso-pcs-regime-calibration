# -*- coding: utf-8 -*-
"""第9轮：表3符号、表7命名、表4标签、图5排版、图6百分比、PAS范围合并、第二章软化表述。"""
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


def cell_set(c, t):
    for r in list(c.paragraphs[0].runs):
        r._element.getparent().remove(r._element)
    c.paragraphs[0].add_run(t)


log = []

# ① 表3：分档共形退避（α = 0.9）→ 分档残差校准退避（q = 0.90）
for tb in d.tables:
    for row in tb.rows:
        c = row.cells[0]
        if '分档共形退避' in c.text:
            cell_set(c, '分档残差校准退避（q = 0.90）'); log.append('表3策略名'); break

# ② 表7：共形裕量 → 分档校准裕量
for tb in d.tables:
    h = [c.text.strip() for c in tb.rows[0].cells]
    if h and h[0] == '档位':
        for j, v in enumerate(h):
            if '共形裕量' in v:
                cell_set(tb.rows[0].cells[j], '分档校准裕量/dB'); log.append('表7表头'); break
        break

# ③ 表4：BMD/GMI → BMD
for tb in d.tables:
    if tb.rows[0].cells[0].text.strip() == '判据':
        for row in tb.rows:
            if 'BMD/GMI' in row.cells[0].text:
                cell_set(row.cells[0], 'BMD'); log.append('表4 BMD标签'); break
        break

# ④ 图5 前排版异常
for p in d.paragraphs:
    t = p.text
    if '240 Hz' in t and '− −' in t:
        st(p, re.sub(r'−\s*−\s*1\.0%', '−1.0%', t)); log.append('图5排版'); break

# ⑤ 图6 百分比统一（正文与图注都用 16.1% 并注明取整）
for p in d.paragraphs:
    t = p.text
    if '四档报废率分别为 1.5%、7.8%、17.4% 与 37.8%' in t:
        t2 = t.replace('按帧数加权即表 7 的 16.0%（表 7 与正文的 16.0%/16.1% 差异由四档百分比取整造成，总量按未取整数据计算）',
                       '按帧数加权为 16.1%（由未取整数据计算，表 7 中的 16.0% 系取整后数值）')
        t2 = t2.replace('四档报废率分别为 1.5%、7.8%、17.4% 与 37.8%，加权即 16.1%',
                        '四档报废率分别为 1.5%、7.8%、17.4% 与 37.8%，加权为 16.1%（由未取整数据计算）')
        if t2 != t:
            st(p, t2); log.append('图6百分比'); break

# ⑥ PAS 验证范围：合并重复、分开表述 4-QAM 与 16-QAM
for p in d.paragraphs:
    if '需说明验证覆盖范围：64-QAM（H = 3.5、4.0）与 256-QAM' in p.text:
        k = p.text.find('需说明验证覆盖范围')
        head = p.text[:k]
        NEW = ('需说明验证覆盖范围：64-QAM（H = 3.5、4.0）与 256-QAM（H = 5.0、6.0、6.5）已完成成形 PAS 译码验证；'
               '4-QAM 在均匀分布下不存在成形自由度，16-QAM 则因当前比特组装结构要求 log₂M ≥ 6 而不适用，二者均未纳入验证。'
               '因此本文的完整译码验证覆盖的是当前 PAS 组装结构实际支持的全部成形工作点，而非所有星座配置。')
        st(p, head + NEW); log.append('PAS范围合并'); break

# ⑦ 第二章：Tframe/τc 条件软化
A7 = '帧级预测成立的条件是信道在一个帧周期内近似不变，即 Tframe/τc < 1；'
B7 = ('当帧周期小于或接近信道相干时间时，相邻帧之间通常仍保留一定的时间相关性，有利于利用历史帧信息预测下一帧状态；'
      '本文采用 Tframe/τc 作为表征预测时间尺度匹配程度的指标，并通过第 IV-C 节的固定风速实验分析该比值增大时'
      '预测与退避性能的变化，而非将其视为帧级预测成立的严格条件；')
for p in d.paragraphs:
    if A7 in p.text:
        st(p, p.text.replace(A7, B7)); log.append('τc条件软化'); break

# ⑧ 第二章：严格等价 → 相近统计特性
A8 = '等任意同比值组合在信道统计意义上严格等价；'
B8 = ('等具有相同 v·Tframe/r₀ 的参数组合，在本文采用的 Taylor 冻结流模型及相同空间相位屏统计条件下具有相近的'
      '归一化时间统计特性；')
for p in d.paragraphs:
    if A8 in p.text:
        st(p, p.text.replace(A8, B8)); log.append('严格等价软化'); break

# ⑨ Rytov 方差说明
A9 = '仿真设 r₀ = 20/5/2/1 mm 四档。'
B9 = ('仿真设 r₀ = 20/5/2/1 mm 四档。需要说明，表 1 中强湍流档的 Rytov 方差可达 20、90 与 286，已明显处于强起伏范围；'
      '该数值仅作为由等效 Cn² 换算得到的强度表征指标，本文并不以弱起伏 Rytov 近似直接计算接收功率或闪烁统计。')
for p in d.paragraphs:
    if A9 in p.text:
        st(p, p.text.replace(A9, B9)); log.append('Rytov说明'); break

d.save(P)
print('✓', log)
