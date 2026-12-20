function v3_g02_robustness()
% V3_G02_ROBUSTNESS  【修正】换表稳健性图：用与正文同源的 sigma 重算两套熵表
%
%  问题：原 V3J14_TableRobustness 取自 V3_F03_overall.csv，那是 f03 用 step10 的 5 个网络
%  算的 sigma，与正文（f05，step4 同源 sigma）的闭环不同源：测得列 1.563/1.642 与正文
%  1.597/1.712 不一致。本脚本用同一批预测、同一 sigma，只切换熵表，重算并重绘。

C = v3_config();
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
G2 = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
outD = fullfile(C.v3Dir,'figs','journal');
if ~exist(fullfile(outD,'png'),'dir'), mkdir(fullfile(outD,'png')); end
if ~exist(fullfile(outD,'pdf'),'dir'), mkdir(fullfile(outD,'pdf')); end
set(groot,'defaultAxesFontName','Arial','defaultTextFontName','Arial', ...
  'defaultAxesFontSize',8,'defaultTextFontSize',8,'defaultLegendFontSize',7.5, ...
  'defaultAxesLineWidth',0.7,'defaultLineLineWidth',1.2,'defaultAxesBox','on', ...
  'defaultAxesTickDir','out','defaultAxesGridAlpha',0.12);

th = v3_th2();
muTe=S4.muTe; sigTe=S4.sigTe; trueTe=S4.trueTe; persTe=S4.persTe; lidTe=S4.lidTe;
r=C.rFEC; m=C.m; hMin=C.hMin0; hard=C.snrHard; margin=C.margin;

hach_meas  = @(s) min(max(interp1(G2.Sf,G2.hf, min(max(s,G2.Sf(1)),G2.Sf(end)),'linear','extrap'),0), m);
hach_proxy = @(s) min(C.eta0*log2(1+10.^(s/10)), m);

methods = {'Fixed','Persistence','GRU','GRU-BO','Genie'};
nM = numel(methods); gamma = zeros(numel(trueTe),nM);
gamma(:,1)=C.fixedSnr; gamma(:,2)=persTe-margin; gamma(:,3)=muTe-margin;
gamma(:,4)=muTe-margin-C.kDefault*sigTe; gamma(:,5)=trueTe;

res = zeros(nM,2);
for w=1:2
  if w==1, hach=hach_proxy; else, hach=hach_meas; end
  for im=1:nM
    nt = run_closure(gamma(:,im), trueTe, hach, r, m, hMin, hard);
    res(im,w) = mean(nt);
  end
end
T = table(methods', res(:,1), res(:,2), 100*(res(:,2)-res(:,1))./res(:,1), ...
  'VariableNames',{'method','net_proxy','net_meas','change_pct'});
disp(T);
writetable(T, fullfile(C.outTab,'V3J14_robustness_samesrc.csv'));

f = figure('Color','w','Position',[80 80 700 420]); ax=axes(f); hold(ax,'on');
b = bar(ax, res, 0.8, 'grouped');
b(1).FaceColor=th.sky; b(2).FaceColor=th.red; b(1).EdgeColor='none'; b(2).EdgeColor='none';
set(ax,'XTick',1:nM,'XTickLabel',{'Fixed','Persist.','GRU','GRU-BO','Genie'});
ylabel(ax,'Net throughput (bit/sym, 1080 frames)'); ylim(ax,[0 2.6]);
legend(ax,{sprintf('Shannon proxy (\\eta = %.2f)',C.eta0), ...
  sprintf('Measured table (\\eta = %.2f)',G2.etaM)},'Location','northeast','Box','off');
for i=1:nM
  for j=1:2
    x = i + (j-1.5)*0.8/2;
    text(ax,x,res(i,j)+0.03,sprintf('%.2f',res(i,j)),'HorizontalAlignment','center','FontSize',6.5);
  end
end
exportgraphics(f, fullfile(outD,'png','V3J14_TableRobustness.png'), 'Resolution',400);
exportgraphics(f, fullfile(outD,'pdf','V3J14_TableRobustness.pdf'), 'ContentType','vector');
fprintf('   [save] V3J14_TableRobustness (同源重算)\n');
close(f);
fprintf('===== V3_G02 完成 =====\n');
end

function net = run_closure(gamma, t, hach, r, m, hMin, hard)
net = zeros(size(t)); hP = min(m, hach(gamma));
for i=1:numel(t)
  if t(i)<hard, continue; end
  if hach(t(i))<hMin, continue; end
  if hach(gamma(i))<hMin, continue; end
  if hP(i)>hach(t(i)), continue; end
  net(i)=hP(i)*r;
end
end

function th = v3_th2()
th.sky=[0.624 0.827 0.902]; th.red=[0.910 0.545 0.498];
end
