# SPDX-License-Identifier: CC-BY-SA-4.0
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from fem import *
HERE=os.path.dirname(os.path.abspath(__file__));O="base/out/L/m/";J=json.load(open(O+"joint.json"));G=json.load(open(O+"geo.json"));K=json.load(open(HERE+"/places.json"))
ax,d,um,nm,ut,nt,L=[np.array(J[k]) for k in("axis","d","um","nm","ut","nt","L")];Rt,tt=np.array(G["Rt"]),np.array(G["tt"]);turn=1 if np.cross(d,um)@nm>0 else -1;V=lambda p:A.Vector(*map(float,p))
key=Rt@np.array([*K["S323"]["at"],0])+tt;Tq=np.cross(key-ax,-nt*10.)@d
def go(which,part,t0s,lo_w,hi_w,sgn): # a short slice of barrel with the teeth (main) or notches (thumb), held at its far end
    s=Part.read(O+part+".brep").common(Part.makeCylinder(6.12,hi_w-lo_w,V(ax+d*lo_w),V(d)));s=max(s.Solids,key=lambda q:q.Volume).removeSplitter();ids,P,T=M=mesh(s,which,.75,.3,16);q=P-ax;w=q@d;a=np.degrees(np.arctan2(q@nm,q@um));r=np.hypot(q@nm,q@um);dif=lambda x,y:(x-y+180)%360-180
    end=hi_w if which=="tm" else lo_w;hold=abs(w-end)<1e-3;s1=np.sign(Tq)*turn*sgn
    ix=np.full(ids.max()+1,-1);ix[ids]=np.arange(len(ids));E=ix[T[:,1:]]
    fc=np.concatenate([E[:,c] for c in([0,1,2,4,5,6],[0,1,3,4,8,7],[1,2,3,5,9,8],[0,2,3,6,9,7])]);op=np.concatenate([E[:,c] for c in(3,2,0,1)]);_,inv,cnt=np.unique(np.sort(fc[:,:3],1),axis=0,return_inverse=True,return_counts=True);b=cnt[inv.ravel()]==1;fc,op=fc[b],op[b]
    A0,B0,C0=P[fc[:,0]],P[fc[:,1]],P[fc[:,2]];N=np.cross(B0-A0,C0-A0);N*=-np.sign(((P[op]-A0)*N).sum(1))[:,None];ar=np.linalg.norm(N,axis=1)/2;N/=2*ar[:,None];ce=(A0+B0+C0)/3;cq=ce-ax;cw=cq@d;cr=np.linalg.norm(cq-np.outer(cw,d),axis=1);ca=np.degrees(np.arctan2(cq@nm,cq@um));tg=np.cross(d,cq);tg/=np.linalg.norm(tg,axis=1)[:,None]
    faces=[]
    for t0 in t0s: # sloped sides only: they lean 35 degrees, so their normal has both a sideways and an axial part
        z=(ca-t0+180)%360-180;side=(N*tg).sum(1);m=(cw<-.13)&(cw>-1.8)&(cr>2.9)&(abs(z)<15.3)&(abs(abs(side)-np.cos(np.radians(35)))<.12)&(abs(N@d)>.4);push=np.sign(Tq)*sgn # wanted twist direction on this part; pressure acts along -N
        faces.append(np.where(m&(-side*push>0))[0])
    def run(fs,share):
        f=np.zeros((len(P),3))
        for k in fs:
            pr=cr[k];t=(np.cross(cq[k],-N[k])@d)*ar[k]*pr;c=abs(Tq)*share/abs(t.sum());v=-N[k]*(ar[k]*pr*c/3)[:,None]
            for q_ in(3,4,5):np.add.at(f,fc[k,q_],v)
        L_=[(np.arange(len(P))==i,tuple(f[i])) for i in np.where(np.abs(f).any(1))[0]];U,vm,_=solve(which,M,NYLON,[(hold,"xyz")],L_);return vm,f
    print(which,"nodes",len(P),"loaded area mm2",[round(float(ar[k].sum()),1) for k in faces],flush=True);cor=np.zeros(len(P),bool);cor[np.unique(E[:,:4])]=True;zone=cor&(abs(w-end)>1.2)
    for n,ms,sh in(("both touching",faces,.5),("one touching",faces[:1],1.)):
        vm,f=run(ms,sh);i=np.where(zone)[0][vm[zone].argmax()];v=np.sort(vm[zone])[::-1];print(f"{'teeth on the main tray' if which=='tm' else 'notch walls on the thumb'}, {n}: peak {v[0]:.0f} MPa in a sharp corner (radius {r[i]:.1f}), {v[int(len(v)*.005)]:.0f} MPa over the hardest-worked 0.5%, {v[int(len(v)*.02)]:.0f} over 2% | check twist {(np.cross(q,f)@d).sum()/1000:.2f} N.m, bolt must hold {abs((f@d).sum()):.0f} N",flush=True)
if sys.argv[1]=="tm":go("tm","main_tray",(34.,214.),-1.7,5.,1)
else:go("tn","thumb_tray",(17.,197.),-6.,.3,-1)
print("twist",round(abs(Tq)/1000,2),"N.m")
