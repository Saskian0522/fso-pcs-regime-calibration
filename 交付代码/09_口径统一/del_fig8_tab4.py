# -*- coding: utf-8 -*-
"""删除图8与表4，全文编号顺移，改写受影响正文。"""
import re
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


def is_pic(p):
    return bool(p._p.findall('.//' + qn('w:drawing')))

# ---------- 1) 删除图 8（图注 + 其上一段图片） ----------
cap8 = None
for p in d.paragraphs:
    if p.text.strip().startswith('图 8　离散化的二维代价'):
        cap8 = p; break
if cap8 is not None:
    prev = cap8._p.getprevious()
    cap8._p.getparent().remove(cap8._p)
    if prev is not None and is_pic(type('X', (), {'_p': prev})()):
        prev.getparent().remove(prev)
        print('✓ 删除图 8（图注 + 图片）')
    else:
        print('⚠ 图 8 图注已删，但前一段不是图片，请手工核对')

# ---------- 2) 删除表 4（表注 + 表格） ----------
capT4 = None
for p in d.paragraphs:
    if p.text.strip().startswith('表 4　判据代理有效性'):
        capT4 = p; break
if capT4 is not None:
    prev = capT4._p.getprevious()
    # 表格元素可能紧邻若干空段，向前找最近的 w:tbl
    node = prev
    removed = False
    for _ in range(4):
        if node is None:
            break
        if node.tag == qn('w:tbl'):
            node.getparent().remove(node); removed = True; break
        node = node.getprevious()
    capT4._p.getparent().remove(capT4._p)
    print('✓ 删除表 4' if removed else '⚠ 表 4 图注已删，表格未定位')

# ---------- 3) 改写受影响正文 ----------
REWRITE = [
    # 原文引用图 8 的离散化段
    ('图 8 显示，1 bit 步长使总体吞吐降至 2.963（−2.8%），2 bit 步长降至 2.709（−11.2%）',
     '把可选熵限制为 1 bit 与 2 bit 格点后，有效吞吐分别降至 2.963（−2.8%）与 2.709（−11.2%）'),
    # 原文以“表 4 汇总”开头的段
    ('表 4 汇总上述对拍的逐档数值。为检验结论对建模选择的依赖',
     '为检验结论对建模选择的依赖'),
]
for old, new in REWRITE:
    for p in d.paragraphs:
        if old in p.text:
            st(p, p.text.replace(old, new)); print('✓ 改写:', old[:18]); break

# ---------- 4) 编号顺移 ----------
def bump(t, kind, lo, hi):
    for n in range(lo, hi + 1):
        t = re.sub(kind + r'\s*%d' % n, '%s %d' % (kind, n - 1), t)
    return t

cnt = 0
for p in d.paragraphs:
    t = p.text
    t2 = bump(bump(t, '图', 9, 13), '表', 5, 6)
    if t2 != t:
        st(p, t2); cnt += 1
print('✓ 顺移段落', cnt)

# ---------- 5) 重写口径声明 ----------
for p in d.paragraphs:
    if p.text.strip().startswith('本节结果涉及四套口径'):
        st(p, '本节结果涉及四套口径，其绝对值不可直接比较，跨口径只讨论方向与排序。第 IV-A 至 IV-C 的'
              '图 5 至图 7、图 9 至图 11 与表 3、表 4 均为代理判据口径，即以 MI ≥ R 查表判定交付，'
              '共 1080 帧、退避系数 k = 1.5；图 8 为均匀 QAM 近似的译码口径，统计 890 个具备可用码率的帧，'
              '用于检验代理是否偏乐观；图 12 为自建码下 PAS 的相对验证；表 5 为完整 DVB-S2 PAS 的译码口径，'
              '抽取 540 帧，为对齐两臂可靠性分别取 k = 2.5 与 1.0。')
        print('✓ 口径声明已重写'); break

d.save(P)
d2 = docx.Document(P)
print('\n最终: 图%d 表%d 段%d' % (len(d2.inline_shapes), len(d2.tables), len(d2.paragraphs)))
for i, p in enumerate(d2.paragraphs):
    m = re.match(r'^(图|表)\s*(\d+)', p.text.strip())
    if m and len(p.text.strip()) < 220:
        print(' ', i, m.group(1) + m.group(2), p.text.strip()[:44])
