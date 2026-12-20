# -*- coding: utf-8 -*-
"""修复 RR_used 字符错误；把正文中的等式/不等式改为独立行。"""
import re
import copy
import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.enum.text import WD_ALIGN_PARAGRAPH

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

# ---------- ① 修复 RR_ 字符错误 ----------
for p in d.paragraphs:
    t = p.text
    if 'RR_' in t:
        st(p, t.replace('RR_used', 'R_used').replace('RR_b', 'R_b'))
        log.append('修复RR_字符')

# ---------- ② 把段落内的等式抽出为独立行 ----------
def split_formula(prefix, formula, replacement_text, formula_text):
    """把含 formula 的段落改写为 replacement_text，并在其后插入 formula_text 独立段"""
    for p in d.paragraphs:
        if prefix in p.text and formula in p.text:
            t = p.text.replace(formula, replacement_text)
            st(p, t)
            newp = copy.deepcopy(p._p)
            for r in newp.findall(qn('w:r')):
                newp.remove(r)
            p._p.addnext(newp)
            par = Paragraph(newp, p._parent)
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            st(par, formula_text)
            return True
    return False


# 熵包络公式
if split_formula('Rach(γ) = max{H − (1 − rFEC)·log₂M} 由 BMC-MC 表在 (M, H) 上取包络得到',
                 'Rach(γ) = max{H − (1 − rFEC)·log₂M}',
                 '即在各配置上对净速率取上包络，',
                 'Rach(γ) = max{ H − (1 − rFEC)·log₂M }'):
    log.append('抽出熵包络式')

# PAS 约束与净速率上限
for p in d.paragraphs:
    if '动作须满足 H ≤ rFEC・log₂M，对应的净速率上限为 Rmax = (2rFEC − 1) log₂M。' in p.text:
        t = p.text.replace('动作须满足 H ≤ rFEC・log₂M，对应的净速率上限为 Rmax = (2rFEC − 1) log₂M。',
                           '动作须同时满足熵上限与净速率上限，二者分别为')
        st(p, t)
        newp = copy.deepcopy(p._p)
        for r in newp.findall(qn('w:r')):
            newp.remove(r)
        p._p.addnext(newp)
        par = Paragraph(newp, p._parent)
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        st(par, 'H ≤ rFEC·log₂M,    Rmax = (2rFEC − 1)·log₂M')
        log.append('抽出PAS约束式')
        break

# 退避裕量定义
for p in d.paragraphs:
    if '即 m = m_q(ℓ)，ℓ 为该帧所属湍流档' in p.text:
        t = p.text.replace('即 m = m_q(ℓ)，ℓ 为该帧所属湍流档', '即取该档残差的 (1 − α) 经验分位数作为裕量，其中 ℓ 为该帧所属湍流档')
        st(p, t)
        newp = copy.deepcopy(p._p)
        for r in newp.findall(qn('w:r')):
            newp.remove(r)
        p._p.addnext(newp)
        par = Paragraph(newp, p._parent)
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        st(par, 'm = m_q(ℓ),    γth(t) = μ(t) − m_q(ℓ)')
        log.append('抽出退避裕量式')
        break

# 比特互信息定义
for p in d.paragraphs:
    if '即各比特位置互信息之和 Rb = Σi I(Bi;Y)' in p.text:
        t = p.text.replace('即各比特位置互信息之和 Rb = Σi I(Bi;Y)',
                           '即各比特位置互信息之和')
        st(p, t)
        newp = copy.deepcopy(p._p)
        for r in newp.findall(qn('w:r')):
            newp.remove(r)
        p._p.addnext(newp)
        par = Paragraph(newp, p._parent)
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        st(par, 'Rb = Σi I(Bi; Y)')
        log.append('抽出比特互信息式')
        break

d.save(P)
print('✓', log)
t = '\n'.join(p.text for p in docx.Document(P).paragraphs)
print('RR_ 残留:', t.count('RR_'))
print('图数', len(docx.Document(P).inline_shapes), '段数', len(docx.Document(P).paragraphs))
