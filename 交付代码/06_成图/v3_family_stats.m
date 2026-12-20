function v3_family_stats()
% 同族网络的闭环吞吐：按实现配对 + bootstrap 置信区间
C  = v3_config();
G  = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
S  = load(fullfile(C.dataDir,'step10_preds.mat'));
hach = @(x) min(max(interp1(G.Sf, G.hf, min(max(x,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), C.m);

t  = S.trueDb(:); mu = S.predMean; sg = std(S.Pall,0,3);
nm = S.names; lv = S.testLid(:); imp = S.testImp(:);
u  = unique(imp); nU = numel(u);

gp = zeros(nU, numel(nm));          % 每个实现的吞吐
for j = 1:numel(nm)
  gth = mu(:,j) - C.margin - C.kDefault*sg(:,j);
  h   = min(C.m, hach(gth));
  gate= (t>=C.snrHard) & (hach(t)>=C.hMin0) & (hach(gth)>=C.hMin0);
  ok  = gate & (h<=hach(t)+1e-9);
  v   = C.rFEC*h.*ok;
  for k = 1:nU
    gp(k,j) = mean(v(imp==u(k)));
  end
end

gi = find(strcmp(nm,'GRU'));
B = 4000; rng(20261111);
fprintf('=== 按实现配对（相对 GRU，退避 k=3）===\n');
rows = {};
for j = 1:numel(nm)
  if j == gi, continue; end
  d = gp(:,j) - gp(:,gi);
  bs = zeros(B,1);
  for b = 1:B
    idx = randi(nU,nU,1);
    bs(b) = mean(d(idx));
  end
  rows(end+1,:) = {nm{j}, mean(d), prctile(bs,2.5), prctile(bs,97.5), sum(d>0), mean(d)/abs(mean(gp(:,gi)))};
end
T = cell2table(rows,'VariableNames',{'vs','meanDiff','lo95','hi95','nPositive','relPct'});
disp(T);

% 分档看 1D-CNN 与 MLP 差在哪
fprintf('\n=== 分档吞吐（退避）===\n');
rows = {};
for j = 1:numel(nm)
  gth = mu(:,j) - C.margin - C.kDefault*sg(:,j);
  h   = min(C.m, hach(gth));
  gate= (t>=C.snrHard) & (hach(t)>=C.hMin0) & (hach(gth)>=C.hMin0);
  ok  = gate & (h<=hach(t)+1e-9);
  v   = C.rFEC*h.*ok;
  r = {nm{j}};
  for L = 1:4, r{end+1} = mean(v(lv==L)); end
  rows(end+1,:) = r;
end
T2 = cell2table(rows,'VariableNames',{'model','weak','moderate','strong','very_strong'});
disp(T2);
writetable(T2, fullfile(C.outTab,'V3_family_bylevel.csv'));
end
