# -*- coding: utf-8 -*-
"""压缩 §IV-C 与 §IV-E。"""
import docx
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


def getp(prefix):
    for p in d.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    return None


log = []

# ① 图7 说明压缩
p = getp('图 7 的统计范围为 890 个具备可用码率的帧')
if p is not None:
    st(p, ('图 7 的统计范围为 890 个具备可用码率的帧（其余 190 帧因无可行速率未发送，不计入该图分子与分母），'
           '而表 3 的失败率以全部 1080 帧为分母。四个档位均位于 y = x 上方，弱、中、强、极强档的代理成功率分别高估 '
           '40、18、28 与 27 个百分点，总体判决一致率为 71.3%。这说明门限锚定只反映 AWGN 门限附近的偏差，'
           '帧级累积效应会显著放大乐观量，因此代理吞吐不能直接当作真实译码性能。'
           '本节需要说明：判据偏差（dB）与成功率偏差（百分点）属不同层面的量，不宜直接换算。'))
    log.append('压缩图7说明')

# ② 等失败率段：去 k 并压缩
p = getp('为对齐两臂的可靠性，对每档单独调节退避系数')
if p is not None:
    st(p, ('为对齐两臂可靠性，对每档调整 PCS 的退避裕量使其整帧失败率接近常数速率臂（常数臂失败率依次为 0%、20.0%、22.6% 与 29.3%）。'
           '施加 PAS 约束后，PCS 吞吐在弱档为 5.167 bit/复符号、与常数速率持平；中、强档分别高 5.1% 与 38.2%；'
           '极强档因熵地板抬高了 PCS 的最低可达失败率，两臂无法精确对齐（PCS 最低 35.6% 对常数臂 29.3%），'
           '该档结果只作趋势参考。'))
    log.append('压缩等失败率段')

# ③ 固定风速段合并压缩
p1 = getp('上述结果均在慢衰落前提下取得')
p2 = getp('图 9 给出两组设定下三个关键量的对比')
if p1 is not None:
    st(p1, ('上述结果均在慢衰落前提下取得。为界定适用范围，将四档等效风速统一固定为 v = 0.5 m/s，其余参数不变，'
            '分别以 60 Hz 与 240 Hz 帧率重建数据集并重跑闭环；此时强与极强档的 Tframe/τc 分别升至 2.1 与 8.3，'
            '已不满足帧级预测的前提。图 9 显示：慢衰落设定下 RMSE 在极强档回落，而固定风速下随湍流等级持续恶化。'
            '原因在于慢衰落设定通过下调等效风速把帧域一阶自相关维持在 0.48–0.98、相干时间保持在 1.7–4.1 帧，'
            '使历史窗内始终含可用信息；固定风速下相干时间由约 10 帧压缩至不足 1 帧，一帧之内信道已多次变化。'))
    log.append('合并固定风速段')
if p2 is not None:
    p2._p.getparent().remove(p2._p); log.append('删图9解释段')

# ④ SNR 扫描压缩
p = getp('本节最后把四档标称同步平移至')
if p is not None:
    st(p, ('最后把四档标称同步平移至 15、20、25 与 30 dB（z-score 归一化与判据对常数平移不变，无需重训）。'
           '相对 Genie 的效率由 80.1% 升至 89.6%，而相对固定速率的增益由 +47.4% 降至 +41.6%，二者方向相反'
           '（分母不同），约在 23 dB 交叉；15–30 dB 全区间增益保持在 41.6%–47.4%，说明结论不依赖特定工作点。'))
    log.append('压缩SNR扫描段')

d.save(P)
print('✓', log)
t = '\n'.join(q.text for q in docx.Document(P).paragraphs)
import re
print('段数', len(docx.Document(P).paragraphs), ' k=残留:', len(re.findall(r'k\s*[=＝]', t)), ' 图数', len(docx.Document(P).inline_shapes))
