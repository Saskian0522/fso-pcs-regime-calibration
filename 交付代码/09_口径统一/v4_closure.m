function [net, hardOut, floorOut, unav, viol, hPick] = v4_closure(gamma, t, T, hard)
% V4_CLOSURE  口径 V4 的逐帧判决（替换 v3_f05_final.m 里的 run_closure）
%
%   与 run_closure 的输出语义完全一致，保证下游 agg / V3_F05_*.csv 不用改：
%     hardOut : t < hard（接收机失锁，物理地板）
%     floorOut: 真实信道处 R_ach(t)=0（连最低配置都撑不住，熵地板）
%     unav    : 预测门限处 R_ach(γ)=0（预测过低，主动不发）
%     viol    : 预测冒进 —— 所选配置在真实 t 处不可行
%     net     : 交付帧净速率 R*（bit/复符号），失败帧为 0
%
%   输入：gamma 预测门限（dB, n×1）；t 真实 SNR（dB, n×1）；T 由 v4_pas_table 生成
%   典型用法：
%       T = v4_pas_table(5/6);
%       [net(:,im),ho(:,im),po(:,im),uv(:,im),vl(:,im),hp(:,im)] = ...
%           v4_closure(gamma(:,im), trueTe, T, C.snrHard);
%
%   2026-11-24

n = numel(t);
net = zeros(size(t)); hardOut = net; floorOut = net; unav = net; viol = net; hPick = net;

for i = 1:n
  if t(i) < hard
    hardOut(i) = 1;
    continue
  end

  % 真实信道是否还有可用配置（熵地板）
  jt = min(max(round((t(i) - T.Sf(1)) / 0.05) + 1, 1), numel(T.Sf));
  if T.best(jt) < 1
    floorOut(i) = 1;
    continue
  end

  % 发送端：按预测门限选配置
  [~, H, R, ok] = v4_pick(gamma(i), T);
  if ~ok
    unav(i) = 1;
    continue
  end

  % 交付判据：所选配置在真实 SNR 处的互信息是否仍支撑 R
  jg = min(max(round((gamma(i) - T.Sf(1)) / 0.05) + 1, 1), numel(T.Sf));
  cfg = T.best(jg);
  mi_t = interp1(T.Sg, T.MI(cfg, :), min(max(t(i), T.Sg(1)), T.Sg(end)), 'linear', 'extrap');
  if mi_t + 1e-9 >= R
    net(i) = R;
    hPick(i) = H;
  else
    viol(i) = 1;
  end
end
end
