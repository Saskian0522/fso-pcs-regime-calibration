function step9_stat_test()
% =========================================================================
% 【期刊仿真 物理金标准 · Step9】统计显著性检验（OFDM-PCS）
% GRU vs Persistence / Linear-AR，两口径：
%   sample（逐样本，n大但帧间相关）：配对绝对误差 t检验、Wilcoxon(signrank)、Cohen's d
%   implementation（按独立实现，n=20，更严谨）：每实现一个RMSE，配对 t/Wilcoxon
% 判据：两口径 p 均 <0.05 判显著；任一 ≥0.05 如实报"不显著"并讨论。
% 产出：step9_stat.csv
% =========================================================================
clear; clc;
dsDir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\step03_数据集';
s4Dir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\step04_训练GRU';
outDir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\step09_统计检验';
S=load(fullfile(dsDir,'gru_dataset_phys.mat')); D=S.D;
G=load(fullfile(s4Dir,'step4_gru_pred.mat'));
mu=D.normMu; sd=D.normSd; W=D.W; n=numel(D.test.y);
trueDb=D.test.y*sd+mu;
gru=G.predDb;
pers=D.test.X(:,W)*sd+mu;
b=[D.train.X ones(size(D.train.X,1),1)]\D.train.y;
ar=[D.test.X ones(n,1)]*b*sd+mu;

comps={'Persistence','Linear-AR'}; cpred={pers,ar};
GRU_vs=strings(0); maeGain=[]; cohen=[]; pSt=[]; pSw=[];
implGain=[]; pIt=[]; pIw=[];
impIds=unique(D.test.imp);
for c=1:numel(comps)
  eg=abs(trueDb-gru); ec=abs(trueDb-cpred{c});
  d=ec-eg;                                  % 正=GRU误差更小
  maeGain(end+1,1)=mean(d);                 %#ok<AGROW>
  cohen(end+1,1)=mean(d)/std(d);            %#ok<AGROW>
  [~,p1]=ttest(eg,ec); pSt(end+1,1)=p1;     %#ok<AGROW>
  pSw(end+1,1)=signrank(eg,ec);             %#ok<AGROW>
  rg=zeros(numel(impIds),1); rc=rg;
  for k=1:numel(impIds)
    ix=D.test.imp==impIds(k);
    rg(k)=sqrt(mean((trueDb(ix)-gru(ix)).^2));
    rc(k)=sqrt(mean((trueDb(ix)-cpred{c}(ix)).^2));
  end
  implGain(end+1,1)=mean(rc-rg);            %#ok<AGROW>
  [~,p2]=ttest(rg,rc); pIt(end+1,1)=p2;     %#ok<AGROW>
  pIw(end+1,1)=signrank(rg,rc);             %#ok<AGROW>
  GRU_vs(end+1,1)=comps{c};                 %#ok<AGROW>
end
T=table(GRU_vs,maeGain,cohen,pSt,pSw,implGain,pIt,pIw, ...
  'VariableNames',{'GRU_vs','sample_MAE_gain_dB','Cohen_d','sample_p_ttest','sample_p_wilcoxon', ...
                   'impl_RMSE_gain_dB','impl_p_ttest','impl_p_wilcoxon'});
disp(T);
if ~exist(outDir,'dir'); mkdir(outDir); end
writetable(T,fullfile(outDir,'step9_stat.csv'));

for c=1:numel(comps)
  sig = (pSt(c)<.05)&&(pSw(c)<.05)&&(pIt(c)<.05)&&(pIw(c)<.05);
  if sig; fprintf('GRU vs %s：显著（两口径 p<0.05），结论稳健。\n',comps{c});
  else;   fprintf('GRU vs %s：至少一口径 p>=0.05，报为不显著并讨论。\n',comps{c}); end
end
disp('Step9 完成，进入 Step10。');
end

