function fixedv_rmse()
% 固定风速（v=0.5 m/s）数据集的逐档可预测性分析
% 与现设定（v = r0/tauy，0.50→0.059）对照：同一 GRU 结构、同一划分方式
OUT = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日';
DIR = fullfile(OUT, 'fixed_v');
LEVELS = {'weak','moderate','strong','very_strong'};

W = 10;                     % 窗口
mu_n = 0; sd_n = 1;         % 先占位，稍后由训练集统计

Xtr = []; Ytr = []; Ltr = [];
Xva = []; Yva = []; Lva = [];
Xte = []; Yte = []; Lte = [];
stats = zeros(4,6);         % mean std absd rho1 tauF

for L = 1:4
  all = [];
  for imp = 1:25
    f = fullfile(DIR, sprintf('%s_imp%02d.mat', LEVELS{L}, imp));
    if ~exist(f,'file'), continue; end
    S = load(f);
    s = S.snrCoarse(:);
    all = [all; s];                       %#ok<AGROW>
    sp = lower(string(S.split));
    % 构造窗口
    for k = 1:numel(s)-W
      x = s(k:k+W-1)'; y = s(k+W);
      switch sp
        case "train", Xtr=[Xtr;x]; Ytr=[Ytr;y]; Ltr=[Ltr;L]; %#ok<AGROW>
        case "val",   Xva=[Xva;x]; Yva=[Yva;y]; Lva=[Lva;L]; %#ok<AGROW>
        otherwise,    Xte=[Xte;x]; Yte=[Yte;y]; Lte=[Lte;L]; %#ok<AGROW>
      end
    end
  end
  % 每档统计（用全部实现）
  dum = reshape(all(1:64*25), 64, 25);
  xs = dum(1:end-1,:); xs = xs(:);
  ys = dum(2:end,:);   ys = ys(:);
  a = xs-mean(xs); b = ys-mean(ys);
  r1 = sum(a.*b)/sqrt(sum(a.^2)*sum(b.^2));
  stats(L,:) = [mean(dum(:)) std(dum(:)) mean(abs(diff(dum(:)))) r1 -1/log(max(r1,1e-6)) 0];
end

mu_n = mean(Xtr(:)); sd_n = std(Xtr(:));
Xtr = (Xtr-mu_n)/sd_n; Xva = (Xva-mu_n)/sd_n; Xte = (Xte-mu_n)/sd_n;

% ---- AR(1) 基线：在训练集上拟合，逐档评估 ----
b1 = polyfit(Xtr(:,end), Ytr, 1);
errAR = (Yte - polyval(b1, Xte(:,end)));

% ---- GRU（与正稿同结构） ----
XtrS = arrayfun(@(i) Xtr(i,:), 1:size(Xtr,1), 'UniformOutput', false);
XteS = arrayfun(@(i) Xte(i,:), 1:size(Xte,1), 'UniformOutput', false);
layers = [sequenceInputLayer(1)
          gruLayer(8,'OutputMode','last')
          fullyConnectedLayer(8); reluLayer
          gruLayer(8,'OutputMode','last')
          fullyConnectedLayer(1)
          regressionLayer];
opts = trainingOptions('adam','MaxEpochs',100,'MiniBatchSize',128, ...
    'InitialLearnRate',0.01,'LearnRateSchedule','piecewise','LearnRateDropPeriod',40, ...
    'LearnRateDropFactor',0.5,'Shuffle','every-epoch','Verbose',false,'Plots','none');
rng(20261125);
net = trainNetwork(XtrS, Ytr, layers, opts);
p = predict(net, XteS, 'MiniBatchSize', 256);

% ---- 输出 ----
fid = fopen(fullfile(OUT,'fixedv_stats.csv'),'w');
fprintf(fid,'level,mean_dB,std_dB,absd_dB,rho1,tau_c_frames,RMSE_AR1,RMSE_GRU,n_test\n');
for L = 1:4
  m = (Lte == L);
  rAR = sqrt(mean(errAR(m).^2));
  rGR = sqrt(mean((p(m)-Yte(m)).^2));
  fprintf(fid,'L%d,%.2f,%.2f,%.2f,%.3f,%.2f,%.3f,%.3f,%d\n', ...
     L, stats(L,1), stats(L,2), stats(L,3), stats(L,4), stats(L,5), rAR, rGR, sum(m));
end
fclose(fid);
save(fullfile(OUT,'fixedv_state.mat'),'stats','p','Yte','Lte','mu_n','sd_n');
disp('fixedv done');
end

