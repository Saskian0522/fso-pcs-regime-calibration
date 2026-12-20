function step4b_inc()
% 增量训练：每个种子训练完立即落盘，可中断续跑
dsDir  = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\240Hz\step03_数据集';
outDir = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\240Hz\step04_训练GRU';
if ~exist(outDir,'dir'); mkdir(outDir); end
S = load(fullfile(dsDir,'gru_dataset_phys.mat')); D = S.D;
W = D.W; mu = D.normMu; sd = D.normSd;

L = 2; H = 8; nSeed = 5; EPOCHS = 100; BATCH = 128; LR = 0.01;
opts = trainingOptions('adam','MaxEpochs',EPOCHS,'MiniBatchSize',BATCH, ...
  'Shuffle','every-epoch','Verbose',false,'Plots','none', ...
  'InitialLearnRate',LR,'LearnRateSchedule','piecewise', ...
  'LearnRateDropFactor',0.5,'LearnRateDropPeriod',40);
layers = [ sequenceInputLayer(1,'MinLength',W)
           gruLayer(H,'OutputMode','sequence')
           gruLayer(H,'OutputMode','last')
           fullyConnectedLayer(1)
           regressionLayer ];

for s = 1:nSeed
  f = fullfile(outDir, sprintf('seed%d.mat', s));
  if exist(f,'file')
    fprintf('[skip] seed %d 已存在\n', s);
    continue;
  end
  t0 = tic;
  fprintf('[train] seed %d/%d ...\n', s, nSeed); drawnow;
  rng(20261100+s);
  net = trainNetwork(D.train.Xcell, D.train.y, layers, opts);
  p   = predict(net, D.test.Xcell);
  save(f, 'net', 'p', 's');
  fprintf('[done ] seed %d 用时 %.1f s\n', s, toc(t0)); drawnow;
end

% ---- 聚合 ----
yp = zeros(numel(D.test.y), nSeed);
for s = 1:nSeed
  S2 = load(fullfile(outDir, sprintf('seed%d.mat', s)));
  yp(:,s) = S2.p;
end
pred = mean(yp,2);
predDb = pred*sd + mu;
trueDb = D.test.y*sd + mu;
lid = D.test.lid;

metr = @(t,p) sqrt(mean((t-p).^2));
rmseAll = metr(trueDb,predDb);
nL = numel(D.levels); rL = zeros(nL,2);
for li = 1:nL
  sel = D.test.lid==li;
  rL(li,1) = metr(trueDb(sel),predDb(sel));
  rL(li,2) = mean(abs(trueDb(sel)-predDb(sel)));
end
T = table(string(D.levels)', rL(:,1), rL(:,2), ...
  'VariableNames',{'level','RMSE_dB','MAE_dB'});
disp(T);
fprintf('总体: RMSE=%.4f dB\n', rmseAll);
writetable(T, fullfile(outDir,'step4_gru_summary.csv'));
save(fullfile(outDir,'step4_gru_pred.mat'), ...
  'predDb','trueDb','lid','H','nSeed','EPOCHS','BATCH','LR','rmseAll');
disp('all done');
end
