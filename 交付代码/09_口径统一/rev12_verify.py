# -*- coding: utf-8 -*-
"""第12轮：固定速率描述修正、BMD公式说明、k选择流程、等可靠性措辞、图7分母、图8基线。"""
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


log = []

# ① 固定速率描述修正
A1 = '固定速率策略取 M = 256、H = 8 bit 的均匀 256-QAM，净速率 6.667 bit/复符号。'
B1 = ('固定速率策略在所有帧上采用同一配置，该配置由熵表在标称工作点处选定，为 256-QAM、H = 5.5 bit/复符号、'
      '净速率 4.167 bit/复符号。需要说明，若强制采用均匀 256-QAM（H = 8，净速率 6.667），则在本测试集的 SNR 范围内'
      '互信息始终达不到该速率，交付率降为零，故不构成有意义的固定基线。')
for p in d.paragraphs:
    if A1 in p.text:
        st(p, p.text.replace(A1, B1)); log.append('固定速率描述'); break

# ② BMD 公式严格说明
A2 = '即比特度量译码可达速率（BMD rate）。两者对应不同的译码度量，通常满足 R_BMD ≤ I(X;Y)；'
B2 = ('即各比特位置互信息之和 R_b = Σ_i I(B_i;Y)。需要指出，对 MB 成形星座各比特并不相互独立，'
      '严格意义的比特度量译码可达率应为 R_BMD = H(B_1,…,B_m) − Σ_i H(B_i|Y)，其与 Σ_i I(B_i;Y) 仅在比特独立时相等；'
      '由于 H(B) ≤ Σ_i H(B_b)，有 R_BMD ≤ R_b。本文实现中 R_b 进一步以联合互信息 I(X;Y) 为上限截断，故所用对照值满足'
      'R_used = min(R_b, I(X;Y))。两者对应不同的译码度量；')
for p in d.paragraphs:
    if A2 in p.text:
        st(p, p.text.replace(A2, B2)); log.append('BMD公式说明'); break

# ③ k 选择流程澄清
A3 = '退避系数 k 由物理下界与验证集上界共同确定，不经测试集寻优。'
B3 = ('退避系数 k 的取值流程如下：先由 LDPC 锚定给出最高阶判据的乐观量约 0.75 dB，再除以验证集上预测离散度的中位数'
      '（0.274 dB），得 k ≈ 2.7；考虑到离散度与真实误差仅有中等相关（0.43），实际取 k = 1.5 作为保守折中，'
      '该取值在见到测试集结果之前确定。k ∈ [1.0, 2.5] 的扫描与“吞吐平台位于 3.03–3.05”的观察属于事后敏感性分析，'
      '不参与取值决策。第 IV-D 节两臂的 k = 2.5 与 1.0 分别由“覆盖 0.75 dB 编码缺口”与“与连续臂成功率达到观测匹配”'
      '两个目标确定，后者依赖测试集译码结果，属事后对齐，相关偏差已在第 IV-D 节说明。')
for p in d.paragraphs:
    if A3 in p.text:
        st(p, p.text.replace(A3, B3)); log.append('k选择流程'); break

# ④ 等可靠性措辞
c = 0
for p in d.paragraphs:
    t = p.text
    t2 = (t.replace('在等可靠性条件下，连续 PCS 的译码吞吐', '在译码成功率未观察到显著差异的条件下，连续 PCS 的译码吞吐')
            .replace('在等可靠性条件下，较逐档最优常数速率', '在失败率对齐条件下，较逐档最优常数速率')
            .replace('可靠性基本对齐', '译码成功率未观察到显著差异')
            .replace('等可靠性对照', '近似等可靠性对照'))
    if t2 != t:
        st(p, t2); c += 1
log.append(f'等可靠性措辞[{c}段]')

# ⑤ 图7 分母说明
A5 = '图 7 以各档的译码成功率为横轴'
B5 = ('图 7 的统计范围为 890 个具备可用码率的帧（1080 个测试帧中其余 190 帧因无可行速率而未发送，'
      '既不进入代理成功率的分子也不进入分母）；图中的成功率与判决一致率均以 890 帧为分母，'
      '而表 3 的失败率以全部 1080 帧为分母，两者统计对象不同。图 7 以各档的译码成功率为横轴')
for p in d.paragraphs:
    if A5 in p.text and '890 个具备可用码率的帧（1080' not in p.text:
        st(p, p.text.replace(A5, B5)); log.append('图7分母'); break

# ⑥ 图8 常数速率基线说明
A6 = '图 8(a) 在真正等失败率的条件下比较逐帧自适应与逐档最优常数速率'
B6 = ('图 8(a) 比较逐帧自适应与逐档最优常数速率。需要说明该基线的性质：逐档最优常数速率在测试集上按每档平均吞吐最大化离线选定，'
      '并已知该帧所属湍流档，属于离线 oracle 基线而非可在线部署的策略；两臂通过逐档调节退避系数使整帧失败率对齐后再比较吞吐。'
      '图 8(a) 在真正等失败率的条件下比较逐帧自适应与逐档最优常数速率')
for p in d.paragraphs:
    if A6 in p.text and '离线 oracle 基线' not in p.text:
        st(p, p.text.replace(A6, B6)); log.append('图8基线'); break

d.save(P)
print('✓', log)
