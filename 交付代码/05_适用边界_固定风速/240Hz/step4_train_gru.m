function step4_train_gru()
% =========================================================================
% 【期刊仿真 物理金标准 · Step4】训练基准 GRU（OFDM-PCS）
% 用 Step3 数据集训练轻量 GRU（最终结构 L=2 / H=8，由 Step6 消融确定；首次跑可先用基准，Step6 后回本步重跑）。
% 训练 nSeed 个不同初始化网络并集成预测，报告 test 总体/分档 RMSE、MAE。
% 产出：step4_gru_pred.mat（nets、predDb、trueDb、lid）、step4_gru_summary.csv
% =========================================================================
clear; clc; close all;
dsDir  = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\240Hz\step03_数据集';
outDir = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\240Hz\step04_训练GRU';
S = load(fullfile(dsDir,'gru_dataset_phys.mat')); D = S.D;
W = D.W; mu = D.normMu; sd = D.normSd;

%% ---------------- 超参数（最终结构，由 Step6 消融确定为 L2-H8） ----------------
L = 2;                  % GRU 层数
H = 8;                  % 每层隐藏单元
nSeed = 5;              % 初始化种子数（集成）
EPOCHS = 100;
BATCH = 128;
LR = 0.01;
opts = trainingOptions('adam','MaxEpochs',EPOCHS,'MiniBatchSize',BATCH, ...
  'Shuffle','every-epoch','Verbose',false,'Plots','none', ...
  'InitialLearnRate',LR,'LearnRateSchedule','piecewise', ...
  'LearnRateDropFactor',0.5,'LearnRateDropPeriod',40);

layers = [ sequenceInputLayer(1,'MinLength',W)
           gruLayer(H,'OutputMode','sequence')
           gruLayer(H,'OutputMode','last')
           fullyConnectedLayer(1)
           regressionLayer ];

%% ---------------- 训练 nSeed 个网络 ----------------
nets = cell(nSeed,1);
for s = 1:nSeed
  fprintf('step4 training GRU %d/%d ...\n',s,nSeed);
  rng(20261100+s);
  nets{s} = trainNetwork(D.train.Xcell,D.train.y,layers,opts);
end

%% ---------------- test 集成预测（归一化 -> 还原 dB） ----------------
nt = numel(D.test.y);
yp = zeros(nt,nSeed);
for s = 1:nSeed
  yp(:,s) = predict(nets{s},D.test.Xcell);
end
pred = mean(yp,2);
predDb = pred*sd + mu;
trueDb = D.test.y*sd + mu;
lid = D.test.lid;

%% ---------------- 指标：总体 + 分档 ----------------
[rmseAll,maeAll] = metr(trueDb,predDb);
nL = numel(D.levels); rL = zeros(nL,2);
for li = 1:nL
  sel = D.test.lid==li;
  [rL(li,1),rL(li,2)] = metr(trueDb(sel),predDb(sel));
end
T = table(string(D.levels)',rL(:,1),rL(:,2), ...
  'VariableNames',{'level','RMSE_dB','MAE_dB'});
disp(T);
fprintf('总体(GRU H=%d): RMSE=%.4f dB, MAE=%.4f dB\n',H,rmseAll,maeAll);

if ~exist(outDir,'dir'); mkdir(outDir); end
writetable(T,fullfile(outDir,'step4_gru_summary.csv'));
save(fullfile(outDir,'step4_gru_pred.mat'), ...
  'nets','predDb','trueDb','lid','H','nSeed','EPOCHS','BATCH','LR','rmseAll','maeAll');
disp('Step4 完成，进入 Step5。');
end

function [r,m] = metr(t,p)
r = sqrt(mean((t-p).^2));
m = mean(abs(t-p));
end


