import sys; sys.path.insert(0,'/home/claude/bungo/tools'); import theone4 as Q, numpy as np, math, functools
from multiprocessing import Pool
import json
def one(t):
    W,H=54,96; az,el,D,X=Q.camera(t); col,dep,E,F,R,U=Q.base(t,az,el,D,X,W,H); d=dep*D/4; c=(Q.bpos(t+Q.C0)-X)*4/D; v=c-E; z=v@F; x,y=int(W/2+v@R/z*3.2*W),int(H/2-v@U/z*3.2*W); vis=0<=x<W and 0<=y<H and d[y,x]>np.linalg.norm(v)*D/4-.35
    return t,float(d.min()),float((d<D*.45).mean()),vis
if __name__=="__main__":
    a,b=float(sys.argv[1]),float(sys.argv[2])
    if len(sys.argv)>3:
        N=json.loads(sys.argv[3]); Q.CK[:]=[k for k in Q.CK if not 5.7<k[0]<24.3]+[tuple(k) for k in N]; Q.CK.sort()
    with Pool(2) as p: r=p.map(one,np.arange(a,b,.1))
    print("最も近い",sorted((round(x[1],2),round(x[0],1)) for x in r)[:8]); print("ふさぐ割合",sorted(((round(x[2],2),round(x[0],1)) for x in r))[::-1][:10],"平均",round(np.mean([x[2] for x in r]),3)); print("玉が見える",round(np.mean([x[3] for x in r]),2),''.join("o" if x[3] else "." for x in r))
