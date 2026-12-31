# SPDX-License-Identifier: CC-BY-SA-4.0
# Do board parts poke into printed ones, as drawn? KiCad's python: fit.py <half> main_tray,thumb_tray m
# do any real components (switches, sockets, jack, switches) poke into the printed parts?
import sys,json,numpy as np
import os
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);from stl import load as ls;from glb import load as lg
S=sys.argv[1]+"/"+sys.argv[-1]+"/";G=json.load(open(S+"geo.json"))
def inside(tri,P):
    # vertical-ray parity, slightly tilted grid-free test
    D=np.array([.0123,.0077,1.]);c=np.zeros(len(P),int)
    a,b,e=tri[:,0],tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
    h=np.cross(D,e);det=(b*h).sum(1);ok=np.abs(det)>1e-12;a,b,e,h,det=a[ok],b[ok],e[ok],h[ok],det[ok]
    O=np.lexsort((P[:,1],np.floor(P[:,0]/8)));lo3,hi3=np.minimum(np.minimum(a,a+b),a+e),np.maximum(np.maximum(a,a+b),a+e)
    for i in range(0,len(P),200):
        ix=O[i:i+200];Q=P[ix];m=((lo3[:,0]<=Q[:,0].max()+1)&(hi3[:,0]>=Q[:,0].min()-1)&(lo3[:,1]<=Q[:,1].max()+1)&(hi3[:,1]>=Q[:,1].min()-1)&(hi3[:,2]>=Q[:,2].min()-1))
        if not m.any():continue
        s=Q[:,None]-a[m][None];dm=det[m];u=(s*h[m]).sum(2)/dm;q=np.cross(s,b[m][None]);v=(q@D)/dm;t=(q*e[m][None]).sum(2)/dm
        c[ix]=((u>=0)&(v>=0)&(u+v<=1)&(t>0)).sum(1)
    return c%2==1
T={n:ls(S+n+".stl") for n in sys.argv[2].split(",")}
from collections import Counter
for g,R,t in(("main","Rm","tm"),("thumb","Rt","tt")):
    for n,tri in T.items():
        lo,hi=tri.reshape(-1,3).min(0),tri.reshape(-1,3).max(0);C=Counter()
        for path,v,f,m in lg(sys.argv[1]+"/models/"+g+"_parts.glb"):
            w=np.unique(np.round(v@np.array(G[R]).T+G[t],2),axis=0);w=w[((w>lo)&(w<hi)).all(1)]
            # only points near the printed part's height range in the board frame
            z=(w-G[t])@np.array(G[R])[:,2];w=w[z<(2.2 if (g=="main")==(n!="thumb_tray") else 99)]
            if len(w):
                k=int(inside(tri,w).sum())
                if k:C[path[1]]+=k
        print(g,"parts inside",n,dict(C) or "none")
