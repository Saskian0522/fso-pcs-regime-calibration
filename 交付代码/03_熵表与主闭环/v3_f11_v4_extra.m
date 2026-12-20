function v3_f11_v4_extra()
% V3_F11_V4_EXTRA  为图 9(b) 与图 10(b) 补两组数据（V4 + 30 dB）
%   (1) 离散化二维扫描：step × minH -> 有效吞吐
%   (2) 判据偏差敏感性：δ 从 -1.5 到 +1.5 dB，点预测 / 退避 / 差值
%
%   输出：tables_V4/V3_G09_discrete_grid_v4.csv, V3_G10_bias_v4.csv

C = v3_config();
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
sh = C.snrShiftDB;
mu = S4.muTe + sh; tr = S4.trueTe + sh; sg = S4.sigTe;
cfgAll = readtable(fullfile(C.outTab,'V3_F02_configs.csv'));
H = cfgAll.H_target;

%% (1) step × minH
steps = [0.25 0.5 1 1.5 2];
mins  = [2 3 4 5 6];
rows = {};
for hs = mins
  for st = steps
    onGrid = abs((H-hs)/st - round((H-hs)/st)) < 1e-9;   % 以 minH 为起点等间距
    mask = onGrid & (H >= hs);
    if ~any(mask), continue; end
    T = v4_pas_table(C.rFEC, mask);
    g = mu - C.margin - C.kDefault*sg;
    [net,~,~,~,~] = v4_closure(g, tr, T, C.snrHard);
    rows(end+1,:) = {st, hs, mean(net)}; %#ok<AGROW>
    fprintf('  step %.2f  minH %d : %.4f\n', st, hs, mean(net));
  end
end
Tg = cell2table(rows,'VariableNames',{'step','minH','goodput'});
writetable(Tg, fullfile(C.outTabV4,'V3_G09_discrete_grid_v4.csv'));

%% (2) 判据偏差敏感性：δ = 实际信道比估计低 δ dB
T0 = v4_pas_table(C.rFEC);
gBO = mu - C.margin - C.kDefault*sg;
gPT = mu - C.margin;
deltas = -1.5:0.25:1.5;
R2 = table();
for d = deltas
  [nb,~,~,~,~] = v4_closure(gBO, tr - d, T0, C.snrHard);
  [np,~,~,~,~] = v4_closure(gPT, tr - d, T0, C.snrHard);
  R2 = [R2; table(d, mean(nb), mean(np), mean(nb)-mean(np), ...
      'VariableNames',{'delta_dB','netBO','netPoint','gap'})]; %#ok<AGROW>
end
writetable(R2, fullfile(C.outTabV4,'V3_G10_bias_v4.csv'));
disp(R2);
fprintf('\n已写出 G09/G10 两组数据\n');
end
