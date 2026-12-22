# 玉が入ったら次の玉が同じ拍で落ちてくる版：穴の位置（＝着地点の一部）を選ぶ
import math, numpy as np, itertools
NB,CYC=10,18.0; DX=93.6; N=[12+i for i in range(NB)]
def land(ROT,z0,sh):
    P=[]
    for i in range(NB):
        x=(i-4.5)*DX+sh
        for k in range(N[i]+1):
            t=k*CYC/N[i]; a=-2*math.pi*ROT*(t-CYC)/CYC; c,s=math.cos(a),math.sin(a)
            P.append((t,i,N[i]-k,x*c-z0*s,x*s+z0*c))
    return np.array(P)
def solve(ROT,z0,sh,RH,gap,seed=0):
    P=land(ROT,z0,sh); XY=P[:,3:]; D=np.hypot(*(XY[:,None]-XY[None]).transpose(2,0,1)); n=len(P)
    fin=[a for a in range(n) if P[a,2]==0]; sel=[]
    def ok(a):
        if any(D[a,b]<gap for b in sel): return False
        return not any(b!=a and D[a,b]<RH+2 for b in range(n))      # ほかの着地がこの穴にかからない
    for a in fin:
        if not ok(a): return None
        sel.append(a)
    rng=np.random.default_rng(seed)
    order=sorted((a for a in range(n) if P[a,2]>0 and P[a,0]>1.5),key=lambda a:-P[a,0]+rng.uniform(0,4))
    for a in order:
        if ok(a): sel.append(a)
    return P,sel
if __name__=="__main__":
    best=[]
    for ROT in np.arange(1.25,6.01,.125):
        for z0 in (0,60,120,180,240):
            for sh in (-DX/4,0,DX/4):
                r=solve(ROT,z0,sh,23,50)
                if r is None: continue
                P,s=r; t=np.sort(P[s,0]); h=np.histogram(t,bins=[0,3,6,9,12,15,17.99,18.1])[0]
                best.append((len(s),ROT,z0,round(sh),h.tolist(),round(np.hypot(P[:,3],P[:,4]).max())))
    best.sort(key=lambda b:-b[0]); print(len(best))
    for b in best[:16]: print(b)
