function A_bias_transfer()
% 实验 A：精度→吞吐传递曲线
% 对各族网络在预测值上加偏置 b，跑同一闭环，得 goodput(b)
C  = v3_config();
G  = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
P  = load(fullfile(C.dataDir,'step10_preds.mat'));
hach = @(x) min(max(interp1(G.Sf,G.hf,min(max(x,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), C.m);

t = P.trueDb(:); nm = P.names;
mu = P.predMean;                 % 1080 x 4
sg = std(P.Pall, 0, 3);          % 种子离散度
N  = numel(t);

bs = -2:0.1:2;
gp = zeros(numel(bs), numel(nm));
wl = zeros(numel(bs), numel(nm));
for i = 1:numel(bs)
  for j = 1:numel(nm)
    g = mu(:,j) + bs(i) - C.margin - C.kDefault*sg(:,j);
    h = min(C.m, hach(g));
    gate = (t >= C.snrHard) & (hach(t) >= C.hMin0) & (hach(g) >= C.hMin0);
    ok = gate & (h <= hach(t) + 1e-9);
    gp(i,j) = mean(C.rFEC * h .* ok);
    wl(i,j) = mean(gate & ~ok);
  end
end

% 各网络在当前（b=0）时的 RMSE 与吞吐
T = table(); 
rmse = sqrt(mean((mu - t).^2, 1));
for j = 1:numel(nm)
  T = [T; table(string(nm{j}), rmse(j), gp(bs==0,j), 100*wl(bs==0,j), ...
      'VariableNames',{'method','rmse_dB','goodput_at_b0','waste_pct_at_b0'})];
end
disp(T);

% 斜率：在 b=0 附近 ±0.5 dB 的线性拟合（每 0.1 dB 的吞吐变化）
fprintf('\n=== 敏感度（b∈[-0.5,0.5] 线性斜率）===\n');
rows = {};
for j = 1:numel(nm)
  m = abs(bs) <= 0.5;
  p = polyfit(bs(m), gp(m,j), 1);
  gapToGRU = gp(bs==0, j) - gp(bs==0, strcmp(nm,'GRU'));
  % 把"RMSE 差"折成吞吐：用斜率 × ΔRMSE
  dRmse = rmse(j) - rmse(strcmp(nm,'GRU'));
  rows(end+1,:) = {string(nm{j}), rmse(j), p(1), p(1)*0.1, gp(bs==0,j), gapToGRU, dRmse, -p(1)*dRmse};
  fprintf('%-8s RMSE %.3f | 斜率 %+.3f bit/sym per dB（每 0.1 dB %+.4f）| b=0 吞吐 %.4f | 与 GRU 差 %+.4f | ΔRMSE %+.3f dB -> 折算 %+.4f\n', ...
     nm{j}, rmse(j), p(1), p(1)*0.1, gp(bs==0,j), gapToGRU, dRmse, -p(1)*dRmse);
end
S = cell2table(rows,'VariableNames',{'method','rmse_dB','slope_per_dB','slope_per_0p1dB', ...
    'goodput_b0','gap_to_GRU','dRMSE_vs_GRU','dRMSE_implied_gap'});
writetable(S, fullfile(C.outTab,'A_bias_transfer_summary.csv'));

% 曲线明细
Tc = table();
for i = 1:numel(bs)
  row = {bs(i)};
  for j = 1:numel(nm), row{end+1} = gp(i,j); end
  Tc = [Tc; cell2table(row, 'VariableNames',[{'bias_dB'}, cellstr(string(nm))])];
end
writetable(Tc, fullfile(C.outTab,'A_bias_transfer_curves.csv'));
fprintf('\n已保存 tables/A_bias_transfer_*.csv\n');
end
