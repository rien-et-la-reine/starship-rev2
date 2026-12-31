# SPDX-License-Identifier: CC-BY-SA-4.0
# Places the thumb board: how far it sits out from the fold, and the pose everything is drawn in.
# KiCad's python: position.py <start folder> <output folder>/L/m
import sys,json,numpy as np
src,dst=sys.argv[1:3];G=json.load(open(dst+"/geo0.json"));J=json.load(open(src+"/joint.json"));L,ut,d,nm,nt=[np.array(J[k]) for k in("L","ut","d","nm","nt")]
Rm,tm,Rt,tt=[np.array(G[k]) for k in("Rm","tm","Rt","tt")];OUT,UP,FOLD,TENT=3.3,0.0,40.,11.098   # the pose everything is drawn in, not the typing angle: this tent at a 40 degree fold puts the thumb feet where a 57 degree fold gives 15 degrees
def Rd(k,a):c,s=np.cos(a),np.sin(a);K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);return np.eye(3)+s*K+(1-c)*K@K
sg=1 if np.cross(d,ut)@nt<0 else -1;Q=Rd(d,sg*np.radians(FOLD-J["fold"]));Rt2=Q@Rt;tt2=L+Q@(tt-L+ut*OUT+nt*UP)
assert abs(np.degrees(np.arccos((Q@nt)@nm))-FOLD)<1e-3
t0=np.arctan2(nm[0],nm[2]);W=Rd(np.array([0,1.,0]),np.sign(t0)*np.radians(TENT)-t0);c=Rm@np.array([45,-94,-7.3])+tm;n2=W@nm
print("tent",np.degrees(np.arccos(n2[2])).round(3));mv=lambda R,t:((W@R).tolist(),(W@(t-c)+c).tolist())
G["Rm"],G["tm"]=mv(Rm,tm);G["Rt"],G["tt"]=mv(Rt2,tt2);G["GT"]=4.3+UP;G["Lref"]=(W@(L-c)+c).tolist();json.dump(G,open(dst+"/geo.json","w"))
