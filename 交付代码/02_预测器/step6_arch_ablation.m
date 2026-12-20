function step6_arch_ablation()
% =========================================================================
% 【期刊仿真 物理金标准 · Step6】结构消融（OFDM-PCS）
% 扫描 层数 L∈{1,2,3} × 隐藏单元 H∈{8,16,32,64}（共12配置），每配置 nSeed 个种子，
% 报参数量、test RMSE(总体 + 强/极强主战场) mean±SE。
% 用 one-SE 规则选 Pareto 拐点：按参数量升序，第一个 RMSE ≤ minRMSE+SE 的配置。
% L3 用于回答“更深是否有益”：预期 L3 不优于 L2（小数据、堆叠RNN优化更难），
% 且 H64 等超大配置出现容量饱和/轻度过拟合（总体 RMSE 不降反升）。
% 产出：step6_ablation.csv、step6_ablation.png
% =========================================================================
clear; clc;
dsDir  = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step03_数据集';
outDir = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step06_结构消融';
S = load(fullfile(dsDir,'gru_dataset_phys.mat')); D = S.D;
W=D.W; mu=D.normMu; sd=D.normSd; levels=D.levels; nL=numel(levels);
trueDb = D.test.y*sd+mu;

nSeed=5; EPOCHS=100; BATCH=128;
opts = trainingOptions('adam','MaxEpochs',EPOCHS,'MiniBatchSize',BATCH, ...
  'Shuffle','every-epoch','Verbose',false,'Plots','none', ...
  'InitialLearnRate',0.01,'LearnRateSchedule','piecewise', ...
  'LearnRateDropFactor',0.5,'LearnRateDropPeriod',40);

Lset=[1 1 1 1 2 2 2 2];
Hset=[8 16 32 64 8 16 32 64];
nC=numel(Lset);
params=zeros(nC,1);
rAll=zeros(nC,nSeed); rHV=zeros(nC,nSeed); rLv=zeros(nC,nL);
for c=1:nC
  L=Lset(c); H=Hset(c);
  layers=make_gru(W,L,H);
  for s=1:nSeed
    fprintf('step6 L%d-H%d seed%d/%d ...\n',L,H,s,nSeed);
    rng(3000+100*c+s);
    net=trainNetwork(D.train.Xcell,D.train.y,layers,opts);
    pN=predict(net,D.test.Xcell)*sd+mu;
    rAll(c,s)=sqrt(mean((trueDb-pN).^2));
    hv=(D.test.lid==3)|(D.test.lid==4);
    rHV(c,s)=sqrt(mean((trueDb(hv)-pN(hv)).^2));
    for li=1:nL
      sel=D.test.lid==li;
      rLv(c,li)=rLv(c,li)+sqrt(mean((trueDb(sel)-pN(sel)).^2))/nSeed;
    end
    if s==1
      nP=0;
      nP=count_params(net);
      params(c)=nP;
    end
  end
end

%% ---------- 汇总 ----------
allMean=mean(rAll,2); allSE=std(rAll,0,2)/sqrt(nSeed);
hvMean=mean(rHV,2);  hvSE=std(rHV,0,2)/sqrt(nSeed);
name=arrayfun(@(c)sprintf('L%d-H%d',Lset(c),Hset(c)),1:nC,'UniformOutput',false)';
T=table(string(name),Lset',Hset',params,allMean,allSE,hvMean,hvSE, ...
  'VariableNames',{'config','L','H','params','RMSE_all','SE_all','RMSE_strongVery','SE_HV'});
disp(T);

%% ---------- one-SE（主战场 strong+very） ----------
[~,imin]=min(hvMean); thr=hvMean(imin)+hvSE(imin);
[~,ord]=sort(params,'ascend');
selCfg=0;
for k=1:nC
  c=ord(k);
  if hvMean(c)<=thr; selCfg=c; break; end
end
fprintf('one-SE 选中: %s (params=%d, 强/极强RMSE=%.4f)\n',name{selCfg},params(selCfg),hvMean(selCfg));

if ~exist(outDir,'dir'); mkdir(outDir); end
writetable(T,fullfile(outDir,'step6_ablation.csv'));
save(fullfile(outDir,'step6_ablation.mat'),'T','selCfg','rLv','name');

%% ---------- 图 ----------
f=figure('Color','w','Position',[100 100 1200 480]);
ax1=subplot(1,2,1);
semilogx(ax1,params,hvMean,'o-','Color',[0.235 0.329 0.533],'MarkerFaceColor',[0.235 0.329 0.533]); hold(ax1);
yline(ax1,thr,'--','one-SE 阈值','Color',[0.6 0.6 0.6]);
plot(ax1,params(selCfg),hvMean(selCfg),'d','MarkerFaceColor',[0.902 0.294 0.208],'MarkerSize',13);
for c=1:nC; text(params(c),hvMean(c)-0.03,name{c},'HorizontalAlignment','center','FontSize',8); end
grid(ax1,'on'); ax1.GridAlpha=.15;
xlabel(ax1,'参数量 (log)'); ylabel(ax1,'强/极强档 RMSE (dB)'); title(ax1,'结构选择（one-SE 拐点）');

ax2=subplot(1,2,2);
hold(ax2,'on');
ax2.ColorOrder=[0.302 0.733 0.835;0.000 0.627 0.529;0.518 0.569 0.706;0.902 0.294 0.208];
plot(ax2,1:nL,rLv([1 2 3 5],:)','-o','LineWidth',1.2);
grid(ax2,'on'); ax2.GridAlpha=.15;
xticks(ax2,1:nL); xticklabels(ax2,levels);
ylabel(ax2,'test RMSE (dB)'); title(ax2,'分档：不同结构');
legend(ax2,{name{1},name{2},name{3},name{5}},'Location','northwest');
set([ax1 ax2],'Toolbar',[]);
exportgraphics(f,fullfile(outDir,'step6_ablation.png'),'Resolution',150);
disp('Step6 完成，进入 Step7。');
end

function layers=make_gru(W,L,H)
layers=[sequenceInputLayer(1,'MinLength',W)];
for l=1:L
  if l<L; om='sequence'; else; om='last'; end
  layers=[layers gruLayer(H,'OutputMode',om)]; %#ok<AGROW>
end
layers=[layers fullyConnectedLayer(1) regressionLayer];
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
