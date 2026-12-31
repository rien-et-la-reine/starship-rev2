# SPDX-License-Identifier: CC-BY-SA-4.0
# Room around the right-angle cable plug. KiCad's python: plug.py <half> [how far the plug sticks out of the jack, 11.3 mm unless given]
# turned jack: does a straight plug (10 mm thick, 25 mm long) clear everything at each position?  frame: u out from fold, w along it, z above the thumb tray's underside
import sys,json,numpy as np
import os
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);S0=sys.argv[1];from glb import load as lg;from stl import load as ls
M=S0+"/m/";G=json.load(open(M+"geo.json"));J=json.load(open(M+"joint.json"));Rm,tm,Rt,tt=[np.array(G[k]) for k in("Rm","tm","Rt","tt")];L,um,ut,d,nm,nt,ax=[np.array(J[k]) for k in("L","um","ut","d","nm","nt","axis")];sg=1 if np.cross(d,ut)@nt<0 else -1
def rot(P,a):a=np.radians(a)*sg;q=P-ax;return ax+q*np.cos(a)+np.cross(d,q)*np.sin(a)+np.outer(q@d,d)*(1-np.cos(a))
def dens(t,s=.9):
    n=np.clip(np.ceil(np.linalg.norm(t-np.roll(t,1,1),axis=2).max(1)/s),1,40).astype(int);o=[]
    for k in np.unique(n):
        i,j=np.meshgrid(range(k+1),range(k+1));q=i+j<=k;i,j=i[q]/k,j[q]/k;x=t[n==k];o.append((x[:,None,0]*(1-i-j)[None,:,None]+x[:,None,1]*i[None,:,None]+x[:,None,2]*j[None,:,None]).reshape(-1,3))
    return np.vstack(o)
names=set();TP=[]
def parts(g,R,t,near):
    o=[]
    for p,v,f,m in lg(f"{S0}/models/{g}_parts.glb"):
        c=tuple(round(x,3) for x in m.get("pbrMetallicRoughness",{}).get("baseColorFactor",[0]))[:3]
        if c==(.604,.621,.692):continue
        nm_="/".join(map(str,p)) if not isinstance(p,str) else p
        if g=="thumb":names.add(nm_[:60])
        w=(v@R.T+t)[f]
        if g=="thumb" and("J301" in nm_ or "J501" in nm_ or "TRRS" in nm_):continue
        w=w[np.linalg.norm(w.mean(1)-near,axis=1)<60]
        if len(w):o.append(dens(w))
    for k in("plinth",):
        for p,v,f,m in lg(f"{S0}/models/{g}_{k}.glb"):
            w=(v@R.T+t)[f];w=w[np.linalg.norm(w.mean(1)-near,axis=1)<60]
            if len(w):o.append(dens(w))
    return np.vstack(o)
OUT,GT=3.3,4.3;tip=L+ut*(5+OUT)+d*-20.6+nt*(GT+3+1.6+2.5)
tip=L+ut*(-5+OUT)+d*-26+nt*(GT+3+1.6+2.5)
A={"main parts":parts("main",Rm,tm,tip),"thumb parts":parts("thumb",Rt,tt,tip)}
for n in("main_pcb","main_tray","thumb_tray","thumb_pcb","screw","knob","leg","leg_flat","puck"):
    t=ls(M+n+".stl");t=t[np.linalg.norm(t.mean(1)-tip,axis=1)<90];A[n]=dens(t) if len(t) else np.zeros((0,3))
print("jack parts named:",[n for n in names if "J" in n or "TRRS" in n][:4])
zt=GT+3+1.6+2.5
OUTW=float(sys.argv[2]) if len(sys.argv)>2 else 11.3
boxes=[((.1-OUTW,.1),(-25.9,-16.9),(zt-4.5,zt+4.5)),((.1-OUTW,-.7),(-43.4,-20),(zt-4.5,zt+4.5))]
for fold in(0,J["pos"]["normal"]["fold"],180):
    r={}
    for n,P in A.items():
        if not len(P):continue
        Q=P if n.startswith("thumb") or n in("screw","knob") else rot(P,40-fold)   # everything into the thumb's own frame
        q=np.c_[(Q-L)@ut-0.0,(Q-L)@d,(Q-L)@nt];best=99
        for b in boxes:
            lo,hi=np.array(b).T;lo=lo+[0,0,0];e=np.maximum(np.maximum(lo-q,q-hi),0);best=min(best,float(np.linalg.norm(e,axis=1).min()))
        r[n]=round(best,1)
    print("fold",fold,"gap from the right-angle plug to:",{k:v for k,v in sorted(r.items(),key=lambda x:x[1])[:6]})
