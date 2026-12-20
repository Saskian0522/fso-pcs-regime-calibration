# -*- coding: utf-8 -*-
"""按期刊规范修订：摘要去公式、缩写首现补全称、标点修正。"""
import copy
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
d = docx.Document(P)


def set_text(p, t):
    runs = p.runs
    rpr = runs[0]._element.find(qn('w:rPr')) if runs else None
    for r in list(runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


SUBS = [
    # ---- 摘要：去掉公式与等号 ----
    ("以净速率 R = H − (1 − r_FEC)log₂M 统一评价口径",
     "以同时计入成形熵与编码冗余的净速率统一定义评价口径"),
    ("而吞吐仅增 3.4%（p = 0.50）", "而吞吐仅增 3.4%（配对符号检验未达显著）"),
    # ---- 缩写首现 ----
    ("成形与编码分离的 PAS 结构[6]", "成形与编码分离的概率幅度整形（PAS）结构[6]"),
    ("功率回退或离散 MCS[5]", "功率回退或离散调制编码方案（MCS）[5]"),
    ("普遍假设发送端已知瞬时 CSI", "普遍假设发送端已知瞬时信道状态信息（CSI）"),
    ("基于离散 M-PAM 阶数切换[9]", "基于离散 M 阶脉冲幅度调制（PAM）阶数切换[9]"),
    ("互信息与比特度量互信息为", "互信息（MI）与比特度量互信息（GMI）为"),
    ("DVB-S2 (64800, 54000) LDPC（码率 5/6）", "DVB-S2 (64800, 54000) 低密度奇偶校验（LDPC）码（码率 5/6）"),
    ("以 FER = 10⁻² 为门限", "以误帧率（FER）10⁻² 为门限"),
    ("即 BMD 框架下判据偏差可压到", "即比特度量译码（BMD）框架下判据偏差可压到"),
    ("GRU 以更新门与重置门控制信息流", "门控循环单元（GRU）以更新门与重置门控制信息流"),
    ("对 1D CCDM（每轴 8 个幅度电平）", "对一维恒组成分布匹配（1D CCDM，每轴 8 个幅度电平）"),
    # ---- 标点 ----
    ("画成 (真实 SNR t, 选定净速率 R*) 平面上的一个点", "画成（真实 SNR t、选定净速率 R*）平面上的一个点"),
]

hit = {}
for old, new in SUBS:
    done = False
    for p in d.paragraphs:
        if old in p.text:
            set_text(p, p.text.replace(old, new))
            done = True
            break
    hit[old[:22]] = done

# 英文摘要同步去公式
EN_OLD_1 = "the net rate is defined as R = H - (1 - r_FEC)log2M, and the criterion is calibrated"
EN_NEW_1 = "the net rate is defined so that the coding redundancy is charged on top of the shaping entropy, and the criterion is calibrated"
EN_OLD_2 = "while changing goodput by only 3.4% (p = 0.50), so its value is"
EN_NEW_2 = "while changing goodput by only 3.4% (not significant in a paired sign test), so its value is"
for p in d.paragraphs:
    if p.text.strip().startswith('Abstract:'):
        t = p.text.replace(EN_OLD_1, EN_NEW_1).replace(EN_OLD_2, EN_NEW_2)
        set_text(p, t)
        break

# 表 1 多余分号
for row in d.tables[0].rows:
    if '闪烁指数' in row.cells[1].text:
        set_text(row.cells[1].paragraphs[0], '闪烁指数 SI')

d.save(P)
print('替换结果:')
for k, v in hit.items():
    print(('  OK ' if v else '  ✗  '), k)

# 复检摘要
d2 = docx.Document(P)
for p in d2.paragraphs:
    t = p.text.strip()
    if t.startswith('摘　要：') or t.startswith('Abstract:'):
        print('\n---', t[:60], '...')
        print('   含等号:', ('=' in t) or ('＝' in t), '| 含 log:', ('log' in t.lower()))
