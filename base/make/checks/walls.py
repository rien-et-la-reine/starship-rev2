# SPDX-License-Identifier: CC-BY-SA-4.0
# Wall thickness of the printed parts. KiCad's python: walls.py <half>
import sys,json,numpy as np
import os
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);from stl import load
for n in("main_tray","thumb_tray","leg"):
    t=load(f"{sys.argv[1]}/m/{n}.stl");nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);A=np.linalg.norm(nn,axis=1)/2;k=A>1e-6;t,nn,A=t[k],nn[k]/(2*A[k][:,None]),A[k]
    rng=np.random.default_rng(1);i=rng.choice(len(t),4000,p=A/A.sum());i=np.r_[i,np.arange(len(t))[A>.05]];r=rng.random((len(i),2));f=r.sum(1)>1;r[f]=1-r[f]
    P=t[i,0]+(t[i,1]-t[i,0])*r[:,[0]]+(t[i,2]-t[i,0])*r[:,[1]];D=-nn[i];P=P+D*1e-3
    a,b,e=t[:,0],t[:,1]-t[:,0],t[:,2]-t[:,0];best=np.full(len(P),99.);nl=np.zeros(len(P))
    for j in range(0,len(P),150):
        p,d=P[j:j+150],D[j:j+150];m=((np.minimum(np.minimum(a,a+b),a+e)<p.max(0)+4)&(np.maximum(np.maximum(a,a+b),a+e)>p.min(0)-4)).all(1);aa,bb,ee,N=a[m],b[m],e[m],nn[m]
        h=np.cross(d[:,None],ee[None]);det=(bb[None]*h).sum(2);det[np.abs(det)<1e-12]=1e-12;s=p[:,None]-aa[None];u=(s*h).sum(2)/det;q=np.cross(s,bb[None]);v=(q*d[:,None]).sum(2)/det;T=(q*ee[None]).sum(2)/det
        T[(u<-1e-9)|(v<-1e-9)|(u+v>1+1e-9)|(T<1e-4)]=99;w=T.argmin(1);best[j:j+150]=T[np.arange(len(p)),w];nl[j:j+150]=(N[w]*d).sum(1)
    bad=(best<.95)&(nl>.8);Q=P[bad];print(n,"samples",len(P),"| thinner than 0.95 mm between facing walls:",bad.sum(),"| thinnest",best[nl>.8].min().round(2))
    if n=="main_tray" and len(Q):
        J=json.load(open(sys.argv[1]+"/m/joint.json"));L,um,nm,d=[np.array(J[k]) for k in("L","um","nm","d")];print("   exact (from fold, height, along):",[tuple(np.round([(p-L)@um,(p-L)@nm,(p-L)@d],2)) for p in Q],"thick",best[bad].round(2),"facing",[tuple(np.round([-x@um,-x@nm,-x@d],2)) for x in D[bad]])
    if len(Q):
        import json;G=json.load(open(sys.argv[1]+"/m/geo.json"));R,tt=("Rt","tt") if n=="thumb_tray" else ("Rm","tm");q=(Q-G[tt])@np.array(G[R]);c={}
        for x,th in zip(q,best[bad]):c.setdefault(tuple((x//6*6+3).astype(int)),[]).append(th)
        for kk,v in sorted(c.items(),key=lambda z:-len(z[1]))[:6]:print("    near",kk,len(v),"samples, down to",round(min(v),2))
