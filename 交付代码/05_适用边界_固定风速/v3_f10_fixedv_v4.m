function v3_f10_fixedv_v4()
% V3_F10_FIXEDV_V4  表 5：固定风速（v = 0.5 m/s）两套帧率在 V4 口径 + 30 dB 下的闭环
%
%   与主实验同一套判定（v4_closure），只换数据集：
%     60 Hz : 修改V3\11月25日\固定风速\step03|step04
%     240 Hz: 修改V3\11月25日\固定风速\240Hz\step03|step04
%   标称同样 +15 dB（C.snrShiftDB），从而与主表可比。
%
%   输出：tables_V4/V3_F10_fixedv_v4.csv
%   2026-11-24

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
sh  = C.snrShiftDB;
ev = getenv('PAPER_SHIFT'); if ~isempty(ev), sh = str2double(ev); end   % 由外部指定标称平移

base = fullfile(C.root,'修改V3','11月25日','固定风速');
scen = { struct('name','v=0.5 m/s, 60 Hz',  'dir',base,               'Tf',1/60,  'tag','fv60'), ...
         struct('name','v=0.5 m/s, 240 Hz', 'dir',fullfile(base,'240Hz'),'Tf',1/240,'tag','fv240') };
methods = {'Fixed','Persistence','GRU','GRU-BO','Genie'};

rows = {};
for s = 1:numel(scen)
  S = load(fullfile(scen{s}.dir,'step03_数据集','gru_dataset_phys.mat')); D = S.D;
  P = load(fullfile(scen{s}.dir,'step04_训练GRU','step4_gru_pred.mat'));
  mu0 = D.normMu; sd0 = D.normSd; W = D.W; n = numel(D.test.y);
  lid = D.test.lid; imp = D.test.imp;

  % 逐种子预测 -> mu, sigma（与主实验同口径）
  if isfield(P,'nets')
    nets = P.nets;
  else   % 240 Hz 版本把种子存在 seed*.mat
    dd = dir(fullfile(scen{s}.dir,'step04_训练GRU','seed*.mat'));
    nets = cell(numel(dd),1);
    for q = 1:numel(dd)
      Sq = load(fullfile(dd(q).folder, dd(q).name));
      if isfield(Sq,'net'), nets{q} = Sq.net; else, fq=fieldnames(Sq); nets{q}=Sq.(fq{1}); end
    end
  end
  pp = zeros(n, numel(nets));
  for k = 1:numel(nets)
    pp(:,k) = predict(nets{k}, D.test.Xcell)*sd0 + mu0;
  end
  muP = mean(pp,2); sig = std(pp,0,2);
  trueDb = D.test.y*sd0 + mu0;
  persDb = D.test.X(:,W)*sd0 + mu0;

  % 标称 +15 dB（sigma 不变）
  muP = muP + sh; trueDb = trueDb + sh; persDb = persDb + sh;

  g = [repmat(C.fixedSnr + sh, n, 1), persDb - C.margin, muP - C.margin, ...
       muP - C.margin - C.kDefault*sig, trueDb];

  net = zeros(n,5); ho=net; fl=net; un=net; vi=net;
  for j = 1:5
    [net(:,j),ho(:,j),fl(:,j),un(:,j),vi(:,j)] = ...
        v4_closure(g(:,j), trueDb, TV4, C.snrHard);
  end

  % 相干时间：逐实现的帧域一阶自相关 -> tau = -1/ln(rho1)
  lv = {'weak','moderate','strong','very_strong'};
  for L = 1:4
    sel = (lid==L);
    rho1 = nan; 
    us = unique(imp(sel));
    rr = [];
    for u = us.'
      x = trueDb(sel & imp==u); x = x - mean(x);
      if numel(x)>2 && std(x)>0
        rr(end+1) = corr(x(1:end-1), x(2:end));
      end
    end
    if ~isempty(rr), rho1 = mean(rr); end
    tauF = -1/log(max(min(rho1,0.999),1e-3));
    rows(end+1,:) = {scen{s}.name, lv{L}, rho1, tauF, 1/tauF ...   % T_frame/tau_c = 1/tauF(帧)
        , mean(net(sel,3)), mean(net(sel,4)), mean(net(sel,2)), mean(net(sel,1)), mean(net(sel,5))}; %#ok<AGROW>
  end
  rows(end+1,:) = {scen{s}.name, 'overall', NaN, NaN, NaN, ...
      mean(net(:,3)), mean(net(:,4)), mean(net(:,2)), mean(net(:,1)), mean(net(:,5))}; %#ok<AGROW>

  fprintf('\n[%s] 帧 %d\n', scen{s}.name, n);
  fprintf('  点预测 %.4f | 退避 %.4f | Persistence %.4f | Fixed %.4f | Genie %.4f\n', ...
      mean(net(:,3)), mean(net(:,4)), mean(net(:,2)), mean(net(:,1)), mean(net(:,5)));
  fprintf('  退避/点预测 = %.2f%%  报废率: 点预测 %.1f%% -> 退避 %.1f%%\n', ...
      100*(mean(net(:,4))/mean(net(:,3))-1), 100*mean(vi(:,3)), 100*mean(vi(:,4)));
end

% ---- 第三行：主实验（慢衰落，60 Hz）用同一估计器，保证表 5 可比 ----
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
muM = S4.muTe + sh; trM = S4.trueTe + sh; peM = S4.persTe + sh; sgM = S4.sigTe;
liM = S4.lidTe; imM = S4.impTe;
gM = [repmat(C.fixedSnr+sh, numel(trM), 1), peM-C.margin, muM-C.margin, ...
      muM-C.margin-C.kDefault*sgM, trM];
netM = zeros(numel(trM),5); hoM=netM; flM=netM; unM=netM; viM=netM;
for j=1:5
  [netM(:,j),hoM(:,j),flM(:,j),unM(:,j),viM(:,j)] = v4_closure(gM(:,j), trM, TV4, C.snrHard);
end
lv = {'weak','moderate','strong','very_strong'};
for L=1:4
  sL = (liM==L); rr=[];
  for u = unique(imM(sL)).'
    x = trM(sL & imM==u); x = x - mean(x);
    if numel(x)>2 && std(x)>0, rr(end+1) = corr(x(1:end-1), x(2:end)); end
  end
  rho1 = mean(rr); tauF = -1/log(max(min(rho1,0.999),1e-3));
  rows(size(rows,1)+1,:) = {'slow fading (main), 60 Hz', lv{L}, rho1, tauF, 1/tauF, ...
      mean(netM(sL,3)), mean(netM(sL,4)), mean(netM(sL,2)), mean(netM(sL,1)), mean(netM(sL,5))};
end
rows(size(rows,1)+1,:) = {'slow fading (main), 60 Hz','overall',NaN,NaN,NaN, ...
    mean(netM(:,3)), mean(netM(:,4)), mean(netM(:,2)), mean(netM(:,1)), mean(netM(:,5))};

T = cell2table(rows,'VariableNames',{'scenario','level','rho1','tau_frames', ...
    'Tf_over_tauc','GRU_point','GRU_BO','Persistence','Fixed','Genie'});
writetable(T, fullfile(C.outTabV4,'V3_F10_fixedv_v4.csv'));
disp(T);
fprintf('\n已写出: %s\n', fullfile(C.outTabV4,'V3_F10_fixedv_v4.csv'));
end
