function B_equal_params()
% 实验 B：等参数量对比
% 在同一训练集上，把 GRU/LSTM/1D-CNN/MLP 都调到约 657 参数，同协议训练 5 个种子，
% 比较测试集 RMSE —— 回答"GRU 的优势是结构本身，还是只是参数多"。
C = v3_config();
D = load('D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step03_数据集\gru_dataset_phys.mat');
D = D.D;
mu_n = D.normMu; sd_n = D.normSd;
Xtr = D.train.X; ytr = D.train.y;
Xte = D.test.X;  yte = D.test.y;
Ntr = size(Xtr,1); Nte = size(Xte,1);

% 序列格式：numFeatures=1, seqLen=10
XtrS = arrayfun(@(i) Xtr(i,:), 1:Ntr, 'UniformOutput', false);   % 1x10: 1 特征 x 10 时步
XteS = arrayfun(@(i) Xte(i,:), 1:Nte, 'UniformOutput', false);

nSeed = 5; nEp = 100;
names = {'GRU','LSTM','1D-CNN','MLP'};
% 按层结构解析计算的参数量：GRU(2x8)+FC / LSTM(12)+FC / CNN(47@k=3)+flatten+FC / MLP(54)
parDesign = [657; 685; 656; 649];
res = zeros(numel(names), nSeed); par = zeros(numel(names),1);

opts = trainingOptions('adam', 'MaxEpochs', nEp, 'MiniBatchSize', 128, ...
    'InitialLearnRate', 0.01, 'LearnRateSchedule','piecewise', ...
    'LearnRateDropPeriod', 40, 'LearnRateDropFactor', 0.5, ...
    'Shuffle','every-epoch', 'Verbose', false, 'Plots','none');

for m = 1:numel(names)
  for s = 1:nSeed
    rng(1000*m + s);
    switch names{m}
      case 'GRU'
        layers = [sequenceInputLayer(1)
                  gruLayer(8,'OutputMode','last')
                  fullyConnectedLayer(8); reluLayer
                  gruLayer(8,'OutputMode','last')
                  fullyConnectedLayer(1)
                  regressionLayer];
        net = trainNetwork(XtrS, ytr, layers, opts);
        yp = predict(net, XteS, 'MiniBatchSize', 256);
      case 'LSTM'
        layers = [sequenceInputLayer(1)
                  lstmLayer(12,'OutputMode','last')
                  fullyConnectedLayer(1)
                  regressionLayer];
        net = trainNetwork(XtrS, ytr, layers, opts);
        yp = predict(net, XteS, 'MiniBatchSize', 256);
      case '1D-CNN'
        layers = [sequenceInputLayer(1)
                  convolution1dLayer(3, 131, 'Padding','same')
                  reluLayer
                  globalAveragePooling1dLayer
                  fullyConnectedLayer(1)
                  regressionLayer];
        net = trainNetwork(XtrS, ytr, layers, opts);
        yp = predict(net, XteS, 'MiniBatchSize', 256);
      case 'MLP'
        layers = [featureInputLayer(size(Xtr,2))
                  fullyConnectedLayer(54); reluLayer
                  fullyConnectedLayer(1)
                  regressionLayer];
        net = trainNetwork(Xtr, ytr, layers, opts);
        yp = predict(net, Xte, 'MiniBatchSize', 256);
    end
    par(m) = parDesign(m);
    res(m,s) = sqrt(mean((yp(:) - yte).^2)) * sd_n;   % 反归一化 -> dB
  end
  fprintf('%-8s 参数 %4d | RMSE(5 种子) %.3f ± %.3f dB\n', names{m}, par(m), mean(res(m,:)), std(res(m,:)));
end

T = table(string(names'), par, mean(res,2), std(res,0,2), ...
    'VariableNames',{'model','params','rmse_mean_dB','rmse_std_dB'});
disp(T);
writetable(T, fullfile(C.outTab,'B_equal_params.csv'));
save(fullfile(C.dataDir,'B_equal_params.mat'), 'res','par','names');
end




