function A2_noise_transfer()
% 实验 A（改进版）：把"预测误差"折算成吞吐
% 思路：对 GRU 预测叠加白噪声 sigma，扫出 goodput(sigma)；
%       再把各网络的 RMSE 折算为等效附加噪声 sigma_eq = sqrt(RMSE^2 - RMSE_GRU^2)，
%       读出该 sigma 下的"应有吞吐"，与实测吞吐对比：
%       若两者接近 -> 差距由误差幅度解释；若实测更差 -> 说明误差结构（相关性）也起作用。
C  = v3_config();
G  = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
P  = load(fullfile(C.dataDir,'step10_preds.mat'));
hach = @(x) min(max(interp1(G.Sf,G.hf,min(max(x,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), C.m);

t = P.trueDb(:); nm = P.names; mu = P.predMean; sg = std(P.Pall,0,3);
N = numel(t);
jG = find(strcmp(nm,'GRU'));

rng(20261118);
Nmc = 40;                              % 每个 sigma 的噪声实现数（平滑曲线）
ss  = 0:0.1:3.0;
gpS = zeros(numel(ss),1); wlS = zeros(numel(ss),1);
for i = 1:numel(ss)
  acc = 0; accw = 0;
  for r = 1:Nmc
    mup = mu(:,jG) + ss(i)*randn(N,1);
    g = mup - C.margin - C.kDefault*sg(:,jG);
    h = min(C.m, hach(g));
    gate = (t >= C.snrHard) & (hach(t) >= C.hMin0) & (hach(g) >= C.hMin0);
    ok = gate & (h <= hach(t) + 1e-9);
    acc = acc + mean(C.rFEC * h .* ok);
    accw = accw + mean(gate & ~ok);
  end
  gpS(i) = acc/Nmc; wlS(i) = accw/Nmc;
end

rmse = sqrt(mean((mu - t).^2, 1));
gp0  = zeros(1,numel(nm));
for j = 1:numel(nm)
  g = mu(:,j) - C.margin - C.kDefault*sg(:,j);
  h = min(C.m, hach(g));
  gate = (t >= C.snrHard) & (hach(t) >= C.hMin0) & (hach(g) >= C.hMin0);
  ok = gate & (h <= hach(t) + 1e-9);
  gp0(j) = mean(C.rFEC * h .* ok);
end

fprintf('%-8s %7s %10s %10s %10s %9s\n','method','RMSE','goodput实测','sigma_eq','曲线预测','差异');
rows = {};
for j = 1:numel(nm)
  dR = max(rmse(j)^2 - rmse(jG)^2, 0);
  seq = sqrt(dR);
  pred = interp1(ss, gpS, min(seq, max(ss)));
  rows(end+1,:) = {string(nm{j}), rmse(j), gp0(j), seq, pred, gp0(j)-pred};
  fprintf('%-8s %7.3f %10.4f %10.3f %10.4f %+9.4f\n', nm{j}, rmse(j), gp0(j), seq, pred, gp0(j)-pred);
end
T = cell2table(rows,'VariableNames',{'method','rmse_dB','goodput_meas','sigma_equiv_dB','goodput_pred_from_curve','residual'});
writetable(T, fullfile(C.outTab,'A2_noise_transfer_summary.csv'));
Tc = table(ss(:), gpS, 100*wlS, 'VariableNames',{'added_sigma_dB','goodput','waste_pct'});
writetable(Tc, fullfile(C.outTab,'A2_noise_transfer_curve.csv'));

% 折算：每 0.1 dB 误差的吞吐代价（曲线在 sigma=0.5~1.5 区间的平均斜率）
m = ss>=0.5 & ss<=1.5;
p = polyfit(ss(m), gpS(m), 1);
fprintf('\n曲线斜率（sigma∈[0.5,1.5]）: %+.3f bit/sym per dB 误差（每 0.1 dB %+.4f）\n', p(1), p(1)*0.1);
fprintf('GRU→基线起点 %.4f；sigma=1 dB 时 %.4f（-%.1f%%）；sigma=2 dB 时 %.4f（-%.1f%%）\n', ...
   gpS(1), interp1(ss,gpS,1), 100*(1-interp1(ss,gpS,1)/gpS(1)), interp1(ss,gpS,2), 100*(1-interp1(ss,gpS,2)/gpS(1)));
end
