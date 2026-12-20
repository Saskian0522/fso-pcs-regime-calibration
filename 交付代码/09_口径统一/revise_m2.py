# -*- coding: utf-8 -*-
"""按审稿意见 M2 修订：①表 3 增离散 MCS 基线 ②摘要/结论主基线改为逐档最优常数速率与 SOTA ③30 dB 定位说明。"""
import copy
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
d = docx.Document(P)


def set_text(p, t):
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


# ---------- ① 表 3 增两行 ----------
tb = d.tables[2]
rows = {r.cells[0].text.strip(): r for r in tb.rows}
tpl = copy.deepcopy(rows['GRU 点预测']._tr)
NEW = [['离散 MCS（同预测，未退避）', '4.662', '15.6', '15.6'],
       ['离散 MCS（同预测，含退避）', '4.760', '8.3', '8.3']]
cur = rows['GRU 点预测']._tr
for vals in NEW:
    tr = copy.deepcopy(tpl)
    cur.addnext(tr)
    cur = tr
    target = next(r for r in tb.rows if r._tr is tr)
    for j, v in enumerate(vals):
        set_text(target.cells[j].paragraphs[0], v)
print('表3 行数:', len(tb.rows))

# ---------- ② §IV-B 增加 MCS 对照 ----------
p = find('表 3 给出五种策略的总体有效吞吐与失败率')
if p:
    t = p.text.replace('表 3 给出五种策略的总体有效吞吐与失败率：',
                       '表 3 给出五种策略与两组离散 MCS 基线的总体有效吞吐与失败率。')
    t = t.replace('需强调，退避相对点预测的吞吐增益 +3.4% 在配对符号检验下并不显著（p = 0.50），但报废率近乎腰斩——其价值在于安全性，而非吞吐。',
                  '需强调，退避相对点预测的吞吐增益 +3.4% 在配对符号检验下并不显著（p = 0.50），但报废率近乎腰斩——其价值在于安全性，而非吞吐。'
                  '为界定“连续速率”本身的价值，把动作集合换成 16 种离散 MCS（4/16/64/256-QAM × 1/2、2/3、3/4、5/6 码率），'
                  '沿用同一 GRU 预测与同一退避规则：最优离散 MCS 自适应的吞吐为 4.760 bit/复符号、报废率 8.3%，'
                  '连续速率 PCS 相对它高 3.6%（分档为 +0.0%/+2.6%/+6.9%/+8.9%），即连续速率的增益随湍流增强而放大，'
                  '在强/极强档达到 6.9%/8.9%。')
    set_text(p, t)
    print('§IV-B 已更新')

# ---------- ③ §IV-C 补一句 SOTA 定位 ----------
p = find('PCS 的增益来自两部分')
if p:
    t = p.text.replace('PCS 的增益来自两部分：预测器更准和速率可连续取值。',
                       'PCS 的增益来自两部分：预测器更准和速率可连续取值。前者由表 3 的 GRU 与 Persistence 两行给出，'
                       '后者由表 3 的连续速率 PCS 与离散 MCS 两行给出（+3.6%）。'
                       '本节进一步把“连续”两个字拆开，单独度量熵格点离散化带来的损失。')
    set_text(p, t)
    print('§IV-C 已更新')

# ---------- ④ 摘要主基线改写 ----------
p = find('仿真表明，GRU 一步预测 RMSE 为 2.214 dB')
if p:
    old = ('仿真表明，GRU 一步预测 RMSE 为 2.214 dB；闭环有效吞吐由固定速率的 3.481 提升至 4.929 bit/复符号，'
           '达同口径 Genie 上界的 89.6%，强/极强湍流档分别为固定速率的 2.47/32 倍；')
    new = ('仿真表明，GRU 一步预测 RMSE 为 2.214 dB；在同等信道预测与同等退避规则下，连续速率成形的有效吞吐为 '
           '4.929 bit/复符号，较最优离散 MCS 自适应高 3.6%（强/极强档 6.9%/8.9%），达同口径 Genie 上界的 89.6%，'
           '较逐档最优常数速率在强/极强档分别高 26.2%/110.7%；')
    if old in p.text:
        set_text(p, p.text.replace(old, new))
        print('摘要已改写')
    else:
        print('⚠ 摘要原句未匹配')

# ---------- ⑤ 结论同步 ----------
p = find('三项归因结论如下')
if p:
    old = '闭环有效吞吐由固定速率的 3.481 提升至 4.929 bit/复符号（达同口径 Genie 上界的 89.6%，强湍流档 2.47 倍、极强档 32 倍）'
    new = ('闭环有效吞吐为 4.929 bit/复符号（较同预测的离散 MCS 高 3.6%、达同口径 Genie 上界的 89.6%，'
           '较逐档最优常数速率在强/极强档高 26.2%/110.7%）')
    if old in p.text:
        set_text(p, p.text.replace(old, new))
        print('结论已改写')

# ---------- ⑥ 30 dB 定位说明 ----------
p = find('需要说明帧级决策的时间尺度前提')
if p:
    t = p.text.replace('需要说明帧级决策的时间尺度前提。',
                       '本文取 30 dB 作为高信噪比设计点（相当于 1 km 晴空链路在 100 mW 发射、10 cm 口径、'
                       'APD 接收下的量级上界），并在第 IV-F 节给出 15/20/25/30 dB 的完整扫描以覆盖实验链路的常见范围；'
                       '其中 20 dB 下总体效率为 82.5%、相对固定速率的增益为 +46.4%，与 30 dB 的 89.6%/+41.6% 同向。'
                       '需要说明帧级决策的时间尺度前提。')
    set_text(p, t)
    print('30 dB 定位已补')

d.save(P)
print('saved')
