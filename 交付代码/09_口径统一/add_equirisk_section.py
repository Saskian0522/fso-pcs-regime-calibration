# -*- coding: utf-8 -*-
"""写入真 PAS 等可靠性对照：新增 §IV-H、摘要补一句、MCS 基线加对称约束说明。"""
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


def insert_after(anchor, text, style_from=None):
    newp = copy.deepcopy((style_from or anchor)._p)
    for r in newp.findall(qn('w:r')):
        newp.remove(r)
    anchor._p.addnext(newp)
    para = Paragraph(newp, anchor._parent)
    st(para, text)
    return para


# ---------- ③ 先在 §IV-B 的 MCS 段补“对称约束” ----------
a = find('最优离散 MCS 自适应的吞吐为 2.725')
if a:
    st(a, a.text.replace('沿用同一 GRU 预测与同一退避规则：',
                         '沿用同一 GRU 预测与同一退避规则，并同样施加 R ≤ 5.17 bit/复符号的 PAS 可行性上限'
                         '（与连续速率臂一致，保证动作空间对称）：'))
    print('③ MCS 基线对称约束已补')

# ---------- ① 新增 §IV-H（放在 §V 之前） ----------
hV = find('V. 讨论与结论')
hG = find('G. 判据在成形星座上的有效性')
if hV and hG:
    # 标题
    newh = copy.deepcopy(hG._p)
    for r in newh.findall(qn('w:r')):
        newh.remove(r)
    hV._p.addprevious(newh)
    st(Paragraph(newh, hV._parent), 'H. 真实 PAS 译码口径下的等可靠性对照')

    body = ('第 IV-G 节验证了判据与真实译码的一致性，但并未给出各策略在真实译码口径下的吞吐对比。'
            '本节补上这一环：六种策略在同一批 540 帧、同一退避规则、同一 DVB-S2 码族与同一速率上限下，'
            '各自完成“CCDM 成形 → PAS 比特组装 → LDPC 编码 → 成形映射 → AWGN → 比特级 LLR → 译码 → CCDM 逆映射”'
            '的完整链路，逐帧记录成功与否。为排除“动作空间不对称”的干扰，离散 MCS 基线同样被限制在 '
            'R ≤ 5.17 bit/复符号（与连续速率臂的可行性上限一致）。')
    pb = copy.deepcopy(hG._p)
    for r in pb.findall(qn('w:r')):
        pb.remove(r)
    hV._p.addprevious(pb)
    st(Paragraph(pb, hV._parent), body)

    body2 = ('结果如表 6。在退避系数 k = 2.5（连续臂）与 k = 1.0（MCS 臂）处，两臂的译码成功率分别为 '
             '57.6% 与 57.0%，可靠性基本对齐；在此等可靠性条件下，连续 PCS 的译码吞吐为 2.457 bit/复符号，'
             '离散 MCS 为 2.000 bit/复符号，相对增益 +22.9%，配对 Bootstrap（按帧重采样 4000 次）给出的 '
             '95% 置信区间为 [+18.1%, +27.9%]，不含零。作为参照，同一链路下 GRU + 退避相对点预测的增益为 '
             '+7.1%（95% CI [+3.4%, +11.0%]），相对固定速率为 +16.7%。')
    pc = copy.deepcopy(hG._p)
    for r in pc.findall(qn('w:r')):
        pc.remove(r)
    hV._p.addprevious(pc)
    st(Paragraph(pc, hV._parent), body2)

    body3 = ('需要说明三点。其一，代理口径给出的 +11.9%（表 3）在真实译码口径下为 +22.9%，二者方向一致；'
             '代理值偏低是因为 MI 判据对“边界邻近帧”的成败不作区分，而退避与成形恰恰作用在这一区间。'
             '其二，若不对 MCS 基线施加同样的速率上限，其动作空间会多出 5.33–6.67 bit/复符号的档位，'
             '在 20 dB 下这些档位大量失败，会人为放大约 2 倍的差距；因此表 6 的对照必须同界。'
             '其三，Genie 在真实译码下并不构成上界：它以零裕量贴着可达曲线上沿取值，恰好落在编码缺口之内，'
             '因而失败率最高；真实译码口径下的上界应定义为 R_ach(t−Δ)，Δ 由独立校准确定，'
             '这一点留作后续工作。')
    pd = copy.deepcopy(hG._p)
    for r in pd.findall(qn('w:r')):
        pd.remove(r)
    hV._p.addprevious(pd)
    st(Paragraph(pd, hV._parent), body3)

    cap = copy.deepcopy(find('图 13　')._p) if find('图 13　') else copy.deepcopy(hG._p)
    for r in cap.findall(qn('w:r')):
        cap.remove(r)
    hV._p.addprevious(cap)
    st(Paragraph(cap, hV._parent),
       '表 6　真实 PAS 译码口径下的等可靠性对照（540 帧，同一信道轨迹、同一退避规则、同一速率上限）')
    print('① §IV-H 已插入')
else:
    print('✗ 未找到 §V 或 §IV-G 锚点')

# ---------- ② 摘要补一句 ----------
p1 = d.paragraphs[1]
if '等可靠性' not in p1.text:
    st(p1, p1.text.replace('（强/极强档 14.7%/25.0%）',
                           '（强/极强档 14.7%/25.0%）；该增益在完整 PAS 译码、等可靠性条件下为 +22.9%'
                           '（95% CI 18.1%–27.9%）'))
    print('② 摘要已补')

d.save(P)
print('saved; 段落', len(d.paragraphs))
