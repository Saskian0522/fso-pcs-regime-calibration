# -*- coding: utf-8 -*-
"""结果部分结构调整：合并 IV-A/IV-B、重排小节、补图 9 的文字说明、同步交叉引用。"""
import copy
import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

PATH = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\修改R公式_已对齐V4_20261124.docx"
d = docx.Document(PATH)


def is_img(p):
    return p._p.find('.//' + qn('a:blip')) is not None


def set_text(p, text):
    assert not is_img(p)
    runs = p.runs
    rpr = runs[0]._element.find(qn('w:rPr')) if runs else None
    for r in list(runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    if rpr is not None:
        run._element.insert(0, copy.deepcopy(rpr))


def find(pred):
    for p in d.paragraphs:
        if pred(p):
            return p
    raise KeyError('not found')


# ---------- 1. 删除 “模型选择与不敏感性” 标题，把其后两段并入 A ----------
h_b = find(lambda p: p.text.strip() == '模型选择与不敏感性')
h_b._p.getparent().remove(h_b._p)

# ---------- 2. 小节标题 ----------
set_text(find(lambda p: p.text.strip() == 'A. 预测精度'), 'A. 预测器：精度与结构')
set_text(find(lambda p: p.text.strip() == '退避系数、对照与稳健性'), '退避系数与判据有效性')
set_text(find(lambda p: p.text.strip() == 'F. 适用边界：从慢衰落到快衰落'),
         'E. 适用边界：从慢衰落到快衰落')

# ---------- 3. 交叉引用重编号（C→B, D→C, E→D, F→E） ----------
for p in d.paragraphs:
    t = p.text
    if is_img(p) or 'IV-' not in t:
        continue
    n = t.replace('IV-C', '@@C@@').replace('IV-D', 'IV-C').replace('IV-E', 'IV-D') \
         .replace('IV-F', 'IV-E').replace('@@C@@', 'IV-B')
    if n != t:
        set_text(p, n)

# ---------- 4. 图 9 的文字说明 ----------
img9 = find(lambda p: is_img(p) and 'image30' in str(
    d.part.rels[p._p.find('.//' + qn('a:blip')).get(qn('r:embed'))].target_ref))
anchor = find(lambda p: p.text.strip().startswith('图 9　端到端'))
newp = copy.deepcopy(anchor._p)
for r in newp.findall(qn('w:r')):
    newp.remove(r)
img9._p.addprevious(newp)
set_text(Paragraph(newp, img9._parent),
         '图 9 给出代理判据与真实 LDPC 译码的逐档对拍（仅统计有可用码率的帧，892/1080）。子图 (a) 比较两套判据下的'
         '帧成功率：弱档二者完全一致（100%），中档代理 89.9% 对译码 85.4%，强档 85.9% 对 66.2%，极强档 95.1% 对 '
         '59.9%——代理判据在弱档几乎无偏，而在深衰落档明显乐观，且乐观程度随湍流增强而放大。子图 (b) 把成功率换算成'
         '吞吐：中 / 强 / 极强档分别为 5.737→5.446、4.585→3.563、4.272→2.820，相对偏差 −5.1%/−22.3%/−34.0%。'
         '这说明第 III-A 节的门限锚定（0.75 dB）刻画的是“门限附近”的偏差，而帧级累积效应会在深衰落区被放大，'
         '故本文报告的 89.6% 效率应理解为代理口径下的上界估计，真实译码的下界见第 V 节。')

try:
    d.save(PATH)
    OUT = PATH
except PermissionError:
    OUT = PATH.replace('.docx', '_r2.docx')
    d.save(OUT)
    print('[提示] 原文件被占用，已写出', OUT)
PATH = OUT

# ---------- 校验 ----------
d2 = docx.Document(OUT)
res = []
for p in d2.paragraphs:
    if p.style.name.startswith('Heading'):
        res.append(f'{p.style.name[-1]} {p.text.strip()}')
print('\n'.join(res))
import re
refs = sorted(set(re.findall(r'第 IV-[A-F] 节', '\n'.join(x.text for x in d2.paragraphs))))
print('交叉引用：', refs)
