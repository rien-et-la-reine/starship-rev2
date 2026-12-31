# SPDX-License-Identifier: CC-BY-SA-4.0
# both trays (locked at the typing angle), the circuit boards on their posts, standing on all five feet. Plates simplified to plain outlines, holes kept
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import fem;from fem import *
HERE=os.path.dirname(os.path.abspath(__file__));O="base/out/L/m/";J=json.load(open(O+"joint.json"));G=json.load(open(O+"geo.json"));K=json.load(open(HERE+"/places.json"))
ax,d,um,nm,ut,nt,L=[np.array(J[k]) for k in("axis","d","um","nm","ut","nt","L")];Rm,tm,Rt,tt=[np.array(G[k]) for k in("Rm","tm","Rt","tt")];tag,TK=sys.argv[1],float(sys.argv[2]);RIB=len(sys.argv)>3 and sys.argv[3]
turn=J["pos"]["normal"]["turn"]*(1 if np.cross(d,ut)@nt<0 else -1);V=lambda p:A.Vector(*map(float,p))
def frame(R,t):U,_,W=np.linalg.svd(R);Q=U@W;return A.Matrix(*[float(x) for x in(*Q[0],t[0],*Q[1],t[1],*Q[2],t[2],0,0,0,1)]),Q
MM,Qm=frame(Rm,tm);MT,Qt=frame(Rt,tt)
def rdp(p,tol):
    p=np.array(p,float);k=int(np.argmax(np.linalg.norm(p-p[0],axis=1)))
    def f(q):
        if len(q)<3:return [q[0]]
        u=q[-1]-q[0];n=np.linalg.norm(u);u=u/n;e=np.abs(u[0]*(q[:,1]-q[0,1])-u[1]*(q[:,0]-q[0,0]));i=int(e.argmax());return f(q[:i+1])+f(q[i:]) if e[i]>tol else [q[0]]
    return f(p[:k+1])+f(np.vstack([p[k:],p[:1]]))
def prism(P,z0,z1):return Part.Face(Part.makePolygon([A.Vector(*map(float,q),z0) for q in P]+[A.Vector(*map(float,P[0]),z0)])).extrude(A.Vector(0,0,z1-z0))
def outline(n,M): # the tray's own outline at mid thickness
    s=Part.read(O+n+".brep").transformed(M.inverse());w=s.slice(A.Vector(0,0,1),-5.6);w=max(w,key=lambda x:Part.Face(x).Area);return rdp([(v.x,v.y) for v in w.discretize(Deflection=.05)],.35)
zb=-4.3-TK;main=prism(outline("main_tray",MM),zb,zb+TK);x,y=G["puck"];PH=[(x+19.05*a,y+19.05*c) for a,c in((1,0),(-1,0),(0,1),(0,-1))]
cy=lambda x,y,z0,z1,r:Part.makeCylinder(r,z1-z0,A.Vector(float(x),float(y),float(z0)));main=main.cut(cy(x,y,zb-1,zb+TK-2.4,22.1)).cut(cy(x,y,zb-1,zb+9,3.5))
ho=[w for w in Part.read(O+"main_tray.brep").transformed(MM.inverse()).slice(A.Vector(0,0,1),-5.6) if 100<Part.Face(w).Area<400];assert len(ho)==2 # the openings for the stowed feet
for w in ho:main=main.cut(prism(rdp([(v.x,v.y) for v in w.discretize(Deflection=.05)],.1),zb-1,zb+9))
if RIB:
    for a in RIB.split(";"):q=[float(v) for v in a.split(",")];p0,p1=np.array(q[:2]),np.array(q[2:4]);e=(p1-p0)/np.linalg.norm(p1-p0);n=np.array([-e[1],e[0]])*q[4]/2;main=main.fuse(prism([p0-n,p1-n,p1+n,p0+n],zb+TK-.01,zb+TK+q[5]))
thumb=prism(outline("thumb_tray",MT),zb,zb+TK)
pcb=lambda P,z:prism(rdp(P,.3),0,1.6);mb=pcb(G["main"],0);tb=pcb(G["thumb"],0)
for q in PH:main=main.fuse(cy(*q,zb+1,.01,2.5))
for q in G["thumb_screws"]:thumb=thumb.fuse(cy(*q,zb+1,.01,3.0))
main=main.fuse(mb).transformed(MM);thumb=thumb.fuse(tb).transformed(MT);thumb.rotate(V(ax),V(d),turn)
rot=lambda p:(lambda q,a:ax+q*np.cos(a)+np.cross(d,q)*np.sin(a)+d*(q@d)*(1-np.cos(a)))(np.array(p)-ax,np.radians(turn));utr,ntr=rot(ax+ut)-ax,rot(ax+nt)-ax
bar=Part.makeCylinder(6.1,48,V(ax-d*25.7),V(d)).cut(Part.makeCylinder(2.2,60,V(ax-d*30),V(d)))
def web(u,n,w0,w1,h):p=[ax+n*(6.1-h)+d*w0,ax+u*13+n*(6.1-h)+d*w0,ax+u*13+n*6.1+d*w0,ax+n*6.1+d*w0];return Part.Face(Part.makePolygon([V(q) for q in p+p[:1]])).extrude(V(d*(w1-w0)))
s=main.fuse(thumb).fuse(web(um,nm,0,22.3,TK)).fuse(web(utr,ntr,-25.7,-.2,TK)).cut(Part.makeCylinder(6.0,48,V(ax-d*25.7),V(d))).fuse(bar).removeSplitter()
print(tag,"solids",len(s.Solids),"valid",s.isValid(),flush=True);s=max(s.Solids,key=lambda q:q.Volume)
M=mesh(s,"w_"+tag,5.5,1.2,0);ids,P,T=M;print(tag,"nodes",len(P),flush=True)
n=np.array(J["pos"]["normal"]["n"]);B=(P-tm)@Qm;Pt=np.array([0]);back=lambda p:(lambda q,a:ax+q*np.cos(a)+np.cross(d,q)*np.sin(a)+np.outer(q@d,d)*(1-np.cos(a)))(p-ax,np.radians(-turn));Bt=(back(P)-tt)@Qt
# circuit boards are stiffer: give their elements their own material
pos=np.zeros((ids.max()+1,3));pos[ids]=P;c=pos[T[:,1:5]].mean(1);cb,ct=(c-tm)@Qm,(back(c)-tt)@Qt;side=(c-ax)@um>0;fr=np.where(side,(cb[:,2]>0)&(cb[:,2]<1.6),(ct[:,2]>0)&(ct[:,2]<1.6))
sup=np.zeros(len(P),bool)
for q,r in(((44.09,-55.83),7.3),((44.09,-132.71),7.3),((148.7,-60.2),11.1)):sup|=(np.hypot(B[:,0]-q[0],B[:,1]-q[1])<r)&(abs(B[:,2]-zb)<.05)
q=(back(P)-L);sup2=np.zeros(len(P),bool)
for u,w in((33.7,-18.),(42.8,18.3)):sup2|=(np.hypot(q@ut-u,q@d-w)<7.0)&(abs(q@nt+TK-3)<.05)
print(tag,"foot nodes",sup.sum(),sup2.sum(),"board elements",fr.sum(),"of",len(fr),flush=True)
Q=np.stack([np.cross([0,1,0],n)/np.linalg.norm(np.cross([0,1,0],n)),np.cross(n,np.cross([0,1,0],n)/np.linalg.norm(np.cross([0,1,0],n))),n]) # turn the whole model so the desk is level
M=(ids,P@Q.T,T);S0=fem.solve
def cases():
    for k,F in(("S216",5.),("S201",5.),("S211",5.),("S208",5.),("S323",5.),("palm",50.)):
        if k=="S323":cc=K[k]["at"];l=(abs(Bt[:,:2]-cc)<7).all(1)&(abs(Bt[:,2]-1.6)<.05);dr=-ntr
        elif k=="palm":l=(np.hypot(B[:,0]-98.2,B[:,1]+87.4)<32)&(abs(B[:,2]-1.6)<.05);dr=-nm
        else:cc=K[k]["at"];l=(abs(B[:,:2]-cc)<7).all(1)&(abs(B[:,2]-1.6)<.05);dr=-nm
        yield k,F,l,dr
one=np.where(sup)[0][:1];pin=np.zeros(len(P),bool);pin[one]=True;pin2=np.zeros(len(P),bool);k_=np.where(sup)[0];pin2[k_[np.argmax(abs(B[k_,1]-B[one[0],1]))]]=True # two anchors at opposite ends, so the model can't drift or turn
import re
def solve2(name,loads): # same as solve, with two materials
    ids,P,T=M;f=open(f"{HERE}/{name}.inp","w");w=f.write;w("*NODE,NSET=NA\n"+"".join(f"{i},{p[0]:.6g},{p[1]:.6g},{p[2]:.6g}\n" for i,p in zip(ids,P)))
    for nme,k in(("EN",~fr),("EF",fr)):w(f"*ELEMENT,TYPE=C3D10,ELSET={nme}\n"+"".join(",".join(map(str,t))+"\n" for t in T[k]))
    for nme,mt in(("EN",NYLON),("EF",FR4)):w(f"*MATERIAL,NAME=M{nme}\n*ELASTIC\n{mt[0]},{mt[1]}\n*SOLID SECTION,ELSET={nme},MATERIAL=M{nme}\n")
    w("*BOUNDARY\n"+"".join(f"{i},3\n" for i in ids[sup|sup2])+"".join(f"{i},1\n{i},2\n" for i in ids[pin])+"".join(f"{i},1\n" for i in ids[pin2]))
    for _,F,l,dr in loads:
        k=ids[l];v=Q@dr*F/len(k);w("*STEP\n*STATIC\n*CLOAD,OP=NEW\n"+"".join(f"{i},{a+1},{v[a]:.8g}\n" for i in k for a in range(3))+"*NODE FILE\nU\n*EL FILE\nS\n*END STEP\n")
    f.close();r=subprocess.run([BIN+"/ccx.exe",name],cwd=HERE,capture_output=True,text=True,env=dict(os.environ,OMP_NUM_THREADS="4"));out=[];cur=None
    for l in open(f"{HERE}/{name}.frd"):
        if l.startswith(" -4"):
            k=l.split()[1]
            if k=="DISP":out.append((np.zeros((ids.max()+1,3)),np.zeros((ids.max()+1,6))));cur=(out[-1][0],3)
            elif k=="STRESS":cur=(out[-1][1],6)
            else:cur=None
        elif l.startswith(" -1") and cur:cur[0][int(l[3:13])]=[float(l[13+12*j:25+12*j]) for j in range(cur[1])]
        elif l.startswith(" -3"):cur=None
    if not out:raise SystemExit(r.stdout[-500:])
    return out
C=list(cases());R=solve2("ws_"+tag,C);ny=np.zeros(ids.max()+1,bool);ny[np.unique(T[~fr][:,1:5])]=True;brd=np.zeros(ids.max()+1,bool);brd[np.unique(T[fr][:,1:])]=True;use=(ny&~brd)[ids]&~sup&~sup2
for (k,F,l,dr),(U,Sg) in zip(C,R):
    s=Sg[ids];vm=np.sqrt(.5*((s[:,0]-s[:,1])**2+(s[:,1]-s[:,2])**2+(s[:,2]-s[:,0])**2)+3*(s[:,3:]**2).sum(1));print(f"{tag}: {k} {F:.0f} N -> sinks {(U[ids][l]@(Q@dr)).mean():.2f} mm, highest nylon stress {np.percentile(vm[use],99.95):.1f} MPa",flush=True)
