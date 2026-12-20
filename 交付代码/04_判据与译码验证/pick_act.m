function [M,H,R,ok] = pick_act(g, TV4, r)
M=0; H=0; R=0; ok=false;
for step = 0:12
  gg = g - 0.5*step;
  [Mv, Hv, Rv, okv] = v4_pick(gg, TV4);
  if ~okv, continue; end
  mm = log2(Mv);
  if Hv <= r*mm + 1e-6 && Hv >= mm*(r-1) + 2 - 1e-6
    M=Mv; H=Hv; R=Rv; ok=true; return
  end
end
end
