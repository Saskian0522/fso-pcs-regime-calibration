function v3_g01_journal_figs_v4()
% V3_G01_JOURNAL_FIGS  【统一配色】按整合版 journal_theme.m 规范，用最终数据重画全部图
%
%  配色来源：整合版/03_期刊统一绘图代码/journal_theme.m（柔红/柔蓝/柔青/柔绿/柔紫/柔天蓝/柔橙/柔品红）
%  字体：Arial 8 pt，刻度朝外，网格 alpha 0.12，线宽 1.2
%  数值：全部来自 V3 最终口径（实测可达熵表 + 同源 sigma + 验证集标定）
%
%  产出：figs/journal/png|pdf/V3J_*.png，以及 tables/V3J_*.csv

C = v3_config();
th = v3_th();
outD = fullfile(C.root,'修改V3','figs_V4','journal');   % 隔离输出
if ~exist(fullfile(outD,'png'),'dir'), mkdir(fullfile(outD,'png')); end
if ~exist(fullfile(outD,'pdf'),'dir'), mkdir(fullfile(outD,'pdf')); end
set(groot,'defaultAxesFontName','Arial','defaultTextFontName','Arial', ...
  'defaultAxesFontSize',8,'defaultTextFontSize',8,'defaultLegendFontSize',7.5, ...
  'defaultAxesLineWidth',0.7,'defaultLineLineWidth',1.2,'defaultAxesBox','on', ...
  'defaultAxesTickDir','out','defaultAxesGridAlpha',0.12);
fprintf('\n===== V3_G01 期刊配色重绘 =====\n');

S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
G2 = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
G5 = load(fullfile(C.dataDir,'v3_f05_final_v4.mat'));   % V4 闭环结果

muTe=S4.muTe; sigTe=S4.sigTe; trueTe=S4.trueTe; lidTe=S4.lidTe; impTe=S4.impTe; persTe=S4.persTe;
tp=G5.tp; ho=G5.TP_ho; po=G5.TP_po; uv=G5.TP_uv; vl=G5.TP_vl;
methods=G5.methods; kL=G5.kL; tpK=G5.tpK; vlK=G5.vlK; cmp=G5.cmp; lag=G5.lag;
lvlKey = {'weak','moderate','strong','very strong'};
levCol = th.lvl;

%% ---------- J01 闭环净吞吐（值标注，仿 Fig01_NetThroughput）----------
f = figure('Color','w','Position',[80 80 610 290]); ax = axes(f); hold(ax,'on');
b = bar(ax, tp, 0.86, 'grouped');
pol = [th.green; th.sky; th.red; th.orange; th.dark];
for i=1:5, b(i).FaceColor=pol(i,:); b(i).EdgeColor='none'; end
set(ax,'XTick',1:4,'XTickLabel',lvlKey);
ylim(ax,[0 7.8]);   % V4+30dB 下最高 6.667，原 4.4 会截断
xlabel(ax,'Turbulence level'); ylabel(ax,'Net throughput (bits / complex symbol)');
leg = {'Fixed','Persistence+PCS','GRU+PCS','GRU-BO+PCS (k=3)','Genie+PCS (UB)'};
legend(ax,leg,'Location','northeast','Box','off');
% 数值标注
nc = size(tp,2);
for i=1:4
  for j=1:nc
    x = i + (j-(nc+1)/2)*0.86/nc;
    text(ax, x, tp(i,j)+0.06, sprintf('%.2f',tp(i,j)), 'HorizontalAlignment','center','FontSize',6.5);
  end
end
v3_jsave(f,C,outD,'V3J01_NetThroughput'); close(f);

%% ---------- J02 帧去向 100% 堆叠（strong 档）----------
f = figure('Color','w','Position',[80 80 600 270]); ax = axes(f); hold(ax,'on');
succ3 = 100 - (ho(3,:) + po(3,:) + uv(3,:) + vl(3,:));   % 1x5 行向量，避免转置退化
fate = [succ3(:), ho(3,:)', po(3,:)', uv(3,:)', vl(3,:)'];
assert(all(sum(fate,2) < 100.01) && all(sum(fate,2) > 99.99), '帧去向列和必须为 100');
bb = bar(ax, fate, 0.72, 'stacked'); set(bb,'EdgeColor','none');
for i=1:5, bb(i).FaceColor = th.fate(i,:); end
set(ax,'XTick',1:5,'XTickLabel',{'Fixed','Persist.','GRU','GRU-BO','Genie'});
ylabel(ax,'Frame share (%)'); ylim(ax,[0 100]);
legend(ax,{'Success','Hard outage','PCS floor','Withheld','Frame waste'}, ...
  'Location','eastoutside','Box','off');
% 段内标注
for j=1:5
  acc = 0;
  for s=1:5
    v = fate(j,s);
    if v > 6
      text(ax, j, acc+v/2, sprintf('%.0f',v), 'HorizontalAlignment','center','FontSize',6.5,'Color','w');
    end
    acc = acc+v;
  end
end
v3_jsave(f,C,outD,'V3J02_FrameFate'); close(f);

%% ---------- J03 强基线 RMSE ----------
Ta = readtable(fullfile(C.fBase11,'step11_arkf.csv'));
meth = {'KF(1st)','Linear-AR','AR-KF','GRU'};
[~,ia] = ismember({'KF(1st)','Linear-AR','AR-KF','GRU'}, string(Ta.Method));
rv = Ta.RMSE_dB(ia);
f = figure('Color','w','Position',[80 80 370 250]); ax = axes(f); hold(ax,'on');
bb = bar(ax, 1:4, rv, 0.62); set(bb,'EdgeColor','none');
cols = [th.sky; th.blue; th.teal; th.red];
for i=1:4, bb.FaceColor='flat'; bb.CData(i,:)=cols(i,:); end
set(ax,'XTick',1:4,'XTickLabel',meth); xlim(ax,[0.4 4.6]); ylim(ax,[0 3.1]);
ylabel(ax,'Test RMSE (dB)');
for i=1:4, text(ax,i,rv(i)+0.05,sprintf('%.2f',rv(i)),'HorizontalAlignment','center','FontSize',7); end
v3_jsave(f,C,outD,'V3J03_Baselines'); close(f);
writetable(table(meth',rv,'VariableNames',{'method','RMSE_dB'}), fullfile(C.outTab,'V3J03_baselines.csv'));

%% ---------- J04 结构消融：参数-精度 ----------
A1 = readtable(fullfile(C.resDir,'step06_结构消融','step6_ablation.csv'));
A2 = readtable(fullfile(C.resDir,'step06_结构消融_extra','step6b_extra.csv'));
cfgs = [string(A1.config); string(A2.config)];
pars = [A1.params; A2.params];
rms  = [A1.RMSE_all; A2.testRMSE_all];
f = figure('Color','w','Position',[80 80 450 300]); ax = axes(f); hold(ax,'on');
drms = rms - min(rms); scatter(ax, pars, drms, 46, th.blue, 'filled','MarkerFaceAlpha',0.85);
iSel = find(ismember(cfgs,"L2-H8"));
plot(ax, pars(iSel), drms(iSel), 'p','MarkerSize',14,'MarkerFaceColor',th.red,'MarkerEdgeColor','none');
for i=1:numel(cfgs)
  text(ax, pars(i)*1.12, drms(i)+0.0015, cfgs(i), 'FontSize',6.5);
end
set(ax,'XScale','log'); xlim(ax,[60 6e5]); xlabel(ax,'Trainable parameters'); ylabel(ax,'\Delta RMSE to the best config (dB)');
legend(ax,{'GRU (L×H)','Selected L2-H8'},'Location','southwest','Box','off');
v3_jsave(f,C,outD,'V3J04_ArchAblation'); close(f);
writetable(table(cfgs,pars,rms,'VariableNames',{'config','params','RMSE_dB'}), ...
  fullfile(C.outTab,'V3J04_arch_ablation.csv'));

%% ---------- J05 窗长消融 ----------
W7 = load(C.fWin);
f = figure('Color','w','Position',[80 80 380 260]); ax = axes(f); hold(ax,'on');
errorbar(ax, W7.Wset, W7.allMean, W7.allSE, '-o','Color',th.red,'LineWidth',1.4, ...
  'MarkerSize',4.5,'MarkerFaceColor',th.red,'CapSize',4);
xlabel(ax,'Input window length W (frames)'); ylabel(ax,'Test RMSE (dB)');
xlim(ax,[0 21]);
for i=1:numel(W7.Wset)
  text(ax, W7.Wset(i), W7.allMean(i)+0.012, sprintf('%.2f',W7.allMean(i)), 'FontSize',6.5,'HorizontalAlignment','center');
end
v3_jsave(f,C,outD,'V3J05_WindowAblation'); close(f);

%% ---------- J06 同族网络（精度-算力-时延）----------
L = readtable(fullfile(C.outTab,'V3_F06_latency_cpu.csv'));
nm = cellstr(string(L.Method));
f = figure('Color','w','Position',[80 80 430 300]); ax = axes(f); hold(ax,'on');
for i=1:4
  scatter(ax, L.MAC_per_frame(i), L.RMSE_dB_1seed(i), 90+14*L.latA_timeit_median_ms(i), ...
    th.net(i,:), 'filled','MarkerFaceAlpha',0.85);
  text(ax, L.MAC_per_frame(i)*1.08, L.RMSE_dB_1seed(i)+0.008, nm{i}, 'FontSize',7);
end
set(ax,'XScale','log'); xlabel(ax,'MAC operations per frame'); ylabel(ax,'Test RMSE (dB)');
v3_jsave(f,C,outD,'V3J06_NetworkFamily'); close(f);

%% ---------- J07 预测散点 ----------
f = figure('Color','w','Position',[80 80 430 360]); ax = axes(f); hold(ax,'on');
for Lv=1:4
  s = lidTe==Lv;
  scatter(ax, trueTe(s), muTe(s), 8, levCol(Lv,:), 'filled','MarkerFaceAlpha',0.42,'MarkerEdgeAlpha',0.1);
end
lim=[-13 6]; plot(ax,lim,lim,'--','Color',th.dark,'LineWidth',0.9);
r2 = 1-sum((muTe-trueTe).^2)/sum((trueTe-mean(trueTe)).^2);
text(ax,lim(1)+0.6,lim(2)-1.4,sprintf('RMSE %.2f dB\nMAE %.2f dB\nR^2 %.2f', ...
  sqrt(mean((muTe-trueTe).^2)),mean(abs(muTe-trueTe)),r2),'FontSize',7.5);
xlim(ax,lim); ylim(ax,lim); axis(ax,'square');
xlabel(ax,'True effective SNR (dB)'); ylabel(ax,'GRU one-step prediction (dB)');
legend(ax,lvlKey,'Location','southeast','Box','off');
v3_jsave(f,C,outD,'V3J07_PredScatter'); close(f);

%% ---------- J08 sigma 校准 ----------
errTe = muTe-trueTe;
[rP,~]=corr(sigTe,abs(errTe),'Type','Pearson'); [rS,~]=corr(sigTe,abs(errTe),'Type','Spearman');
f = figure('Color','w','Position',[80 80 610 240]);
ax1=subplot(1,2,1); hold(ax1,'on');
for Lv=1:4
  s=lidTe==Lv; scatter(ax1,sigTe(s),abs(errTe(s)),8,levCol(Lv,:),'filled','MarkerFaceAlpha',0.4);
end
ed = unique(quantile(sigTe,0:0.1:1)); bc=0.5*(ed(1:end-1)+ed(2:end)); bm=zeros(size(bc));
for i=1:numel(bc), s=sigTe>=ed(i)&sigTe<ed(i+1); if any(s), bm(i)=mean(abs(errTe(s))); end, end
plot(ax1,bc,bm,'-o','Color',th.dark,'LineWidth',1.4,'MarkerSize',4,'MarkerFaceColor','w');
xlabel(ax1,'Ensemble spread \sigma_t (dB)'); ylabel(ax1,'|one-step error| (dB)');
title(ax1,sprintf('(a) Pearson %.2f / Spearman %.2f',rP,rS));
ax2=subplot(1,2,2); hold(ax2,'on');
ks=1:0.2:5; cv=zeros(size(ks));
for i=1:numel(ks), cv(i)=mean(abs(errTe)<=ks(i)*sigTe); end
plot(ax2,ks,100*cv,'-','Color',th.teal,'LineWidth',1.8);
plot(ax2,ks,100*(1-2*normcdf(-ks)),'--','Color',th.dark,'LineWidth',1.0);
xline(ax2,3,':','Color',th.dred,'LineWidth',1.2);
xlabel(ax2,'k'); ylabel(ax2,'Coverage P(|e|\leq k\sigma) (%)'); ylim(ax2,[40 101]);
title(ax2,'(b) Coverage / calibration');
legend(ax2,{'Empirical','Gaussian ideal','k = 3'},'Location','southeast','Box','off');
v3_jsave(f,C,outD,'V3J08_SigmaCalib'); close(f);

%% ---------- J09 实测可达熵表 vs 香农近似 ----------
f = figure('Color','w','Position',[80 80 530 300]); ax=axes(f); hold(ax,'on');
plot(ax,G2.Sf,min(C.eta0*log2(1+10.^(G2.Sf/10)),C.m),'--','Color',th.dark,'LineWidth',1.2);
plot(ax,G2.Sf,G2.hf,'-','Color',th.red,'LineWidth',2.0);
xlim(ax,[-6 26]); ylim(ax,[0 8.4]);
xlabel(ax,'Effective SNR \gamma (dB)'); ylabel(ax,'Achievable entropy (bit/complex symbol)');
legend(ax,{sprintf('Shannon proxy %.2f log_2(1+\\gamma)',C.eta0), ...
  sprintf('Measured MI envelope (\\eta = %.2f)',G2.etaM)},'Location','southeast','Box','off');
v3_jsave(f,C,outD,'V3J09_EntropyTable'); close(f);

%% ---------- J10 熵地板（附录）----------
f = figure('Color','w','Position',[80 80 550 280]); ax=axes(f); hold(ax,'on');
s2=-6:0.05:8;
plot(ax,s2,min(C.eta0*log2(1+10.^(s2/10)),C.m),'--','Color',th.dark,'LineWidth',1.2);
plot(ax,s2,min(max(interp1(G2.Sf,G2.hf,s2,'linear','extrap'),0),C.m),'-','Color',th.red,'LineWidth',1.8);
yline(ax,C.rFEC*C.hMin0,':','Color',th.thresh,'LineWidth',1.2);
xline(ax,G2.snrMin_v2,'--','Color',th.blue,'LineWidth',1.1);
xline(ax,G2.snrMin_v3,'-.','Color',th.dred,'LineWidth',1.3);
xlim(ax,[-6 8]); ylim(ax,[0 3.2]);
xlabel(ax,'Effective SNR \gamma (dB)'); ylabel(ax,'Achievable entropy (bit/symbol)');
legend(ax,{'Shannon proxy','Measured table','r\cdot h_{min} = 0.42', ...
  sprintf('proxy floor %.2f dB',G2.snrMin_v2),sprintf('measured floor %.2f dB',G2.snrMin_v3)}, ...
  'Location','southeast','Box','off');
v3_jsave(f,C,outD,'V3J10_EntropyFloor'); close(f);

%% ---------- J11 k 扫描 ----------
f = figure('Color','w','Position',[80 80 600 240]);
ax1=subplot(1,2,1); hold(ax1,'on');
for Lv=1:4, plot(ax1,kL,tpK(Lv,:),'-o','Color',levCol(Lv,:),'MarkerFaceColor',levCol(Lv,:),'MarkerSize',3.5); end
xline(ax1,3,'--','Color',th.dark,'LineWidth',1.0);
xlabel(ax1,'Back-off coefficient k'); ylabel(ax1,'Net throughput (bit/sym)');
legend(ax1,lvlKey,'Location','northeast','Box','off'); title(ax1,'(a) Throughput vs k');
ax2=subplot(1,2,2); hold(ax2,'on');
for Lv=1:4, plot(ax2,kL,vlK(Lv,:),'-s','Color',levCol(Lv,:),'MarkerFaceColor',levCol(Lv,:),'MarkerSize',3.5); end
xline(ax2,3,'--','Color',th.dark,'LineWidth',1.0);
xlabel(ax2,'Back-off coefficient k'); ylabel(ax2,'Frame-waste rate (%)'); title(ax2,'(b) Frame waste vs k');
v3_jsave(f,C,outD,'V3J11_kSweep'); close(f);

%% ---------- J12 一帧延迟代价 ----------
f = figure('Color','w','Position',[80 80 450 270]); ax=axes(f); hold(ax,'on');
X = [lag.Persistence_lag1 lag.GRU_onestep lag.Genie]';
b = bar(ax, X', 0.8, 'grouped');
b(1).FaceColor=th.sky; b(2).FaceColor=th.red; b(3).FaceColor=th.dark;
set(ax,'XTick',1:4,'XTickLabel',lvlKey);
ylabel(ax,'Net throughput (bit/sym)'); ylim(ax,[0 4.4]);
legend(ax,{'Decision on last frame (1-frame lag)','One-step GRU','Genie'},'Location','northeast','Box','off');
for i=1:4
  for j=1:3
    x = i + (j-2)*0.8/3;
    text(ax,x,X(j,i)+0.06,sprintf('%.2f',X(j,i)),'HorizontalAlignment','center','FontSize',6.5);
  end
end
v3_jsave(f,C,outD,'V3J12_LagCost'); close(f);

%% ---------- J13 等失败率对照 ----------
f = figure('Color','w','Position',[80 80 470 250]); ax=axes(f); hold(ax,'on');
g = cmp(:,6);
b = bar(ax, 1:4, g, 0.55); set(b,'EdgeColor','none');
b.FaceColor='flat';
for i=1:4
  if g(i)>=0, b.CData(i,:)=th.green; else, b.CData(i,:)=th.dred; end
end
yline(ax,0,'-','Color',th.dark,'LineWidth',0.8);
set(ax,'XTick',1:4,'XTickLabel',lvlKey); ylabel(ax,'Throughput gain vs tuned constant margin (%)');
for i=1:4, text(ax,i,g(i)+sign(g(i))*2,sprintf('%+.1f',g(i)),'HorizontalAlignment','center','FontSize',7); end
ylim(ax,[-15 45]);
v3_jsave(f,C,outD,'V3J13_MatchedFailure'); close(f);

%% ---------- J14 换表稳健性 ----------
T3 = readtable(fullfile(C.outTab,'V3_F03_overall.csv'));
f = figure('Color','w','Position',[80 80 480 280]); ax=axes(f); hold(ax,'on');
Y = [T3.net_rate_proxy T3.net_rate_meas];
b = bar(ax, Y, 0.8, 'grouped');
b(1).FaceColor=th.sky; b(2).FaceColor=th.red;
set(ax,'XTick',1:5,'XTickLabel',{'Fixed','Persist.','GRU','GRU-BO','Genie'});
ylabel(ax,'Net throughput (bit/sym, 1080 frames)'); ylim(ax,[0 2.6]);
legend(ax,{sprintf('Shannon proxy (\\eta=%.2f)',C.eta0), ...
  sprintf('Measured table (\\eta=%.2f)',G2.etaM)},'Location','northeast','Box','off');
v3_jsave(f,C,outD,'V3J14_TableRobustness'); close(f);

%% ---------- J15 波形（四档）----------
f = figure('Color','w','Position',[80 80 600 430]);
r0s = {'20','5','2','1'};
for Lv=1:4
  ax=subplot(4,1,Lv); hold(ax,'on');
  ids=unique(impTe(lidTe==Lv)); bId=ids(1); bSd=-inf;
  for ii=1:numel(ids)
    s=(lidTe==Lv)&(impTe==ids(ii)); if sum(s)<10, continue; end
    if std(trueTe(s))>bSd, bSd=std(trueTe(s)); bId=ids(ii); end
  end
  idx=find((lidTe==Lv)&(impTe==bId)); x=1:numel(idx);
  plot(ax,x,trueTe(idx),'-','Color',th.dark,'LineWidth',1.2);
  plot(ax,x,persTe(idx),':','Color',th.blue,'LineWidth',1.1);
  plot(ax,x,muTe(idx),'-','Color',th.red,'LineWidth',1.1);
  ylabel(ax,'SNR (dB)');
  title(ax,sprintf('%s (r_0 = %s mm)  RMSE %.2f dB', lvlKey{Lv}, r0s{Lv}, ...
    sqrt(mean((muTe(idx)-trueTe(idx)).^2))));
  if Lv==1, legend(ax,{'True','Last frame','GRU one-step'},'Location','southwest','Box','off'); end
  if Lv<4, set(ax,'XTickLabel',[]); else, xlabel(ax,'Frame index within one realization'); end
end
v3_jsave(f,C,outD,'V3J15_Waveform'); close(f);

%% ---------- J16 时延（三口径）----------
f = figure('Color','w','Position',[80 80 560 290]); ax=axes(f); hold(ax,'on');
x=1:4; w=0.26;
medT=L.latA_timeit_median_ms; q25=L.latA_q25; q75=L.latA_q75;
b1=bar(ax,x-w,medT,w); b1.FaceColor=th.blue; b1.EdgeColor='none';
b2=bar(ax,x,L.latB_loop_per_frame_ms,w); b2.FaceColor=th.orange; b2.EdgeColor='none';
b3=bar(ax,x+w,L.latC_batch_per_frame_ms,w); b3.FaceColor=th.teal; b3.EdgeColor='none';
errorbar(ax,x-w,medT,medT-q25,q75-medT,'k','LineStyle','none','CapSize',4,'LineWidth',0.7);
yline(ax,16.67,'--','Color',th.dred,'LineWidth',1.3);
text(ax,0.62,20,'60 Hz frame budget = 16.67 ms','Color',th.dred,'FontSize',7);
set(ax,'YScale','log','XTick',x,'XTickLabel',{'GRU','LSTM','1D-CNN','MLP'}); ylim(ax,[1e-2 45]);
ylabel(ax,'Inference latency per frame (ms, log)');
legend(ax,{'A: timeit single frame','B: real-time loop','C: batch amortised'}, ...
  'Location','northwest','Box','off');
v3_jsave(f,C,outD,'V3J16_Latency'); close(f);

fprintf('\n===== V3_G01 完成：16 张期刊配色图 =====\n');
end

%% ================= 辅助函数 =================
function th = v3_th()
th.red    = [0.910 0.545 0.498];
th.blue   = [0.561 0.651 0.769];
th.teal   = [0.494 0.753 0.690];
th.green  = [0.612 0.796 0.604];
th.purple = [0.690 0.631 0.800];
th.sky    = [0.624 0.827 0.902];
th.orange = [0.949 0.745 0.518];
th.magenta= [0.851 0.655 0.765];
th.dred   = [0.788 0.400 0.388];
th.dark   = [0.23 0.23 0.23];
th.thresh = [0.357 0.608 0.467];
th.net    = [th.red; th.blue; th.teal; th.purple];
th.lvl    = [th.sky; th.teal; th.orange; th.red];
th.fate   = [0.561 0.788 0.655; 0.663 0.580 0.769; 0.961 0.839 0.588; ...
             0.576 0.714 0.867; 0.886 0.541 0.525];
end

function v3_jsave(f, C, outD, name)
exportgraphics(f, fullfile(outD,'png',[name '.png']), 'Resolution',400);
exportgraphics(f, fullfile(outD,'pdf',[name '.pdf']), 'ContentType','vector');
fprintf('   [save] %s\n', name);
end



