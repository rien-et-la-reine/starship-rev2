# SPDX-License-Identifier: CC-BY-SA-4.0
# Real parts, keycaps and feet at a given fold minus 40. KiCad's python: swing.py <half> -40 17 140
# real parts, both keycap sets, through the whole swing
import sys,json,numpy as np
import os
HERE=os.path.dirname(os.path.abspath(__file__));__file__=HERE+"/fit.py";S0=sys.argv[1];src=open(HERE+"/fit.py").read();exec(src[:src.index("T={n:")].replace("sys.argv[-1]",'"m"'))
J=json.load(open(S0+"/m/joint.json"));ax,dv=np.array(J["axis"]),np.array(J["d"]);um,nm,ut,nt=[np.array(J[k]) for k in("um","nm","ut","nt")];sg=1 if np.cross(dv,ut)@nt<0 else -1
def pts(g,R,t):
    P=[v for p,v,f,m in lg(f"{S0}/models/{g}_parts.glb") if tuple(round(x,3) for x in m.get("pbrMetallicRoughness",{}).get("baseColorFactor",[0]))[:3]!=(.604,.621,.692)]
    for k in("flat","scooped","mixed"):P+=[v for p,v,f,m in lg(f"{S0}/models/{g}_{k}.glb")]
    return np.unique((np.vstack(P)@np.array(G[R]).T+G[t]).round(2),axis=0)
A,B=pts("main","Rm","tm"),pts("thumb","Rt","tt");T={n:ls(f"{S0}/m/{n}.stl") for n in("main_tray","main_pcb","puck","leg","feet","thumb_tray","thumb_pcb")}
def rot(P,a):
    a=np.radians(a)*sg;q=P-ax;return ax+q*np.cos(a)+np.cross(dv,q)*np.sin(a)+np.outer(q@dv,dv)*(1-np.cos(a))
def hit(tri,P):
    lo,hi=tri.reshape(-1,3).min(0),tri.reshape(-1,3).max(0);w=P[((P>lo)&(P<hi)).all(1)];return int(inside(tri,w).sum()) if len(w) else 0
foot=T["feet"].reshape(-1,3);tri=T["feet"];c=(tri.mean(1)-G["tm"])@np.array(G["Rm"]);isT=(c[:,0]>70)&(c[:,1]<-90);FT=tri[isT]
i_,j_=np.meshgrid(range(5),range(5));o=i_+j_<=4;i_,j_=i_[o]/4,j_[o]/4
FT=(FT[:,None,0]*(1-i_-j_)[None,:,None]+FT[:,None,1]*i_[None,:,None]+FT[:,None,2]*j_[None,:,None]).reshape(-1,3);FT=np.unique(FT.round(2),axis=0)
low=A[((A-G["tm"])@np.array(G["Rm"]))[:,2]<-.05]
for a in map(float,sys.argv[2:]):
    s=0 if any(abs(a-q)<.01 for q in(-40,J["pos"]["normal"]["turn"],140)) else -1.6;b=rot(B,a)+dv*s;inv=rot(A-dv*s,-a)
    print(f"{a:5.1f} deg: thumb parts in",{n:hit(T[n],b) for n in("main_tray","main_pcb","puck","leg")},"| rubber feet in",{n:hit(T[n],rot(FT,a)+dv*s) for n in("main_tray","main_pcb","puck","leg")},"nearest socket or pin",round(min(float(np.linalg.norm(low-p,axis=1).min()) for p in (rot(FT,a)+dv*s)[::25]),1),"| main parts in",{n:hit(T[n],inv) for n in("thumb_tray","thumb_pcb")},flush=True)
