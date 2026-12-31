# SPDX-License-Identifier: CC-BY-SA-4.0
import json,os,numpy as np,scipy.sparse as sp,scipy.sparse.linalg as sl
HERE=os.path.dirname(os.path.abspath(__file__));H=json.load(open(HERE+"/places.json"));G=json.load(open("base/out/L/m/geo.json"))
def elem(a,b,E,nu,t): # 12-term thin plate rectangle; unknowns w, dw/dx, dw/dy at the corners
    f=lambda x,y:[1,x,y,x*x,x*y,y*y,x**3,x*x*y,x*y*y,y**3,x**3*y,x*y**3];fx=lambda x,y:[0,1,0,2*x,y,0,3*x*x,2*x*y,y*y,0,3*x*x*y,y**3];fy=lambda x,y:[0,0,1,0,x,2*y,0,x*x,2*x*y,3*y*y,x**3,3*x*y*y]
    C=np.array([g(x,y) for x,y in((-a,-b),(a,-b),(a,b),(-a,b)) for g in(f,fx,fy)]);Ci=np.linalg.inv(C);D=E*t**3/12/(1-nu**2)*np.array([[1,nu,0],[nu,1,0],[0,0,(1-nu)/2]]);K=np.zeros((12,12));g=np.sqrt(.6)
    Bq=lambda x,y:np.array([[0,0,0,2,0,0,6*x,2*y,0,0,6*x*y,0],[0,0,0,0,0,2,0,0,2*x,6*y,0,6*x*y],[0,0,0,0,2,0,0,4*x,4*y,0,6*x*x,6*y*y]])
    for p,wp in((-g,5/9),(0,8/9),(g,5/9)):
        for q,wq in((-g,5/9),(0,8/9),(g,5/9)):B=Bq(p*a,q*b);K+=wp*wq*a*b*B.T@D@B
    return Ci.T@K@Ci,D@Bq(0,0)@Ci
def inside(P,x,y):
    c=np.zeros(x.shape,bool)
    for a,b in zip(P,np.roll(P,-1,0)):k=(a[1]>y)!=(b[1]>y);c^=k&(x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1]+1e-15)+a[0])
    return c
class Plate:
    def __init__(s,x0,x1,y0,y1,h,keep,E,nu,t):
        s.nx,s.ny=int(round((x1-x0)/h)),int(round((y1-y0)/h));gx,gy=np.meshgrid(x0+h*np.arange(s.nx+1),y0+h*np.arange(s.ny+1),indexing="ij");s.P=np.c_[gx.ravel(),gy.ravel()];cx,cy=np.meshgrid(x0+h*(np.arange(s.nx)+.5),y0+h*(np.arange(s.ny)+.5),indexing="ij");k=keep(cx,cy);i,j=np.where(k);n=lambda i,j:i*(s.ny+1)+j;s.E=np.c_[n(i,j),n(i+1,j),n(i+1,j+1),n(i,j+1)];Ke,s.S=elem(h/2,h/2,E,nu,t);s.t=t
        dof=(s.E[:,:,None]*3+np.arange(3)).reshape(len(s.E),12);s.dof=dof;N=3*len(s.P);s.K=sp.csc_matrix((np.tile(Ke.ravel(),len(dof)),(np.repeat(dof,12,1).ravel(),np.tile(dof,(1,12)).ravel())),shape=(N,N));s.used=np.zeros(N,bool);s.used[dof]=True;s.node=s.used[::3]
    def fix(s,m,which=(0,1,2)):
        free=s.used.copy()
        for w in which:free[np.where(m)[0]*3+w]=False
        s.free=np.where(free)[0];s.lu=sl.splu(s.K[s.free][:,s.free])
    def push(s,m,F):
        f=np.zeros(3*len(s.P));k=np.where(m&s.node)[0];f[k*3]=-F/len(k);u=np.zeros_like(f);u[s.free]=s.lu.solve(f[s.free]);M=u[s.dof]@s.S.T;sg=6*M/s.t**2;return u[::3],np.sqrt(sg[:,0]**2-sg[:,0]*sg[:,1]+sg[:,1]**2+3*sg[:,2]**2)
# textbook: square plate, simply supported, load in the middle: 0.0116 F a^2 / D
p=Plate(0,100,0,100,2.5,lambda x,y:x>-1,22000,.3,1.6);e=(p.P.min(1)<1e-6)|(p.P.max(1)>99.99);p.fix(e,(0,));u,_=p.push(np.hypot(*(p.P-50).T)<.1,5.);print("check:",round(-u.min(),4),"mm, textbook",round(.0116*5*1e4/(22000*1.6**3/12/.91),4))
O=np.array(G["main"]);holes=[(x,y,r) for k,v in H.items() if k[:2]=="S2" for x,y,r in v["holes"] if r>.8]
def keep(x,y):
    k=inside(O,x,y)
    for a,b,r in holes:k&=np.hypot(x-a,y-b)>r
    return k
B=Plate(O[:,0].min(),O[:,0].min()+123,O[:,1].min(),O[:,1].min()+95,1.0,keep,22000,.15,1.6);x,y=G["puck"]
new=[(x+19.05*a,y+19.05*c) for a,c in((1,0),(-1,0),(0,1),(0,-1))];r1=[(60.31,-96.65),(60.31,-115.7),(136.51,-75.22),(136.51,-94.27)];keys={k:v["at"] for k,v in H.items() if k[:2]=="S2"};print("board elements",len(B.E))
for n,sup in(("new base, 4 screws",new),("rev.1 base, 5 screws",r1+[(153.97,-54.59)]),("rev.1 base, 4 screws",r1),("new base plus a post under the old corner hole",new+[(153.97,-54.59)])):
    m=np.zeros(len(B.P),bool)
    for q in sup:m|=np.hypot(*(B.P-q).T)<2.5
    if "post" in n:
        free=B.used.copy();
        for q in new:
            for w in range(3):free[np.where(np.hypot(*(B.P-q).T)<2.5)[0]*3+w]=False
        free[np.where(np.hypot(*(B.P-sup[-1]).T)<2.5)[0]*3]=False;B.free=np.where(free)[0];B.lu=sl.splu(B.K[B.free][:,B.free])
    else:B.fix(m)
    R=[]
    for k,c in keys.items():l=(abs(B.P-c)<7).all(1)&B.node&~m;u,sg=B.push(l,5.);R.append((-u[l].mean(),k,np.percentile(sg,99.8)))
    R.sort(reverse=True);print(f"{n}: a firm 5 N press sinks",", ".join(f"{k} {a:.2f}" for a,k,_ in R[:5]),f"... typical {np.median([r[0] for r in R]):.2f} mm | highest board stress {max(r[2] for r in R):.0f} MPa")
print({k:np.round(v,0).tolist() for k,v in keys.items()})
