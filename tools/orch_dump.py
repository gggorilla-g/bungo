import sys; sys.path.insert(0,'tools'); import orch as R, numpy as np, ctypes
fi=int(sys.argv[1]); W,H=540,960; t=fi/60; az,el,D,X=R.camera(t); real=ctypes.CDLL(sys.argv[2])
R.Q.lib_=lambda: real
print(R.base(t,az,el,D,X,W,H,False)[0].mean())
