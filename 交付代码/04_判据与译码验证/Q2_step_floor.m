function Q2_step_floor()
% 连续 vs 离散：把"参数标准降低"拆成两个独立维度
%   维度1 步长（粒度）：0.25 / 0.5 / 1 / 1.5 / 2 bit
%   维度2 下限（最低可选熵）：0.5 / 1 / 1.5 / 2 bit
% 输出：22 组合的闭环吞吐、失败率、报废率
C  = v3_config();
G  = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
P  = load(fullfile(C.dataDir,'step10_preds.mat'));
hach = @(x) min(max(interp1(G.Sf,G.hf,min(max(x,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), C.m);

t = P.trueDb(:); jG = find(strcmp(P.names,'GRU'));
mu = P.predMean(:,jG);
sg = squeeze(std(P.Pall(:,jG,:), 0, 3));
g  = mu - C.margin - C.kDefault*sg;
h  = min(C.m, hach(g));

steps   = [0.25 0.5 1.0 1.5 2.0];
floors  = [0.5 1.0 1.5 2.0];
rows = zeros(1 + numel(steps) + numel(steps)*numel(floors), 5);
r = 0;

% 基线：连续
[gp0, fl0, wl0] = evalH(h, t, hach, C);
r = r + 1; rows(r,:) = [NaN, 0.5, gp0, 100*fl0, 100*wl0];

% 仅步长（下限 0.5）
for s = steps
  hq = quant(h, s, 0.5, C.m);
  [gp, fl, wl] = evalH(hq, t, hach, C);
  r = r + 1; rows(r,:) = [s, 0.5, gp, 100*fl, 100*wl];
end
% 步长 × 下限
for s = steps
  for f = floors
    hq = quant(h, s, f, C.m);
    [gp, fl, wl] = evalH(hq, t, hach, C);
    r = r + 1; rows(r,:) = [s, f, gp, 100*fl, 100*wl];
  end
end

fid = fopen(fullfile(C.outTab,'Q2_step_floor.csv'),'w');
fprintf(fid,'step_bit,floor_bit,goodput,fail_pct,waste_pct\n');
for i = 1:r
  if isnan(rows(i,1))
    fprintf(fid,'continuous,%.1f,%.4f,%.2f,%.2f\n', rows(i,2:5));
  else
    fprintf(fid,'%.2f,%.1f,%.4f,%.2f,%.2f\n', rows(i,:));
  end
end
fclose(fid);
disp('Q2 done');
end

function hq = quant(h, step, floorVal, mmax)
hq = floor(h/step + 1e-9)*step;
hq = max(hq, floorVal);
hq = min(hq, mmax);
end

function [gp, fl, wl] = evalH(h, t, hach, C)
gate = (t >= C.snrHard) & (hach(t) >= C.hMin0) & (h >= C.hMin0);
ok   = gate & (h <= hach(t) + 1e-9);
gp   = mean(C.rFEC * h .* ok);
fl   = mean(~ok);
wl   = mean(gate & ~ok);
end
