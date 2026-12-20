function v3_g03_decision_map()
% V3_G03_DECISION_MAP  【新增图】决策地图：导出逐帧 (真实 SNR t, 工作门限 γ) 与去向分类
%
%  横轴 t、纵轴 γ；区域由三条边界划分：
%    t  < -10 dB            -> 硬中断（接收机失锁，物理地板）
%    t  < snrMin            -> PCS 地板（真实信道连最低熵都撑不起）
%    γ  < snrMin            -> 弃发（预测过低，可恢复）
%    γ  >  t                -> 报废（选熵高于信道可达）
%    γ ≤  t                 -> 成功
%  导出 CSV 供 python 画图。

C = v3_config();
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
G2 = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
hach = @(s) min(max(interp1(G2.Sf,G2.hf, min(max(s,G2.Sf(1)),G2.Sf(end)),'linear','extrap'),0), C.m);

mu = S4.muTe; sg = S4.sigTe; t = S4.trueTe; lid = S4.lidTe;
gamma = mu - C.margin - C.kDefault*sg;
hpick = min(C.m, hach(gamma));
hacT  = hach(t);
snrMin = G2.snrMin_v3;

cls = zeros(numel(t),1);            % 1 成功 2 硬中断 3 PCS地板 4 弃发 5 报废
for i = 1:numel(t)
  if t(i) < C.snrHard,            cls(i) = 2;
  elseif hacT(i) < C.hMin0,       cls(i) = 3;
  elseif hach(gamma(i)) < C.hMin0,cls(i) = 4;
  elseif hpick(i) > hacT(i),      cls(i) = 5;
  else,                           cls(i) = 1;
  end
end
names = {'success','hard','floor','withheld','waste'};
fprintf('\n决策地图（k=%.1f）：\n', C.kDefault);
for c = 1:5
  fprintf('  %-10s %5.1f%%\n', names{c}, 100*mean(cls==c));
end

T = table(t, gamma, hpick, hacT, cls, lid, ...
  'VariableNames',{'t','gamma','hpick','hach_t','cls','level'});
writetable(T, fullfile(C.outTab,'decision_map.csv'));
fprintf('saved tables/decision_map.csv (%d 行)；snrMin = %.2f dB\n', height(T), snrMin);

met = table(snrMin, C.snrHard, C.hMin0, C.kDefault, C.margin, G2.snrMin_v2, ...
  'VariableNames',{'snrMin','snrHard','hMin','k','margin','snrMin_proxy'});
writetable(met, fullfile(C.outTab,'decision_map_meta.csv'));
end
