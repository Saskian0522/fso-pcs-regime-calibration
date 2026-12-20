function [M, H, R, ok] = v4_pick(gamma, T)
% V4_PICK  按口径 V4 选配置：给定（预测的）门限 γ，返回 (M, H, R)
%
%   发送端只做一件事：在 γ_th 处查表，取净速率最大的可行配置。
%   等价于 R = T.Rach(γ)、并回读该行配置。
%
%   输入：gamma 门限（标量，dB）；T 由 v4_pas_table 生成
%   输出：M 调制阶数；H 选定熵；R 净速率；ok=false 表示该 γ 下无可用配置（不应发送）

j = round((gamma - T.Sf(1)) / 0.05) + 1;
j = min(max(j, 1), numel(T.Sf));
i = T.best(j);
if i < 1
  M = NaN; H = NaN; R = 0; ok = false;
  return
end
M = T.M(i); H = T.H(i); R = T.Rcfg(i); ok = true;
end
