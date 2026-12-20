# -*- coding: utf-8 -*-
"""删除决策图，图6 改为散点(b)，更新正文/图注/口径声明。"""
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
FSC = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\09_口径统一\结果_20dB\figs\Fig6_LDPC_scatter.png"
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


def has_pic(el):
    return bool(el.findall('.//' + qn('w:drawing')))


# ---------- 1) 删除决策图块：正文段 + 图片段 + 图注 ----------
body = None
for p in d.paragraphs:
    if p.text.strip().startswith('图 6 将每一帧表示为'):
        body = p; break
if body is not None:
    nxt = body._p.getnext()
    cap = None
    for q in d.paragraphs:
        if q.text.strip().startswith('图 6　帧级决策图'):
            cap = q; break
    img = nxt if (nxt is not None and has_pic(nxt)) else None
    body._p.getparent().remove(body._p)
    if img is not None:
        img.getparent().remove(img)
    if cap is not None:
        cap._p.getparent().remove(cap._p)
    print('✓ 删除决策图（正文段+图片+图注）')

# ---------- 2) 图6 图片换为散点 ----------
anchor = None
for p in d.paragraphs:
    if p.text.strip().startswith('图 6 给出代理判据与真实 LDPC 译码的逐档对拍'):
        anchor = p; break
if anchor is not None:
    nxt = anchor._p.getnext()
    if nxt is not None and has_pic(nxt):
        blip = nxt.findall('.//' + qn('a:blip'))[0]
        rid = blip.get(qn('r:embed'))
        d.part.related_parts[rid]._blob = open(FSC, 'rb').read()
        print('✓ 图6 图片已换为散点')
    else:
        print('✗ 未找到图6 图片段')

# ---------- 3) 图6 正文段 ----------
NEWBODY = ('图 6 以各档的译码成功率为横轴、代理判据的成功率为纵轴给出两者对比（仅统计有可用码率的 890 帧）。'
           '四个档位全部位于 y = x 线上方，说明代理判据在四档均偏乐观：弱档由 93.0% 降至 52.6%（+40 个百分点），'
           '中档由 88.4% 降至 67.6%（+21），强档由 75.8% 降至 42.1%（+34），极强档由 43.9% 降至 17.0%（+27）；'
           '换算为吞吐后总体由 3.35 降至 2.08 bit/复符号（−38.0%），判决一致率为 71.3%。弱档的垂直距离最大，'
           '原因是该档多数帧恰好落在判据门限附近，1 dB 量级的缺口即可翻转大量帧的成败。这说明第 III-A 节的'
           '门限锚定刻画的是“门限附近”的偏差，而帧级累积效应会在 20 dB 工作点被放大，故本文报告的 3.049 与 '
           '83.7% 应理解为代理口径下的上界估计。该偏差来自两项已知缺口——判据较实测门限乐观 0.26–0.67 dB，'
           '以及以均匀 QAM 近似成形星座所损失的约 0.5 dB 成形增益。完整的 DVB-S2 PAS 链路对照见表 5。')
if anchor is not None:
    st(anchor, NEWBODY)
    print('✓ 图6 正文段已改写')

# ---------- 4) 图6 图注 ----------
CAP = ('图 6　代理判据与真实 LDPC 译码的逐档对比：横轴为译码成功率、纵轴为代理成功率，虚线为 y = x，'
       '垂直距离即乐观量（V4 + 20 dB，890/1080 帧可用，判决一致率 71.3%）')
for p in d.paragraphs:
    if p.text.strip().startswith('图 6　端到端 LDPC 对拍'):
        st(p, CAP); print('✓ 图6 图注已更新'); break

# ---------- 5) 口径声明 ----------
for p in d.paragraphs:
    if p.text.strip().startswith('本节结果涉及四套口径'):
        st(p, '本节结果涉及四套口径，其绝对值不可直接比较，跨口径只讨论方向与排序。第 IV-A 至 IV-C 的'
              '图 5、图 7 至图 9 与表 3、表 4 均为代理判据口径，即以 MI ≥ R 查表判定交付，共 1080 帧、'
              '退避系数 k = 1.5；图 6 为均匀 QAM 近似的译码口径，统计 890 个具备可用码率的帧，'
              '用于检验代理是否偏乐观；图 10 为自建码下 PAS 的相对验证；表 5 为完整 DVB-S2 PAS 的译码口径，'
              '抽取 540 帧，为对齐两臂可靠性分别取 k = 2.5 与 1.0。')
        print('✓ 口径声明已更新'); break

d.save(P)
d2 = docx.Document(P)
import re
print('\n最终: 图%d 表%d 段%d' % (len(d2.inline_shapes), len(d2.tables), len(d2.paragraphs)))
for p in d2.paragraphs:
    m = re.match(r'^图\s*(\d+)　', p.text.strip())
    if m: print('  图', m.group(1), p.text.strip()[:40])
