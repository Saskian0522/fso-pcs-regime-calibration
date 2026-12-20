function step7_window_ablation()
% =========================================================================
% 【期刊仿真 物理金标准 · Step7】观察窗消融（OFDM-PCS）
% 固定结构 L1/H16，扫描 W∈{1,3,5,10,15,20}（每W从Step1序列重新开窗、训练），
% 报 test RMSE(总体+强/极强) mean±SE；选 RMSE 进入平台的最小 W（拐点）。
% 同时对比参数量：GRU 不随 W 增长（权重复用），MLP 随 W 线性增长。
% 产出：step7_window.csv、step7_window.png
% =========================================================================
clear; clc;
base   = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step01_物理信道';
outDir = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step07_窗口消融';
levels={'weak','moderate','strong','very_strong'};
H=8; L=2; nSeed=5; EPOCHS=100;   % 采用 Step6 选定的最优结构 L2-H8

%% ---------- 读 Step1、用 train 算归一化（同 Step3 口径） ----------
trSeq={}; teSeq={}; teLid={}; trainVals=[];
for li=1:4
  dd=dir(fullfile(base,sprintf('%s_imp*.mat',levels{li})));
  for j=1:numel(dd)
    S=load(fullfile(dd(j).folder,dd(j).name),'snrCoarse','split');
    c=S.snrCoarse(:)';
    if strcmp(S.split,'train')
      trainVals=[trainVals; c']; trSeq{end+1}=c;                       %#ok<AGROW>
    elseif strcmp(S.split,'test')
      teSeq{end+1}=c; teLid{end+1}=li;                                 %#ok<AGROW>
    end
  end
end
mu=mean(trainVals); sd=std(trainVals);
trSeq=cellfun(@(c)(c-mu)/sd,trSeq,'UniformOutput',false);
teSeq=cellfun(@(c)(c-mu)/sd,teSeq,'UniformOutput',false);

opts=trainingOptions('adam','MaxEpochs',EPOCHS,'MiniBatchSize',128, ...
  'Shuffle','every-epoch','Verbose',false,'Plots','none', ...
  'InitialLearnRate',0.01,'LearnRateSchedule','piecewise', ...
  'LearnRateDropFactor',0.5,'LearnRateDropPeriod',40);

Wset=[1 3 5 10 15 20]; nW=numel(Wset);
rAll=zeros(nW,nSeed); rHV=zeros(nW,nSeed); gruParams=0;
for wi=1:nW
  W=Wset(wi);
  [trXc,trY]=collect(trSeq,{},W,false);
  [teXc,teY,teL]=collect(teSeq,teLid,W,true);
  layers=[sequenceInputLayer(1,'MinLength',W) ...
          gruLayer(H,'OutputMode','sequence') ...
          gruLayer(H,'OutputMode','last') ...
          fullyConnectedLayer(1) regressionLayer];
  trueDb=teY*sd+mu;
  for s=1:nSeed
    fprintf('step7 W%d seed%d/%d ...\n',W,s,nSeed);
    rng(4400+100*wi+s);
    net=trainNetwork(trXc,trY,layers,opts);
    pN=predict(net,teXc)*sd+mu;
    rAll(wi,s)=sqrt(mean((trueDb-pN).^2));
    hv=(teL==3)|(teL==4);
    rHV(wi,s)=sqrt(mean((trueDb(hv)-pN(hv)).^2));
    if wi==1&&s==1
      gruParams=count_params(net);
    end
  end
end

allMean=mean(rAll,2); hvMean=mean(rHV,2);
mlpParams=arrayfun(@(W)W*H+2*H+1,Wset');   % MLP(单隐层H)理论参数=W*H+H + H+1
T=table(Wset',allMean,hvMean,repmat(gruParams,nW,1),mlpParams, ...
  'VariableNames',{'W','RMSE_all','RMSE_strongVery','GRU_params','MLP_params'});
disp(T);
% ---- 数据驱动选 W：one-SE（以强/极强为主）+ W5/W10 配对检验 ----
seAll=std(rAll,0,2)/sqrt(nSeed); seHV=std(rHV,0,2)/sqrt(nSeed);
[~,kOpt]=min(hvMean);
kRec=kOpt;
for k=kOpt-1:-1:1
  if hvMean(k)<=hvMean(kOpt)+seHV(kOpt); kRec=k; else break; end
end
k5=find(Wset==5); k10=find(Wset==10); k15=find(Wset==15);
[~,pT]=ttest(rHV(k5,:),rHV(k10,:));
try; pW=signrank(rHV(k5,:),rHV(k10,:)); catch pW=NaN; end
fprintf('W5: all=%.4f/HV=%.4f；W10: all=%.4f/HV=%.4f；W15: all=%.4f/HV=%.4f。\n', ...
  allMean(k5),hvMean(k5),allMean(k10),hvMean(k10),allMean(k15),hvMean(k15));
fprintf('W5 vs W10（HV）配对 ttest p=%.4f，Wilcoxon p=%.4f；one-SE 推荐 W=%d。\n',pT,pW,Wset(kRec));
if pT<.05
  fprintf('W10 显著更优 -> 取 W=10（GRU 参数不随 W 增；W15 起平台、W20 回升）。\n');
else
  fprintf('W10 优势不显著 -> 取更简约、冷启动更短的 W=5。\n');
end

if ~exist(outDir,'dir'); mkdir(outDir); end
writetable(T,fullfile(outDir,'step7_window.csv'));
save(fullfile(outDir,'step7_window.mat'),'Wset','rAll','rHV','seAll','seHV');

%% ---------- 图 ----------
f=figure('Color','w','Position',[100 100 1200 480]);
ax1=subplot(1,2,1);
plot(ax1,Wset,allMean,'-o','Color',[0.235 0.329 0.533],'MarkerFaceColor',[0.235 0.329 0.533]); hold(ax1);
plot(ax1,Wset,hvMean,'-s','Color',[0.902 0.294 0.208],'MarkerFaceColor',[0.902 0.294 0.208]);
xline(ax1,5,'--','W=5','Color',[0.000 0.627 0.529]);
grid(ax1,'on'); ax1.GridAlpha=.15;
xlabel(ax1,'观察窗 W（帧）'); ylabel(ax1,'test RMSE (dB)'); title(ax1,'精度随窗口变化（选拐点）');
legend(ax1,{'总体','强/极强'},'Location','northeast');

ax2=subplot(1,2,2);
plot(ax2,Wset,repmat(gruParams,nW,1),'-^','Color',[0.902 0.294 0.208],'MarkerFaceColor',[0.902 0.294 0.208]); hold(ax2);
plot(ax2,Wset,mlpParams,'-s','Color',[0.494 0.380 0.282],'MarkerFaceColor',[0.494 0.380 0.282]);
grid(ax2,'on'); ax2.GridAlpha=.15;
xlabel(ax2,'观察窗 W（帧）'); ylabel(ax2,'参数量'); title(ax2,'复杂度：GRU 不随 W 增长，MLP 线性增长');
legend(ax2,{'GRU','MLP'},'Location','northwest');
set([ax1 ax2],'Toolbar',[]);
exportgraphics(f,fullfile(outDir,'step7_window.png'),'Resolution',150);
disp('Step7 完成，进入 Step8。');
end

function [Xc,y,lid]=collect(seqC,lidC,W,hasLid)
Xc={}; y=[]; lid=[];
for j=1:numel(seqC)
  c=seqC{j}; n=numel(c);
  for t=W+1:n
    Xc{end+1,1}=c(t-W:t-1);   %#ok<AGROW>
    y(end+1,1)=c(t);           %#ok<AGROW>
    if hasLid; lid(end+1,1)=lidC{j}; end %#ok<AGROW>
  end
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
