# -*- coding: utf-8 -*-
"""删除图2、图10，改写对应文字，其余图重编号。"""
import re
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\2区基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A4版_二区修订.docx"
d = docx.Document(P)


def set_text(p, t):
    rpr = None
    for r in p.runs:
        if r._element.find(qn('w:rPr')) is not None:
            rpr = r._element.find(qn('w:rPr'))
            break
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


log = []

# ---------- ① 改写引用图2的正文（§II-B）----------
for p in d.paragraphs:
    if p.text.strip().startswith('图 2 以测试集中的两帧为例'):
        set_text(p, '同一帧在不同成形熵下具有相同的星座阶数，差别只在概率分布与等效净速率；'
                    '由于所选速率须在发送前确定，能否交付取决于速率余量的符号而非预测精度，'
                    '这正是本文强调“预测准确并不等于决策安全”的原因。')
        log.append('改写图2正文')
        break

# ---------- ② 改写引用图10的正文（§IV-C 固定风速）----------
for p in d.paragraphs:
    t = p.text.strip()
    if t.startswith('上述结果均在慢衰落前提下取得') or ('固定风速' in t and '图 10' in t):
        set_text(p, '上述结果均在慢衰落前提下取得。为界定适用范围，将四档等效风速统一固定为 v = 0.5 m/s，'
                    '其余参数不变，分别以 60 Hz 与 240 Hz 帧率重建数据集并重跑闭环；此时强与极强档的 '
                    'Tframe/τc 分别升至 2.1 与 8.3，已不满足帧级预测的前提。慢衰落设定通过下调等效风速把帧域'
                    '一阶自相关维持在 0.48–0.98、相干时间保持在 1.7–4.1 帧，使历史窗内始终含可用信息；'
                    '固定风速下相干时间由约 10 帧压缩至不足 1 帧，一帧之内信道已多次变化，故预测误差随湍流等级'
                    '持续恶化、不再出现极强档的回落，退避带来的增益亦随之收窄。')
        log.append('改写图10正文')
        break

# ---------- ③ 删除图2、图10 的图片与题注 ----------
def del_fig(num):
    ps = d.paragraphs
    cap = None
    for i, p in enumerate(ps):
        if p.text.strip().startswith('图 %d　' % num):
            cap = i
            break
    if cap is None:
        return False
    cap_el = ps[cap]._p
    img_el = None
    if cap - 1 >= 0 and ps[cap - 1]._p.findall('.//' + qn('w:drawing')):
        img_el = ps[cap - 1]._p
    if img_el is not None:
        img_el.getparent().remove(img_el)
    cap_el.getparent().remove(cap_el)
    return True


for n in (2, 10):
    if del_fig(n):
        log.append('删除图%d' % n)

d.save(P)

# ---------- ④ 重编号 ----------
d = docx.Document(P)
MAP = {3: 2, 4: 3, 5: 4, 6: 5, 7: 6, 8: 7, 9: 8, 11: 9, 12: 10, 13: 11}


def rep(m):
    n = int(m.group(1))
    return '图 %d' % MAP.get(n, n)


cnt = 0
for p in d.paragraphs:
    t = p.text
    if not t.strip():
        continue
    t2 = re.sub(r'图\s*(\d+)(?!\d)', rep, t)
    if t2 != t:
        set_text(p, t2)
        cnt += 1
d.save(P)
log.append('重编号%d段' % cnt)

print('✓', log)
d2 = docx.Document(P)
print('图数', len(d2.inline_shapes))
for p in d2.paragraphs:
    m = re.match(r'^图\s*(\d+)　(.{0,50})', p.text.strip())
    if m:
        print('  图%-2s %s' % (m.group(1), m.group(2)))
