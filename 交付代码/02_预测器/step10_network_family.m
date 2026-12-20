function step10_network_family()
% =========================================================================
% 【期刊仿真 物理金标准 · Step10】同族网络对比（OFDM-PCS）
% GRU / LSTM / 1D-CNN / MLP，相同数据、训练超参，各 nSeed 种子，
% 报 参数量、test RMSE/MAE(mean±std)、单帧延迟 latency；并做 GRU vs 各网络
% 逐样本(Wilcoxon)与按实现(Wilcoxon)显著性。
% 产出：step10_family.csv、step10_bylevel.csv、step10_family.png
% =========================================================================
clear; clc;
dsDir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step03_数据集';
outDir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step10_同族网络';
S=load(fullfile(dsDir,'gru_dataset_phys.mat')); D=S.D;
W=D.W; mu=D.normMu; sd=D.normSd; levels=D.levels; nL=numel(levels);
trueDb=D.test.y*sd+mu; n=numel(trueDb);

nSeed=5;
opts=trainingOptions('adam','MaxEpochs',100,'MiniBatchSize',128, ...
  'Shuffle','every-epoch','Verbose',false,'Plots','none', ...
  'InitialLearnRate',0.01,'LearnRateSchedule','piecewise', ...
  'LearnRateDropFactor',0.5,'LearnRateDropPeriod',40);

names={'GRU','LSTM','1D-CNN','MLP'}; nM=numel(names);
Pall=zeros(n,nM,nSeed); params=zeros(nM,1); lat=zeros(nM,1);
for m=1:nM
  nm=names{m};
  isFeat=strcmp(nm,'MLP');
  layers=make_net(nm,W);
  for s=1:nSeed
    fprintf('step10 %s seed%d/%d ...\n',nm,s,nSeed);
    rng(5500+100*m+s);
    if isFeat
      net=trainNetwork(D.train.X,D.train.y,layers,opts);
      Pall(:,m,s)=predict(net,D.test.X)*sd+mu;
    else
      net=trainNetwork(D.train.Xcell,D.train.y,layers,opts);
      Pall(:,m,s)=predict(net,D.test.Xcell)*sd+mu;
    end
    if s==1
      nP=count_params(net);
      params(m)=nP;
      if isFeat; lat(m)=timeit(@()predict(net,D.test.X(1,:)))*1000;
      else;       lat(m)=timeit(@()predict(net,{D.test.Xcell{1}}))*1000; end
    end
  end
end

%% ---------- 主表 ----------
predMean=mean(Pall,3);
rmseV=zeros(nM,1); maeV=zeros(nM,1); rmseStd=zeros(nM,1);
for m=1:nM
  rSeed=squeeze(Pall(:,m,:));
  rmseK=sqrt(mean((trueDb-rSeed).^2,1));
  rmseV(m)=mean(rmseK); rmseStd(m)=std(rmseK);
  maeV(m)=mean(abs(trueDb-predMean(:,m)));
end
T=table(string(names)',params,rmseV,rmseStd,maeV,lat, ...
  'VariableNames',{'Method','Params','RMSE_dB','RMSE_std','MAE_dB','latency_ms'});
disp(T);

%% ---------- 分档表 ----------
rLv=zeros(nL,nM);
for li=1:nL
  sel=D.test.lid==li;
  for m=1:nM
    rLv(li,m)=sqrt(mean((trueDb(sel)-predMean(sel,m)).^2));
  end
end
Tlv=table(string(levels)',rLv(:,1),rLv(:,2),rLv(:,3),rLv(:,4), ...
  'VariableNames',[{'level'},strrep(names,'-','_')]);
disp(Tlv);

if ~exist(outDir,'dir'); mkdir(outDir); end
writetable(T,fullfile(outDir,'step10_family.csv'));
writetable(Tlv,fullfile(outDir,'step10_bylevel.csv'));

%% ---------- 显著性 GRU vs 其他（配对：ttest + Wilcoxon；样本级 + 实现级） ----------
impIds=unique(D.test.imp); nI=numel(impIds);
eGRU=abs(trueDb-predMean(:,1));
cmpRows={};
fprintf('\nGRU vs : MAEgain Cohen_d s_ttest  s_Wilcox i_RMSEgain i_ttest i_Wilcox\n');
for m=1:nM
  if m==1; continue; end
  em=abs(trueDb-predMean(:,m));
  dS=em-eGRU;                         % 每样本 MAE 差（正=GRU好）
  sGain=mean(dS); coD=mean(dS)/std(dS);
  [~,sPT]=ttest(eGRU,em); sPW=signrank(eGRU,em);
  rg=zeros(nI,1); ro=zeros(nI,1);
  for k=1:nI
    ix=D.test.imp==impIds(k);
    rg(k)=sqrt(mean((trueDb(ix)-predMean(ix,1)).^2));
    ro(k)=sqrt(mean((trueDb(ix)-predMean(ix,m)).^2));
  end
  iGain=mean(ro-rg);
  [~,iPT]=ttest(rg,ro); iPW=signrank(rg,ro);
  cmpRows(end+1,:)={names{m},sGain,coD,sPT,sPW,iGain,iPT,iPW}; %#ok<AGROW>
  fprintf('%-7s %7.4f %7.3f %8.2g %9.2g %10.4f %8.2g %9.2g\n', ...
    names{m},sGain,coD,sPT,sPW,iGain,iPT,iPW);
end
Tp=table(cmpRows(:,1),cell2mat(cmpRows(:,2)),cell2mat(cmpRows(:,3)),cell2mat(cmpRows(:,4)), ...
  cell2mat(cmpRows(:,5)),cell2mat(cmpRows(:,6)),cell2mat(cmpRows(:,7)),cell2mat(cmpRows(:,8)), ...
  'VariableNames',{'GRU_vs','sample_MAE_gain_dB','sample_Cohen_d','sample_p_ttest', ...
  'sample_p_wilcoxon','impl_RMSE_gain_dB','impl_p_ttest','impl_p_wilcoxon'});
disp(Tp);
writetable(Tp,fullfile(outDir,'step10_paired.csv'));

%% ---------- 图 ----------
% NPG按names: GRU红 LSTM浅橙 1D-CNN浅蓝 MLP棕
cols=[0.902 0.294 0.208;0.953 0.608 0.498;0.302 0.733 0.835;0.494 0.380 0.282];
f=figure('Color','w','Position',[100 100 1200 480]);
ax1=subplot(1,2,1);
b=bar(ax1,categorical(names,names),rmseV,0.6);
b.FaceColor='flat'; b.CData=cols;
grid(ax1,'on'); ax1.GridAlpha=.15; hold(ax1);
errorbar(ax1,1:nM,rmseV,rmseStd,'k','linestyle','none','CapSize',8);
ylabel(ax1,'test RMSE (dB)'); title(ax1,'同族网络精度');
for m=1:nM; text(m,rmseV(m)+rmseStd(m)+.02,sprintf('%.2f',rmseV(m)),'HorizontalAlignment','center'); end

ax2=subplot(1,2,2);
scatter(ax2,params,rmseV,120+lat*15,cols,'filled'); hold(ax2);
for m=1:nM; text(params(m),rmseV(m)+.02,names{m},'HorizontalAlignment','center'); end
grid(ax2,'on'); ax2.GridAlpha=.15;
xlabel(ax2,'参数量'); ylabel(ax2,'test RMSE (dB)'); title(ax2,'精度-复杂度（气泡=单帧延迟）');
set([ax1 ax2],'Toolbar',[]);
exportgraphics(f,fullfile(outDir,'step10_family.png'),'Resolution',150);
disp('Step10 完成，进入 Step11。');
end

function layers=make_net(nm,W)
switch nm
  case 'GRU'
    layers=[sequenceInputLayer(1,'MinLength',W) ...
            gruLayer(8,'OutputMode','sequence') ...
            gruLayer(8,'OutputMode','last') ...
            fullyConnectedLayer(1) regressionLayer];
  case 'LSTM'
    layers=[sequenceInputLayer(1,'MinLength',W) ...
            lstmLayer(8,'OutputMode','sequence') ...
            lstmLayer(8,'OutputMode','last') ...
            fullyConnectedLayer(1) regressionLayer];
  case '1D-CNN'
    layers=[sequenceInputLayer(1,'MinLength',W) ...
            convolution1dLayer(3,16,'Padding','same') reluLayer ...
            globalAveragePooling1dLayer fullyConnectedLayer(1) regressionLayer];
  case 'MLP'
    layers=[featureInputLayer(W) fullyConnectedLayer(16) reluLayer ...
            fullyConnectedLayer(1) regressionLayer];
end
end

function nP=count_params(net)
nP=0;
for i=1:numel(net.Layers)
  L=net.Layers(i);
  for fn={'Weights','Bias','InputWeights','RecurrentWeights'}
    if isprop(L,fn{1}); nP=nP+numel(L.(fn{1})); end
  end
end
end
