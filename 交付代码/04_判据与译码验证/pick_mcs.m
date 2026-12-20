function [M, m, R] = pick_mcs(g, TV4)
M=0; m=0; R=0;
Ms=[4 16 64 256]; Rs=[1/2 2/3 3/4 4/5 5/6];
for a=1:numel(Ms)
  mm=log2(Ms(a));
  iu=find(abs(TV4.M-Ms(a))<1e-9 & abs(TV4.H-mm)<1e-9,1);
  if isempty(iu), continue; end
  mi=interp1(TV4.Sg,TV4.MI(iu,:),min(max(g,TV4.Sg(1)),TV4.Sg(end)),'linear','extrap');
  for b=1:numel(Rs)
    Rc=Rs(b)*mm;
    if mi+1e-9>=Rc && Rc>R, R=Rc; M=Ms(a); m=mm; end
  end
end
end
