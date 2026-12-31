# SPDX-License-Identifier: CC-BY-SA-4.0
# Draws every part of one half, and the stand-ins the checks use. Stops if a part is broken, loose or too close to the puck.
# FreeCAD's python: parts.py <output folder>/L m <folded gap> <typing fold>
import os,sys,json,math,time
sys.path+=["C:/Program Files/FreeCAD 1.0/bin","C:/Program Files/FreeCAD 1.0/lib"]
import FreeCAD as A,Part,MeshPart,numpy as np
S0=sys.argv[1];OUT=S0+"/"+sys.argv[2];GF=float(sys.argv[3]) if len(sys.argv)>3 else 8.0
G=json.load(open(OUT+"/geo.json"));V=lambda *a:A.Vector(*[float(x) for x in a]);t0=time.time()
# ---- sizes
GT=G.get('GT',4.3);T,GAP,BT=4.5,4.3,1.6           # tray, space under the board, board. A thicker tray grows downwards: take twice as much off the folded gap in build.ps1, so the hinge stays put
H_=GF/2;R=T+H_;RC=.5           # hinge line below the trays; barrel flush with both tray tops; running clearance
# room for MJF nylon, where small holes tend to come out tight: pocket widths across the flats, and the hinge bolt's hole.
# Each pocket stays well under its nut's corner-to-corner width (8.1, 6.35 and 4.6 mm), so the nut still can't turn
M4_NUT,M4_HEAD,M3_NUT,M2_NUT,BORE=7.5,7.4,5.95,4.4,4.6
REV=.5                         # trays stand this far proud of the boards all round
W0,W1,FG,SL,KL=-25.9,22.3,.25,1.6,11.5   # barrel ends, seated face gap, slide to unlock
PC=tuple(G.get('puck',(98.21,-87.44)));PR,PH,WEB=20.55,6.6,2.4
LX=(148.7,-60.2)
HT=[tuple(q) for q in G.get('thumb_screws',[(171.26,-177.56),(184.47,-133.02),(198.65,-144.92),(162.89,-158.75)])]
PH4=[(PC[0]+19.05*a,PC[1]+19.05*b) for a,b in((1,0),(-1,0),(0,1),(0,-1))]
# ---- frames
def frame(Rk,tk):
    U,_,W=np.linalg.svd(np.array(G[Rk]));Q=U@W;t=np.array(G[tk]);return Q,t,A.Matrix(*[float(x) for x in(*Q[0],t[0],*Q[1],t[1],*Q[2],t[2],0,0,0,1)])
Rm,tm,MM=frame("Rm","tm");Rt,tt,MT=frame("Rt","tt");nm,nt=Rm[:,2],Rt[:,2];ang=np.degrees(np.arccos(nm@nt));TA=math.radians(ang/2)
def simp(p,tol=.03):
    p=np.array(p,float);p=p[np.r_[True,np.linalg.norm(np.diff(p,axis=0),axis=1)>.02]]
    if np.linalg.norm(p[0]-p[-1])<.02:p=p[:-1]
    k=int(np.argmax(np.linalg.norm(p-p[0],axis=1)))
    def dp(q):
        if len(q)<3:return [q[0]]
        u=q[-1]-q[0];u=u/np.linalg.norm(u);d=np.abs(u[0]*(q[:,1]-q[0,1])-u[1]*(q[:,0]-q[0,0]));i=int(d.argmax());return dp(q[:i+1])+dp(q[i:]) if d[i]>tol else [q[0]]
    return dp(p[:k+1])+dp(np.vstack([p[k:],p[:1]]))
poly=lambda p:Part.Face(Part.makePolygon([V(*q,0) for q in p]+[V(*p[0],0)]))
def pr(f,z0,z1):q=f.copy();q.translate(V(0,0,z0));return q.extrude(V(0,0,z1-z0))
off=lambda f,o:f.makeOffset2D(o,0,False,False,True)
big=lambda s:max(s.Solids,key=lambda q:q.Volume)
bmain,bth=poly(simp(G["main"])),poly(simp(G["thumb"]))
bm=pr(bmain,0,BT).transformed(MM);hol=poly(simp(G["thumb_holes"][0])),poly(simp(G["thumb_holes"][1]))
bt=pr(bth,0,BT).cut(pr(hol[0],-1,3)).cut(pr(hol[1],-1,3)).transformed(MT)
# fold line, where the two tray undersides meet
bt=big(bt);bm=big(bm)
pm=Rm@[0,0,-GAP-T]+tm;pt=Rt@[0,0,-GT-T]+tt;d=np.cross(nm,nt);d/=np.linalg.norm(d)
L=np.linalg.solve(np.array([nm,nt,d]),[nm@pm,nt@pt,0]);cen=np.array(bt.CenterOfMass);L=L+d*((cen-L)@d)
if 'Lref' in G:L=L+d*((np.array(G['Lref'])-L)@d)   # keep the hinge where it was, whatever the board outline does
um=np.cross(d,nm);um*=np.sign(um@(np.array(bm.CenterOfMass)-L));ut=np.cross(nt,d);ut*=np.sign(ut@(cen-L))
mp=lambda x,z,w:L+um*x+nm*z+d*w
tp=lambda u,y,w:L+ut*u+nt*y+d*w
AX,AZ=H_*math.tan(TA),-H_
def slab(f,pts,w0,w1):p=[V(*f(x,z,w0)) for x,z in pts];return Part.Face(Part.makePolygon(p+p[:1])).extrude(V(*(d*(w1-w0))))
rod=lambda f,x,z,w0,w1,r:Part.makeCylinder(r,w1-w0,V(*f(x,z,w0)),V(*d))
cm=lambda x,y,z0,z1,r:Part.makeCylinder(r,z1-z0,V(x,y,z0)).transformed(MM)
ct=lambda x,y,z0,z1,r:Part.makeCylinder(r,z1-z0,V(x,y,z0)).transformed(MT)
# ---- plates
B=np.array(simp(G["main"]));yb,xr=B[:,1].min(),B[:,0].max();f2=(Rm.T@d)[:2];u2=(Rm.T@um)[:2];kk=float(u2@[155.24,-113.38])-1
xq=(kk-u2[1]*yb)/u2[0];x1=(kk-u2[1]*-118)/u2[0]
bf=bmain.fuse(poly([(48,yb),(48,-118),(x1,-118),(xq,yb)])).removeSplitter();bf=max(bf.Faces,key=lambda q:q.Area)
bf=off(off(bf,-4.8),4.8+REV);ff=off(bth,REV)
# the outer corners get the same centre and radius as the feet under them, so plate and foot share one wall. The board's own corners there are 6.8 mm
RO=7.3;e_=[e for e in Part.sortEdges(bf.OuterWire.Edges)[0]];k=[i for i,e in enumerate(e_) if min(v.X for v in e.Vertexes)<48.5];xl=bf.BoundBox.XMin
keep=[e for i,e in enumerate(e_) if i not in k];ends=[v.Point for i in k for v in e_[i].Vertexes if v.X>=48.5 and any(v.Point.distanceToPoint(q.Point)<1e-6 for g in keep for q in g.Vertexes)];hi,lo=max(ends,key=lambda q:q.y),min(ends,key=lambda q:q.y)
OUTER=[(xl+RO,hi.y-RO),(xl+RO,lo.y+RO)];s2=RO*math.sqrt(.5);(cx,c1),(_,c2)=OUTER
bf=Part.Face(Part.Wire(Part.__sortEdges__(keep+[Part.makeLine(hi,V(cx,hi.y,0)),Part.Arc(V(cx,hi.y,0),V(cx-s2,c1+s2,0),V(xl,c1,0)).toShape(),Part.makeLine(V(xl,c1,0),V(xl,c2,0)),Part.Arc(V(xl,c2,0),V(cx-s2,c2-s2,0),V(cx,lo.y,0)).toShape(),Part.makeLine(V(cx,lo.y,0),lo)])));assert bf.isValid()
if bf.normalAt(0,0).z<0:bf=bf.reversed()
# ---- feet: one off-the-shelf dome everywhere (11.2 mm wide, 5.1 mm tall), sitting in a cup at the end of a plain round peg.
# The cup's wall takes the sideways push on a tented dome that its glue would otherwise have to hold. The cup is kept close, 11.6 mm inside, so it still holds a dome that is slightly small.
# The thumb's pegs lean outwards, so their domes aren't loaded so far sideways when tented. Each one tips around its dome's centre,
# which keeps its height above the desk the same in every position
LEAN=22.0;LIP,LIPW,LIPR=1.2,1.2,.2                                 # lean in degrees; cup depth, wall, room around the dome
DD,DHT,BO=11.2,5.1,8.0-T;SR=((DD/2)**2+DHT**2)/(2*DHT);SI=SR-DHT;RL=DD/2+LIPR+LIPW;LA=math.radians(LEAN)   # BO: tray to dome; SI: dome's base to its centre; RL: outside of a peg
FIL,FILT,RIM,LEGR=3.0,2.0,1.2,8.0                                           # rounding where a foot or leg meets its tray, and for the leaning feet; edge thickness of the screw-on ones; radius of the tall leg under its flare
FTS=[[34.6,-18.0],[43.5,18.3]]                                     # thumb feet: distance from the fold (worked out below) and along it
zO=float((Rm@[*OUTER[0],-GAP-T]+tm-nm*(BO-SI))[2])
for f in FTS:
    z=lambda u:float((tp(u,0,f[1])-nt*(BO-SI))[2]);f[0]=(zO-z(0))/(z(1)-z(0))
a0=ff.Area;s=ff.extrude(V(0,0,1))
print_=lambda f,o:poly([(Rt.T@(tp(f[0]-(BO-SI)*math.tan(LA)+(RL/math.cos(LA)+o)*math.cos(k),0,f[1]+(RL+o)*math.sin(k))-tt))[:2] for k in np.linspace(0,2*math.pi,96,endpoint=False)])   # where a leaning peg meets the tray
for f in FTS:s=s.fuse(pr(print_(f,.1),0,1))
flat=lambda s:poly(simp([(v.x,v.y) for v in max([q for q in s.removeSplitter().Faces if q.BoundBox.ZMax<1e-6],key=lambda q:q.Area).OuterWire.discretize(Deflection=.004)],.01))
ff=flat(s);k=off(off(ff,4.0),-4.0);ff=flat(k.extrude(V(0,0,1)));print("lug adds",round(ff.Area-a0,1),"mm2");assert ff.Area>a0
for f in FTS:assert print_(f,.05).cut(ff).Area<.01,"a thumb foot sticks out past the tray"
def trim(face,f,Q,t,o0,o1,knob): # cut the fold side in plan, then round every outside corner
    loc=lambda x,w:(Q.T@(f(x,0,w)-t))[:2];box=lambda x0,x1,a,b:poly([loc(x0,a),loc(x1,a),loc(x1,b),loc(x0,b)])
    face=face.cut(box(-40,AX+.8,-70,70)).cut(box(-40,AX+R+RC,o0,o1))
    if knob:face=face.cut(box(-40,AX+R+RC,W0-30,W0))
    q=max(face.Faces,key=lambda s:s.Area);q=off(off(q,-2.4),2.4);return max(q.Faces,key=lambda s:s.Area)
def hinge(face,f,Q,t,M,own,other,knob,GP):
    e0,e1=own;W=pr(trim(face,f,Q,t,*other,knob),-GP-T,-GP).transformed(M)
    # one smooth fillet from barrel to underside
    rf=6.0;dz=AZ+rf;dx=math.sqrt((R+rf)**2-dz**2);cx,cz=AX+dx,-rf;a0=math.atan2(AZ-cz,AX-cx);a0=a0 if a0>0 else a0+2*math.pi
    arc=[(cx+rf*math.cos(t),cz+rf*math.sin(t)) for t in np.linspace(math.pi/2,a0,16)]
    web=[(AX,T),(cx,T)]+arc+[(AX,AZ)]
    return W.fuse(slab(f,web,e0,e1)).fuse(rod(f,AX,AZ,e0,e1,R))
Wm=hinge(bf,mp,Rm,tm,MM,(0,W1),(W0-SL-RC-3,0),True,GAP);Wt=hinge(ff,tp,Rt,tt,MT,(W0,-FG),(-FG,W1+SL+RC+3),True,GT)
# ---- lock: two teeth on the main tray, opposite each other, and notches on the thumb tray at the wanted angles only.
# Flat and stowed are half a turn apart, so they share a pair of notches; the typing angle has its own pair.
# A new typing angle therefore needs only a new thumb tray and leg: set ANGLE. The main tray does not change.
ANGLE=float(sys.argv[4]) if len(sys.argv)>4 else 57.0;assert 34<=ANGLE<=57,"typing angle must be 34 to 57: below, the notches run together; above, the tray's corner meets the desk"
RI=3.0;TW=30.0                     # inner radius, tooth width in degrees. 30 is the balance point: wider teeth thin the wall between the thumb's two notches until it is the weaker part
HV=R*math.tan(math.radians(TW/2))/math.tan(math.radians(35))   # flanks lean 35 degrees; this is the height they would meet at (at the rim)
CT,CN=1-1.28/HV,1-1.5/HV           # tooth 1.28 mm tall and notch 1.5 mm deep at the rim, both flat-ended
def wedge_(a,crop,z0,ri): # flanks are planes through the hinge line, so they touch along their whole length
    RB=8.0;h=HV*RB/R;C0=mp(AX,AZ,-FG/2);p=lambda b,z:mp(AX+RB*math.cos(b),AZ+RB*math.sin(b),-FG/2)-d*z
    b=math.radians(TW/2);l,c,m=p(a-b,0),p(a,h),p(a+b,0);top=[l,l+(c-l)*(1-crop),m+(c-m)*(1-crop),m];B_=[q+d*z0 for q in(C0,l,m)];tri=lambda *q:Part.Face(Part.makePolygon([V(*x) for x in q]+[V(*q[0])]))
    f=[tri(C0,top[k],top[k+1]) for k in range(3)]+[tri(top[0],top[1],top[2]),tri(top[0],top[2],top[3]),tri(C0,l,B_[1]),tri(C0,B_[1],B_[0]),tri(C0,m,B_[2]),tri(C0,B_[2],B_[0]),tri(l,m,B_[2]),tri(l,B_[2],B_[1]),tri(*B_)]
    q=Part.makeSolid(Part.makeShell(f));q=q if q.Volume>0 else q.reversed();assert q.isValid(),"tooth";return q.common(rod(mp,AX,AZ,-3,1,R).cut(rod(mp,AX,AZ,-4,2,ri)))
SG=1 if np.cross(d,ut)@nt<0 else -1
turnsign=1 if float(np.cross(d,um)@nm)>0 else -1
rel=[-SG*turnsign*(s-40) for s in(0,ANGLE)]                     # where each fold's notch sits on the thumb tray, seen at the 40 degree pose
T0=54.0+20*SG*turnsign*-1                                       # teeth placed so every notch sits on plain barrel, clear of the thumb tray's top skin and the curve under it
TEETH=[T0,T0+180];NOTCH=sorted({round((a+s)%360,2) for a in TEETH for s in rel});print("teeth",[t%360 for t in TEETH],"notches",NOTCH)
for a in TEETH:Wm=Wm.fuse(wedge_(math.radians(a),CT,.4,RI))
for a in NOTCH:Wt=Wt.cut(wedge_(math.radians(a),CN,.4,2.0))
bore=rod(mp,AX,AZ,W0-15,W1+15,BORE/2);Wm=Wm.cut(bore);Wt=Wt.cut(bore)
hx=lambda af:[(AX+af/math.sqrt(3)*math.cos(math.pi/3*k),AZ+af/math.sqrt(3)*math.sin(math.pi/3*k)) for k in range(6)]
Wm=Wm.cut(slab(mp,hx(M4_NUT),W1-3.6,W1+9));nut=slab(mp,hx(6.95),W1-3.5,W1-.3).cut(rod(mp,AX,AZ,0,40,2.05))
# hinge bolt: a stock M4 x 50 hex-head bolt (7 mm across flats, 2.8 mm head) in a printed knob. Stock M4 thumbscrews have 16 mm heads, which would hit the desk when flat
HS=W0-1.8;scr=slab(mp,hx(6.98),HS-2.8,HS-.02).fuse(rod(mp,AX,AZ,HS-.1,HS+50,1.95))
# the knob: raised stars and tildes from the wordmark, placed as listed in start/marks.json. JLC's smallest raised detail in MJF is 0.8 mm wide and
# 0.8 mm high, so the body is cut down to make room for them. They stand 0.15 mm proud of the hinge barrel, 0.75 mm off the desk when flat
KO,MH=6.25,.8                      # outside of the marks, and their height
KB=KO-MH;kb=rod(mp,AX,AZ,W0-KL,W0-.1,KB).common(Part.makeCone(KB-.6,KB+KL-.6,KL,V(*mp(AX,AZ,W0-KL)),V(*d)))
marks=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"start","marks.json")));skin=rod(mp,AX,AZ,W0-KL,W0-.1,KO).cut(rod(mp,AX,AZ,W0-KL-1,W0+1,KB-.3))
flip=-1 if os.path.basename(S0.rstrip('/\\'))=='R' else 1   # the right half is drawn mirrored, so its marks are flipped to read correctly in the end
raised=[];way=flip*(-1 if np.cross(um,nm)@d>0 else 1)   # so going round the knob matches the direction the pattern was packed in
for name_,s_,a_,r_ in marks["layout"]:
    a_=math.radians(a_*way);r_=math.radians(r_);e_=um*math.cos(a_)+nm*math.sin(a_);t_=np.cross(e_,d)*flip;c_,z_=math.cos(r_),math.sin(r_);k_=marks["scale"][name_]
    q=[mp(AX,AZ,W0-KL+s_)+e_*(KB-2)+(d*(x*c_-y*z_)+t_*(x*z_+y*c_))*k_ for x,y in simp(marks[name_],.012)]
    m_=Part.Face(Part.makePolygon([V(*p) for p in q+q[:1]])).extrude(V(*(e_*6))).common(skin);assert len(m_.Solids)==1,"a mark broke up";raised.append(m_)
kb=kb.fuse(raised).cut(rod(mp,AX,AZ,W0-KL-1,W0+1,BORE/2)).cut(slab(mp,hx(M4_HEAD),W0-KL-1,HS))
assert len(kb.Solids)==1,"the knob came out in pieces";kb=kb.Solids[0]
# ---- main tray: puck seat, screw holes
Wm=Wm.cut(cm(*PC,-20,-GAP-WEB,PR+1.6)).cut(cm(*PC,-20,1,3.5))
sq=lambda x,y,a,z0,z1:Part.makeBox(a,a,z1-z0,V(x-a/2,y-a/2,z0)).transformed(MM)
for x,y in PH4:Wm=Wm.cut(sq(x,y,3.8,-20,1)) # the puck's posts are 3 mm square (product photo), so square holes
feet=[]
def low(p,n):return float((p+n*(SI))[2]-SR)         # lowest point of a dome whose base sits at p, n pointing up out of the tray top
def dome_at(p,n):return Part.makeSphere(SR,V(*(p+n*SI))).common(Part.makeCylinder(SR+1,SR+3,V(*p),V(*(-n))))
cup=lambda b,q:Part.makeCylinder(RL-LIPW,LIP+1,V(*b),V(*q))         # b: middle of the dome's base, q: towards its tip
def blend(c,p,n,r_,lim=10.5): # round the inside corner where c meets the flat face through p
    e=[e for e in c.Edges if max(abs((np.array(v)-p)@n) for v in e.discretize(9))<1e-4 and max(np.linalg.norm(np.array(v)-p) for v in e.discretize(9))<lim]
    assert e,"no edge to round";c=c.makeFillet(r_,e);assert c.isValid() and len(c.Solids)==1,"rounding";return c.Solids[0]
def tidy(s): # merges split faces. That can break a part, and even the original, so it works on a copy and gives nothing back if it fails
    q=s.copy().removeSplitter();return q if q.isValid() and len(q.Solids)==1 else None
def foot(p,n,M,plan,rad,out=None): # returns the tray with the peg added, leaning towards `out` if given. plan: the tray's outline as a solid, which the rounding stays inside (a leaning peg itself may reach past it)
    q=-n if out is None else out*math.sin(LA)-n*math.cos(LA);b=p-n*(BO-SI)+q*SI;feet.append(dome_at(b+q*.001,-q));under=Part.makeCylinder(40,40,V(*p),V(*(-n)))
    peg=lambda more:Part.makeCylinder(rad,20+LIP+more,V(*(b-q*20)),V(*q)).common(under);size=FIL if out is None else FILT
    for r_ in(size,size-.1,size+.1,size-.2,size+.2,size-.35,size+.35):   # a hair more or less rounding, if the exact size won't merge cleanly
        skirt=blend(peg(10).fuse(Part.makeCylinder(16,.8,V(*p),V(*n))).removeSplitter(),p,n,r_).common(plan).common(Part.makeCylinder(60,60,V(*(b+q*LIP)),V(*(-q))))   # the plate-side disc ties it into the tray
        c=peg(0).fuse(skirt).cut(cup(b,q))
        if not c.isValid() or len(c.Solids)!=1:continue
        want=M.Volume+c.Volume-M.common(c).Volume
        for how in(0,1e-3):
            x=M.fuse([c],how) if how else M.fuse(c)
            if len(x.Solids)!=1 or not x.isValid():continue
            x=tidy(x)
            if x and abs(x.Volume-want)<.2:print("   foot joined, rounding",round(r_,2),"volume error",round(x.Volume-want,2));return x
        print("   foot not joined with rounding",round(r_,2))
    raise SystemExit("foot will not join")
desk=low(Rm@[*OUTER[0],-GAP-T]+tm-nm*BO,nm)
print("thumb feet at",np.round(FTS,2).tolist(),"outer feet off the desk by",round(low(Rm@[*OUTER[1],-GAP-T]+tm-nm*BO,nm)-desk,3))
# ---- the desk seen from the main tray, for each fold: through the outer feet and the first thumb foot; the leg fills what is left
CO=[Rm@[*q,-GAP-T]+tm-nm*(BO-SI) for q in OUTER];lt=Rm@[*LX,-GAP-T]+tm;AXP=mp(AX,AZ,0);sgn=1 if np.cross(d,ut)@nt<0 else -1
def turn(p,a):a=math.radians(a)*sgn;q=p-AXP;return AXP+q*math.cos(a)+np.cross(d,q)*math.sin(a)+d*(q@d)*(1-math.cos(a))
POS={}
for name,fold in(("flat",0),("normal",ANGLE)):
    c=[turn(tp(f[0],0,f[1])-nt*(BO-SI),fold-ang) for f in FTS];n=np.cross(CO[1]-CO[0],c[0]-CO[0]);n/=np.linalg.norm(n);n*=np.sign(n@nm);tn=(turn(AXP+nt,fold-ang)-AXP)
    POS[name]=dict(fold=fold,turn=fold-ang,tent=math.degrees(math.acos(min(1,n@nm))),thumb=math.degrees(math.acos(min(1,n@tn))),miss=float((c[1]-CO[0])@n),leg=float((lt-CO[0])@n/(nm@n))+SI,n=n.tolist(),rock=math.degrees(math.atan2(n[0],n[2])),over=CO[0].tolist(),
      low={k:round(float(min((q-CO[0])@n for q in v)+SR),2) for k,v in dict(hinge=[mp(AX,AZ,w)-n*r_ for w,r_ in((W0-KL,6.25),(W1,R))],puck=[Rm@[PC[0]+PR*math.cos(a),PC[1]+PR*math.sin(a),-GAP-PH]+tm for a in np.linspace(0,6.28,40)],thumb_tray=[turn(Rt@[v.X,v.Y,-GT-T]+tt,fold-ang) for v in ff.OuterWire.Vertexes],main_tray=[Rm@[v.X,v.Y,-GAP-T]+tm for v in bf.OuterWire.Vertexes]).items()})
    print(f"{name:7s}",{k:(round(v,2) if isinstance(v,float) else v) for k,v in POS[name].items() if k not in("n","over","turn","rock")})
# ---- the thumb tray's lowest edge, tented: bevelled level with the desk, so it stays clear however thick the tray is
LOW=1.3;n=np.array(POS["normal"]["n"]);a_=-POS["normal"]["turn"];q_=turn(CO[0]-n*(SR-LOW),a_);n_=turn(AXP+n,a_)-AXP;v0=Wt.Volume
below=Part.makeCylinder(400,60,V(*q_),V(*(-n_)));Wt=Wt.cut(below);print("bevel takes",round(v0-Wt.Volume,1),"mm3 off the thumb tray")
# ---- thumb tray: posts, trapped nuts
m2=[];SIDE=[]
for x,y in HT:
    P=np.array(simp(G["thumb"]));e=np.roll(P,-1,0);v=e-P;t=np.clip((([x,y]-P)*v).sum(1)/(v*v).sum(1),0,1);c=P+v*t[:,None];k=np.linalg.norm([x,y]-c,axis=1).argmin();a0=math.atan2(*(c[k]-[x,y])[::-1])+math.pi/6
    h=lambda af,z0,z1:Part.Face(Part.makePolygon([V(x+af/math.sqrt(3)*math.cos(a0+math.pi/3*q),y+af/math.sqrt(3)*math.sin(a0+math.pi/3*q),z0) for q in range(7)])).extrude(V(0,0,z1-z0)).transformed(MT)
    print("   thumb screw at",np.round([(Rt@[x,y,-GT-T]+tt-L)@ut,(Rt@[x,y,-GT-T]+tt-L)@d],1))
    # M2 x 8: the nut slides into the post from the side, above the tray, so nothing has to be reached from below
    f_=(c[k]-[x,y])/np.linalg.norm(c[k]-[x,y]);a0=math.atan2(f_[1],f_[0]);b0=-GT-3.0;n_=np.array([-f_[1],f_[0]])
    sl=[np.array([x,y])+f_*a+n_*b for a,b in((0,-M2_NUT/2),(9,-M2_NUT/2),(9,M2_NUT/2),(0,M2_NUT/2))]
    blunt=[np.array([x,y])+f_*a+n_*b for a,b in((2.3,-6),(12,-6),(12,6),(2.3,6))]   # square off the post at the slot's mouth, so its sides don't taper to nothing
    Wt=Wt.fuse(ct(x,y,-GT-.5,0,2.5)).fuse(Part.makeCylinder(M2_NUT/math.sqrt(3)+1.55,3.4,V(x,y,b0+2.5)).common(pr(ff,b0,1)).cut(pr(poly(blunt),b0+3.0,b0+9)).transformed(MT)).cut(ct(x,y,b0+2.0,1,1.2)).cut(h(M2_NUT,b0+2.95,b0+4.75)).cut(pr(poly(sl),b0+3.0,b0+4.75).transformed(MT))
    m2.append(h(4.0,b0+3.1,b0+4.7).cut(ct(x,y,-20,1,1.0)))
fo=lambda x,y:np.array([(Rm@[x,y,-GAP-T]+tm-L)@um,(Rm@[x,y,-GAP-T]+tm-L)@d])
for f in FTS:
    e_=[np.array([f[0],f[1]-s]) for s in(0,SL)];gh=min(np.linalg.norm(fo(*q)-e) for q in PH4 for e in e_)-RL-2.31;gp=min(np.linalg.norm(fo(*PC)-e) for e in e_)-PR-RL
    print("  foot",np.round(f,1),"folded foot to nearest puck nut",round(gh,1),"| to puck",round(gp,1));assert gh>.5 and gp>.5
PLm=pr(trim(bf,mp,Rm,tm,W0-SL-RC-3,0,True),-GAP-T-15,-GAP-T+.8).transformed(MM);PLt=pr(trim(ff,tp,Rt,tt,-FG,W1+SL+RC+3,True),-GT-T-15,-GT-T+.8).transformed(MT).cut(below)   # the feet must not fill the bevel back in
for q in OUTER:Wm=foot(Rm@[*q,-GAP-T]+tm,nm,Wm,PLm,RO)
for f in FTS:Wt=foot(tp(f[0],0,f[1]),nt,Wt,PLt,RL,ut)
def hull2(P):
    P=sorted(map(tuple,np.round(P,4)))
    def h(P):
        o=[]
        for q in P:
            while len(o)>1 and (o[-1][0]-o[-2][0])*(q[1]-o[-2][1])-(o[-1][1]-o[-2][1])*(q[0]-o[-2][0])<=0:o.pop()
            o.append(q)
        return o
    return h(P)[:-1]+h(P[::-1])[:-1]
HU=[];LP=[] # openings in the main tray for the stowed feet: the part of each peg that reaches that deep, seen square to the trays, with 0.65 mm around it
for h in np.linspace(-12,SI+LIP,60):
    for k in np.linspace(0,2*math.pi,72,endpoint=False):
        if BO-SI+h*math.cos(LA)-RL*math.cos(k)*math.sin(LA)>GF-.6:LP.append((h*math.sin(LA)+RL*math.cos(k)*math.cos(LA),RL*math.sin(k)))
LP=hull2(LP);LP=[(x+.65*math.cos(k),y+.65*math.sin(k)) for x,y in LP for k in np.linspace(0,2*math.pi,24,endpoint=False)]
for f in FTS:
    q=hull2([(f[0]+ex+6.1*math.cos(a),f[1]+s+6.1*math.sin(a)) for a in np.linspace(0,2*math.pi,72,endpoint=False) for s in(-SL,0) for ex in(-.3,.3)]+[(f[0]+x,f[1]+s+y) for x,y in LP for s in(-SL,0)])
    e_=np.roll(np.array(q),-1,0)-q;gw=min(float(np.linalg.norm(np.array(q)+e_*np.clip(((fo(*w)-q)*e_).sum(1)/(e_*e_).sum(1),0,1)[:,None]-fo(*w),axis=1).min()) for w in PH4)-2.5
    print("  opening to nearest puck washer",round(gw,2));assert gw>.3
    HU.append(q)
    print("opening",np.ptp(np.array(q),axis=0).round(1),"mm");Wm=Wm.cut(Part.Face(Part.makePolygon([V(*mp(x,-1,y)) for x,y in q+q[:1]])).extrude(V(*(nm*6))))
# the puck's shallow recess runs on around both openings, so no thin lip is left between them
s=Part.makeCylinder(PR+1.6,1,V(*PC,0))
for q in HU:
    m=np.mean(q,0);pts=[]
    for x,w in q:
        e=np.array([x,w])-m;e=np.array([x,w])+e/np.linalg.norm(e)*1.3;pts.append((Rm.T@(mp(e[0],0,e[1])-tm))[:2])
    s=s.fuse(pr(poly(pts),0,1))
k=flat(s);k=off(off(k,5.0),-5.0);k=flat(k.extrude(V(0,0,1)));print("recess grows by",round(k.Area-math.pi*(PR+1.6)**2),"mm2");Wm=Wm.cut(pr(k,-GAP-T-3,-GAP-WEB).transformed(MM))
# ---- leg
dn=-nm;Ln=POS['normal']['leg']
# M3 socket-head bolt up through the leg, head under the dome, locked by a nut in the leg's top; a second M3 nut in the tray, dropped in from above
BL,NF,NH=20.0,1.6,2.4;tipz=NF+NH+.2;hd=BL-tipz                     # bolt length, floor under the nut, nut height; hd = head seat below the leg's top
hexa=lambda af,z0,z1:Part.Face(Part.makePolygon([V(*(lt+nm*z0+um*af/math.sqrt(3)*math.cos(math.pi/3*k)+d*af/math.sqrt(3)*math.sin(math.pi/3*k))) for k in range(7)])).extrude(V(*(nm*(z1-z0))))
cy=lambda rr,z0,z1:Part.makeCylinder(rr,z1-z0,V(*(lt+nm*z0)),V(*nm))
def rim(face,xy): # distance from a point to the tray's own edge
    return min(Part.Vertex(V(*xy,0)).distToShape(e)[0] for e in face.OuterWire.Edges)
w2=lambda Q,t,p:(Q.T@(p-t))[:2]
fr=[("outer 1",rim(bf,OUTER[0]),RO),("outer 2",rim(bf,OUTER[1]),RO),("leg",rim(bf,LX),LEGR+FIL+.1)]
print("inside the tray edge by:",", ".join(f"{n} {e-q:.1f}" for n,e,q in fr))
flare=lambda c,r_:blend(c.fuse(Part.makeCylinder(r_+FIL+.1,RIM,V(*lt),V(*dn))).removeSplitter(),lt+dn*RIM,nm,FIL,r_+1)   # the same rounding on the screw-on legs, ending in a rim
mkleg=lambda LL:flare(Part.makeCone(LEGR,RL,LL+LIP,V(*lt),V(*dn)),LEGR).cut(cup(lt+dn*LL,dn)).cut(cy(1.7,-LL-1,1)).cut(cy(3.1,-LL-1,-hd)).cut(hexa(M3_NUT,-2.6,1))
leg=mkleg(Ln)
# flat position: a short foot on the same thread, M3 x 8 hex-head bolt held in a hex pocket under the dome
leg_flat=flare(Part.makeCylinder(RL,BO+LIP,V(*lt),V(*dn)),RL).cut(cup(lt+dn*BO,dn)).cut(cy(1.7,-BO-1,1)).cut(hexa(M3_NUT,-BO-1,-BO+2.1)).removeSplitter();bolt_flat=hexa(5.45,-BO+.05,-BO+2.08).fuse(cy(1.45,-BO+2,-BO+10.08))
Wm=(Wm.fuse(cy(M3_NUT/math.sqrt(3)+1.55,T-.5,NF+NH)) if NF+NH>T else Wm).cut(cy(1.75,-1,NF+.1)).cut(hexa(M3_NUT,NF,NF+NH+2))
mg=[(hexa(5.45,NF+.02,NF+NH).cut(cy(1.5,0,9)),cy(2.75,-hd-3.0,-hd-.02).fuse(cy(1.45,-hd-.1,tipz)).fuse(hexa(5.45,-2.55,-.15)))]
print("leg length",round(Ln,1),"mm | M3 x",int(BL),"bolt, head seat leaves",round(Ln-hd,2),"mm for a 3 mm head | nut and bolt top",round(tipz,1),"above tray bottom, board at",GAP+T)
dome=dome_at(lt+dn*(Ln+.001),nm);domes={k:dome_at(lt+dn*(q+.001),nm) for k,q in(('flat',BO),)}
Wm,Wt=tidy(Wm) or Wm,tidy(Wt) or Wt
for n_,q_ in(("main",Wm),("thumb",Wt)):
    if len(q_.Solids)>1:print("  LOOSE PIECE in",n_,[(round(x.Volume,1),np.round([(np.array(x.CenterOfMass)-L)@v for v in((um,d,nm) if n_=="main" else (ut,d,nt))],1).tolist()) for x in q_.Solids])
print("solids",len(Wm.Solids),len(Wt.Solids),"valid",Wm.isValid(),Wt.isValid(),"faces",len(Wm.Faces),len(Wt.Faces));assert len(Wm.Solids)==len(Wt.Solids)==1,'a tray came out in pieces';Wm,Wt=big(Wm),big(Wt)
C=Part.makeCompound;z=-GAP;zp=z-PH
pk=cm(*PC,zp,z-2.4,PR).cut(cm(*PC,-30,0,3.1))
for x,y in PH4:pk=pk.fuse(sq(x,y,3.0,z-2.6,z-.001).common(cm(*PC,z-3,z,PR-.02)))
hexz=lambda x,y,af,z0,z1:Part.Face(Part.makePolygon([V(x+af/math.sqrt(3)*math.cos(math.pi/3*k),y+af/math.sqrt(3)*math.sin(math.pi/3*k),z0) for k in range(7)])).extrude(V(0,0,z1-z0)).transformed(MM)
# M2 socket-head screws at full size: 3.8 mm wide, 2 mm tall, for a 1.5 mm key
head=lambda x,y,z,M:Part.makeCylinder(1.9,2,V(x,y,z)).cut(Part.Face(Part.makePolygon([V(x+1.5/math.sqrt(3)*math.cos(math.pi/3*k),y+1.5/math.sqrt(3)*math.sin(math.pi/3*k),z+1) for k in range(7)])).extrude(V(0,0,2))).transformed(M)
P=dict(leg_flat=leg_flat,bolt_flat=bolt_flat,dome_flat=domes['flat'],main_tray=Wm,thumb_tray=Wt,leg=leg,feet=C(feet+[dome]),screw=scr,knob=kb,main_pcb=bm,thumb_pcb=bt,puck=pk,m3nut=nut,nuts_t=C(m2),
 spacers=C([cm(x,y,z+.3,-.001,2).fuse(cm(x,y,z,z+.3,2.5)).cut(cm(x,y,z-1,1,1.1)) for x,y in PH4]),nuts=C([hexz(x,y,4,z-WEB-1.9,z-WEB-.3).cut(cm(x,y,-20,0,1.0)).fuse(cm(x,y,z-WEB-.3,z-WEB,2.5).cut(cm(x,y,-20,0,1.1))) for x,y in PH4]),
 heads_main=C([head(x,y,BT+.01,MM) for x,y in PH4]),heads_thumb=C([head(x,y,BT+2.21,MT) for x,y in HT]),mag_tray=C([q[0] for q in mg]),mag_leg=C([q[1] for q in mg]))
bad=[]
for k,s in P.items():
    s.exportBrep(f"{OUT}/{k}.brep");m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=.3);m.write(f"{OUT}/{k}.stl");v=sum(q.Volume for q in s.Solids)
    if not s.isValid() or not m.isSolid() or m.countNonUniformOrientedFacets() or abs(m.Volume-v)>.03*abs(v)+.05:bad.append(k)
print("BROKEN PARTS:",bad) if bad else print("every part is a sound, closed solid")
json.dump(dict(desk=desk),open(OUT+"/desk.json","w"));L3=L+nm*(T-3)-um*(T-3)*math.tan(TA)   # for the checks and the viewer: where the fold line would be with 3 mm trays
json.dump(dict(o=L3.tolist(),L=L3.tolist(),T=T,um=um.tolist(),ut=ut.tolist(),d=d.tolist(),nm=nm.tolist(),nt=nt.tolist(),axis=mp(AX,AZ,0).tolist(),fold=ang,pos=POS),open(OUT+"/joint.json","w"))
print("barrel diameter",2*R,"| puck face to desk",round((Rm@[*PC,zp]+tm)[2]-desk,1),"| volume cm3",round(Wm.Volume/1000,1),round(Wt.Volume/1000,1),"| overlap at the 40 degree drawing pose, 0 only if that is the typing angle",round(Wm.common(Wt).Volume,3),"screw",round(scr.common(Wm).Volume+scr.common(Wt).Volume,3),"nut",round(nut.common(Wm).Volume,3),"| built in",round(time.time()-t0,1),"s")
if bad:raise SystemExit("broken parts: "+", ".join(bad))
