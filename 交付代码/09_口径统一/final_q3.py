# -*- coding: utf-8 -*-
"""3 区定稿：写入四处限定说明（裕量物理含义、局限第三条、表4注、摘要限定）。"""
import copy
import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


def find(sub):
    for p in d.paragraphs:
        if sub in p.text:
            return p
    return None


def insert_after(anchor, text):
    newp = copy.deepcopy(anchor._p)
    for r in newp.findall(qn('w:r')):
        newp.remove(r)
    anchor._p.addnext(newp)
    para = Paragraph(newp, anchor._parent)
    st(para, text)
    return para


# ① §IV-D：裕量的物理含义（接在 k 选取段之后）
a = find('退避系数 k 由物理下界与验证集上界共同确定')
if a:
    insert_after(a,
        '需要说明退避裕量 m₀ + kσ 的物理含义：它应同时覆盖两类缺口——其一是编码缺口，即 MI 判据相对实测门限的'
        '乐观量（第 III-A 节锚定为 0.26–0.67 dB）；其二是实现缺口，即码率量化与成形近似带来的附加损失。'
        '本文取 k = 1.5 时裕量为 0.91 dB，基本只覆盖前者。端到端对拍给出的规律是：裕量不足时，'
        '“贴着可达曲线上沿取值”的连续速率策略受害最重，而离散格点因速率粗化而天然保有较大裕量；'
        '在同一对拍框架下把裕量提高到 1.1–1.2 dB，连续速率策略的译码口径吞吐可获两成以上的改善。'
        '因此工程部署中宜按 1.1–1.2 dB 配置裕量（对应 k ≈ 2.0–2.5）；本文以 k = 1.5 报告主结果，'
        '是因为该值在代理口径下最优，且与第 III-A 节的锚定口径一致。')
    print('① 已插入裕量段')

# ② §V：局限第三条（插在“最后，等效基带模型”之前）
b = find('最后，等效基带模型尚未显式纳入')
if b:
    # 拆成两段：新建一段放在它前面
    txt = ('其三，代理判据未计入码率量化与成形近似两项实现缺口。端到端对拍显示，这两项缺口对“贴边界取值”的'
           '连续速率策略惩罚最重，而对速率粗化的离散 MCS 影响较小；因此连续速率相对离散 MCS 的优势，'
           '只在退避裕量足以覆盖上述缺口时才能兑现。本文所报的 Genie 上界 R_ach(t) 同样未计入该缺口，'
           '应理解为“可达到性上界”而非可达上界。')
    newp = copy.deepcopy(b._p)
    for r in newp.findall(qn('w:r')):
        newp.remove(r)
    b._p.addprevious(newp)
    st(Paragraph(newp, b._parent), txt)
    print('② 已插入局限第三条')

# ③ 表 4 图注补一句
for p in d.paragraphs:
    if p.text.strip().startswith('表 4'):
        if '不用于跨策略排序' not in p.text:
            st(p, p.text + '。注：对拍以均匀 M-QAM 近似成形星座，对成形策略存在系统性惩罚，'
                           '故本表用于检验判据是否偏乐观，不用于跨策略排序')
        print('③ 表 4 图注已补')
        break

# ④ 摘要限定
p1 = d.paragraphs[1]
if '可达到性上界' not in p1.text:
    st(p1, p1.text.replace('达同口径 Genie 上界的 83.7%',
                           '达同口径 Genie 上界的 83.7%（该上界未计入编码与实现缺口，属可达到性上界）'))
    print('④ 摘要已加限定')

d.save(P)
print('saved; 段落数', len(d.paragraphs))
