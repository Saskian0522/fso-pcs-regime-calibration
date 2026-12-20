function v3_g07_discrete_v4()
% V3_G07_DISCRETE_V4  图 9：连续选熵 vs 离散选熵（V4 口径 + 30 dB）
%
%   做法：同一张 MI 表，只把"可选配置集合"限制成离散熵格点，其余（退避门限、
%   判决、评价）完全不变。这样比较的是纯粹的"连续/离散"代价。
%
%   限制方式：在 28 个 (M,H) 配置里，只保留 H 落在给定格点上的那些。
%     step = 0.5 : 全部（本文配置本身就是 0.5 步长）→ 连续基线
%     step = 1.0 : H ∈ {2,3,4,5,6,7,8}
%     step = 2.0 : H ∈ {2,4,6,8}
%     minH = 4   : 抬高最低熵（另叠加 step=0.5 / 1.0）
%
%   输出：tables_V4/V3_G07_discrete_v4.csv
%   2026-11-24

C = v3_config();
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
sh = C.snrShiftDB;
mu = S4.muTe + sh;  tr = S4.trueTe + sh;  pe = S4.persTe + sh;  sg = S4.sigTe;
lid = S4.lidTe;

cfgAll = readtable(fullfile(C.outTab,'V3_F02_configs.csv'));
H = cfgAll.H_target;  M = cfgAll.M;

cases = { ...
  'continuous (0.5 step, H>=2)', 0.5, 2; ...
  'step 1.0, H>=2',              1.0, 2; ...
  'step 2.0, H>=2',              2.0, 2; ...
  'step 0.5, H>=4',              0.5, 4; ...
  'step 1.0, H>=4',              1.0, 4};

rows = {};
for ci = 1:size(cases,1)
  st = cases{ci,2}; hm = cases{ci,3};
  onGrid = abs(H/st - round(H/st)) < 1e-9;
  mask = onGrid & (H >= hm);
  if ~any(mask)
    continue
  end
  T = v4_pas_table(C.rFEC, mask);
  % 发送端门限：与主实验同一个 k=3
  gBO = mu - C.margin - C.kDefault*sg;
  [netBO,~,~,~,viBO] = v4_closure(gBO, tr, T, C.snrHard);
  [netGE,~,~,~,~]     = v4_closure(tr,  tr, T, C.snrHard);   % Genie
  for L = 1:4
    sL = lid==L;
    rows(end+1,:) = {cases{ci,1}, st, hm, L, mean(netBO(sL)), 100*mean(viBO(sL)), mean(netGE(sL))}; %#ok<AGROW>
  end
  rows(end+1,:) = {cases{ci,1}, st, hm, 0, mean(netBO), 100*mean(viBO), mean(netGE)}; %#ok<AGROW>
  fprintf('  %-28s 总体 %.4f  报废 %.1f%%  (Genie %.4f)\n', cases{ci,1}, mean(netBO), 100*mean(viBO), mean(netGE));
end

Td = cell2table(rows,'VariableNames',{'config','step','minH','level','netThroughput','wastePct','genieNet'});
writetable(Td, fullfile(C.outTabV4,'V3_G07_discrete_v4.csv'));

% ---- 相对损失的汇总 ----
base = Td(Td.config==string(cases{1,1}) & Td.level==0, :);
fprintf('\n--- 连续 -> 离散的损失（总体）---\n');
for ci = 1:size(cases,1)
  r = Td(Td.config==string(cases{ci,1}) & Td.level==0, :);
  if isempty(r), continue; end
  fprintf('  %-28s %.4f  (%+.1f%%)\n', cases{ci,1}, r.netThroughput, 100*(r.netThroughput/base.netThroughput-1));
end
fprintf('\n已写出: %s\n', fullfile(C.outTabV4,'V3_G07_discrete_v4.csv'));
end
