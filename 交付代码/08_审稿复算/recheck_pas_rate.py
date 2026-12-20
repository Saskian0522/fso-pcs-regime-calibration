# -*- coding: utf-8 -*-
"""
复算：把闭环净速率从「R = H * rFEC」改为 PAS 标准式「R = H - (1-rFEC)*m」。

用途：复现《审稿意见》附录 B 的表格。
输入：修改V3/tables/V3_P02_perframe_net.csv（1080 帧 × 5 策略，逐帧净速率）
输出：08_审稿复算/复算_PAS口径.csv

说明：
  - 原脚本 net = H * rFEC  =>  H = net / rFEC，再按 R_pas = H - (1-rFEC)*m 重算；
  - 只有交付帧（net>0）才有 H；失败帧两口径都为 0；
  - H <= (1-r)FEC*m = 1.333 bit 的交付帧在 PAS 下无法实现（净速率为负），单独统计占比。
"""
import os
import pandas as pd
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))          # 工程根
SRC = os.path.join(ROOT, '交付代码', '07_数据与结果', '03_闭环与统计',
                   'V3_P02_perframe_net.csv')
OUT = os.path.join(HERE, '复算_PAS口径.csv')

R_FEC = 5.0 / 6.0
M = 8
OVH = (1 - R_FEC) * M          # 1.3333 bit/sym
LEVEL_NAME = {1: '弱 r0=20mm', 2: '中 r0=5mm', 3: '强 r0=2mm', 4: '极强 r0=1mm'}


def convert(net):
    """net(=H*r) -> H -> R_pas"""
    H = np.where(net > 0, net / R_FEC, 0.0)
    R = np.where(net > 0, H - OVH, 0.0)
    return H, R


def main():
    d = pd.read_csv(SRC)
    methods = [c for c in d.columns if c != 'level']
    rows = []

    for scope in ['overall'] + sorted(d['level'].unique()):
        sub = d if scope == 'overall' else d[d['level'] == scope]
        for meth in methods:
            net = sub[meth].to_numpy(float)
            H, R = convert(net)
            deliv = net > 0
            rows.append({
                '口径': 'overall' if scope == 'overall' else LEVEL_NAME.get(scope, scope),
                '方法': meth,
                '原报净吞吐_R=H*r': round(net.mean(), 4),
                'PAS净吞吐_R=H-(1-r)m': round(R.mean(), 4),
                '交付帧占比_%': round(100 * deliv.mean(), 2),
                '交付帧平均H_bit': round(H[deliv].mean(), 3) if deliv.any() else 0.0,
                '交付帧中H<=1.333占比_%': round(100 * ((H <= OVH) & deliv).mean(), 2),
            })

    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False, encoding='utf-8-sig')

    print(f'源文件 : {SRC}')
    print(f'输出   : {OUT}')
    print(f'(1-r)m  = {OVH:.4f} bit/sym\n')
    print(out.to_string(index=False))

    # 关键结论
    o = out[out['口径'] == 'overall'].set_index('方法')
    print('\n--- 总体口径对比 ---')
    BO = 'GRUBO'          # 注意：CSV 里的列名是 GRUBO（无连字符）
    g0, g1 = o.loc['GRU', '原报净吞吐_R=H*r'], o.loc[BO, '原报净吞吐_R=H*r']
    p0, p1 = o.loc['GRU', 'PAS净吞吐_R=H-(1-r)m'], o.loc[BO, 'PAS净吞吐_R=H-(1-r)m']
    print(f'退避相对点预测: 原口径 +{100*(g1-g0)/g0:.1f}%   PAS口径 +{100*(p1-p0)/p0:.1f}%')
    s = out[(out['口径'] == LEVEL_NAME[3])].set_index('方法')
    print(f'强档:           原口径 {s.loc["GRU","原报净吞吐_R=H*r"]:.3f} -> '
          f'{s.loc[BO,"原报净吞吐_R=H*r"]:.3f}；'
          f'PAS口径 {s.loc["GRU","PAS净吞吐_R=H-(1-r)m"]:.3f} -> '
          f'{s.loc[BO,"PAS净吞吐_R=H-(1-r)m"]:.3f}')


if __name__ == '__main__':
    main()
