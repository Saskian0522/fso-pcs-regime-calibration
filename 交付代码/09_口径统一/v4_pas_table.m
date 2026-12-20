function T = v4_pas_table(rFEC, allowedMask)
% V4_PAS_TABLE  按 PAS 标准式重建"可达净速率表"（口径 V4 的核心数据结构）
%
%   R = H - (1-rFEC)*log2(M)        % 净速率（bit/复符号）
%   H ∈ [2, log2 M]                 % 星座熵下界 2（符号位恒均匀）
%   可行 ⇔ MI_{M,H}(γ) ≥ R
%   R_ach(γ) = max{ R : (M,H) 可行 }
%
%   输入：修改V3/data/v3_f02_gmi.mat 的 auditMI (Ncfg×NSNR)、Sg_coarse
%         修改V3/tables/V3_F02_configs.csv 的 (M, H_target)，行序与 auditMI 一致
%   输出：T（struct）
%         T.Sf(1×N) 细网格；T.Rach(1×N) 可达净速率；T.best(1×N) 选中的配置行号（0=不可用）
%         T.M/T.H/T.Rcfg（每行配置的 M / H / 净速率）；T.Sg, T.MI（原始审计矩阵）
%
%   用法： T = v4_pas_table();  T = v4_pas_table(5/6);
%
%   说明：本函数只做"建表"，不含任何策略逻辑；决策用 v4_pick，判决用 v4_deliver。
%   2026-11-24

if nargin < 1 || isempty(rFEC), rFEC = 5/6; end
if nargin < 2 || isempty(allowedMask), allowedMask = true(1, 1); end   % 允许的 (M,H) 子集
C = v3_config();

G   = load(fullfile(C.dataDir, 'v3_f02_gmi.mat'));
cfg = readtable(fullfile(C.outTab, 'V3_F02_configs.csv'));
M = cfg.M;  H = cfg.H_target;
assert(numel(M) == size(G.auditMI,1), 'V3_F02_configs.csv 与 auditMI 行数不一致');

% 子集限制（离散化消融用）：只保留 allowedMask 为真的配置
if isscalar(allowedMask), allowedMask = true(size(M)); end
keep = find(allowedMask(:));
M = M(keep); H = H(keep); G.auditMI = G.auditMI(keep,:); cfg = cfg(keep,:);

R   = H - (1 - rFEC) .* log2(M);                    % 每行配置的净速率
Sf  = -6:0.05:26;
cur = interp1(G.Sg_coarse, G.auditMI.', Sf, 'linear').';   % Ncfg × N

feas = cur >= R;                                     % 可行掩码
Rm   = R .* feas - 1e9 .* (~feas);                   % 不可行置 -1e9
[Rach, idx] = max(Rm, [], 1);
Rach = Rach(:).';
Rach(Rach < 0) = 0;
idx(idx < 1)   = 0;
idx(Rach <= 0) = 0;                                  % 不可用标记

T = struct('Sf', Sf, 'Rach', Rach, 'best', idx, ...
           'M', M(:).', 'H', H(:).', 'Rcfg', R(:).', ...
           'Sg', G.Sg_coarse, 'MI', G.auditMI, 'rFEC', rFEC);

% ---- 自检打印：H=M 时净速率门的 MI 交点应等于 LDPC 锚点的 MIcrit ----
fprintf('\n[V4] 净速率表：Sf %g..%g dB，R ∈ [%.3f, %.3f] bit/sym，地板 %.2f dB\n', ...
  Sf(1), Sf(end), min(Rach(Rach>0)), max(Rach), Sf(find(Rach>0,1,'first')));
fprintf('[V4] 自检（应≈ 4.43/10.91/16.30/21.39 dB）：\n');
for pair = [4 2; 16 4; 64 6; 256 8].'
  i = find(M==pair(1) & H==pair(2), 1);
  if isempty(i), continue; end
  k = find(T.MI(i,:) >= T.Rcfg(i), 1, 'first');   % 避免 interp1 对非严格单调的依赖
  if isempty(k)
    g = NaN;
  elseif k == 1
    g = T.Sg(1);
  else
    % 在相邻两点间线性插值，得到 MI = R 的精确交点
    g = T.Sg(k-1) + (T.Rcfg(i) - T.MI(i,k-1)) / (T.MI(i,k) - T.MI(i,k-1)) * ...
        (T.Sg(k) - T.Sg(k-1));
  end
  fprintf('     M=%3d H=%d  R=%.3f  MI 交点 %.2f dB\n', pair(1), pair(2), T.Rcfg(i), g);
end
end
