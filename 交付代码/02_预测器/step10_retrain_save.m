function step10_retrain_save()
% 按 step10 协议重训四类网络（各 5 种子），保存逐帧预测供闭环分析
% 输出：step10_preds_final.mat（trueDb, predMean, Pall, params, lat, names, testLid, testImp）
%        step10_final.csv
% 2026-11-27

dsDir = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step03_数据集';
outDir = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\data';
S = load(fullfile(dsDir,'gru_dataset_phys.mat')); D = S.D;
mu = D.normMu; sd = D.normSd;
trueDb = D.test.y*sd + mu; n = numel(trueDb);

nSeed = 5;
opts = trainingOptions('adam','MaxEpochs',100,'MiniBatchSize',128, ...
  'Shuffle','every-epoch','Verbose',false,'Plots','none', ...
  'InitialLearnRate',0.01,'LearnRateSchedule','piecewise', ...
  'LearnRateDropFactor',0.5,'LearnRateDropPeriod',40);

names = {'GRU','LSTM','1D-CNN','MLP'}; nM = numel(names);
Pall = zeros(n,nM,nSeed); params = zeros(nM,1); lat = zeros(nM,1);

for m = 1:nM
  nm = names{m};
  isFeat = strcmp(nm,'MLP');
  layers = make_net(nm, D.W);
  for s = 1:nSeed
    fprintf('%s seed %d/%d ...\n', nm, s, nSeed); t0 = tic;
    rng(5500 + 100*m + s);
    if isFeat
      net = trainNetwork(D.train.X, D.train.y, layers, opts);
      Pall(:,m,s) = predict(net, D.test.X)*sd + mu;
    else
      net = trainNetwork(D.train.Xcell, D.train.y, layers, opts);
      Pall(:,m,s) = predict(net, D.test.Xcell)*sd + mu;
    end
    if s == 1
      params(m) = count_params(net);
      if isFeat, lat(m) = timeit(@() predict(net, D.test.X(1,:)))*1000;
      else,      lat(m) = timeit(@() predict(net, {D.test.Xcell{1}}))*1000; end
    end
    fprintf('   %.1f s\n', toc(t0));
  end
end

predMean = mean(Pall,3);
rmseV = zeros(nM,1);
for m = 1:nM
  rmseV(m) = mean(sqrt(mean((trueDb - squeeze(Pall(:,m,:))).^2, 1)));
end
T = table(string(names)', params, rmseV, lat, ...
  'VariableNames', {'Method','Params','RMSE_dB','latency_ms'});
disp(T);
writetable(T, fullfile(outDir,'step10_final.csv'));

testLid = D.test.lid; testImp = D.test.imp;
save(fullfile(outDir,'step10_preds_final.mat'), ...
  'trueDb','predMean','Pall','params','lat','names','testLid','testImp','-v7');
fprintf('已保存 step10_preds_final.mat\n');
end

function layers = make_net(nm, W)
switch nm
  case 'GRU'
    layers = [sequenceInputLayer(1,'MinLength',W) ...
              gruLayer(8,'OutputMode','sequence') ...
              gruLayer(8,'OutputMode','last') ...
              fullyConnectedLayer(1) regressionLayer];
  case 'LSTM'
    layers = [sequenceInputLayer(1,'MinLength',W) ...
              lstmLayer(8,'OutputMode','sequence') ...
              lstmLayer(8,'OutputMode','last') ...
              fullyConnectedLayer(1) regressionLayer];
  case '1D-CNN'
    layers = [sequenceInputLayer(1,'MinLength',W) ...
              convolution1dLayer(3,16,'Padding','same') reluLayer ...
              globalAveragePooling1dLayer fullyConnectedLayer(1) regressionLayer];
  case 'MLP'
    layers = [featureInputLayer(W) fullyConnectedLayer(16) reluLayer ...
              fullyConnectedLayer(1) regressionLayer];
end
end

function nP = count_params(net)
nP = 0;
for i = 1:numel(net.Layers)
  L = net.Layers(i);
  for fn = {'Weights','Bias','InputWeights','RecurrentWeights'}
    if isprop(L, fn{1}), nP = nP + numel(L.(fn{1})); end
  end
end
end
