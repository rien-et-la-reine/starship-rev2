# SPDX-License-Identifier: CC-BY-SA-4.0
# small helper: OCC shape -> gmsh quadratic tets -> CalculiX -> displacements and stresses. mm, N, MPa
import sys,os,subprocess,json,numpy as np
BIN="C:/Program Files/FreeCAD 1.0/bin";sys.path+=[BIN,"C:/Program Files/FreeCAD 1.0/lib"]
import FreeCAD as A,Part
NYLON=(1800.,.39);FR4=(22000.,.15);STEEL=(200000.,.3)
def mesh(shape,name,size,smin=None,curv=10,D=os.path.dirname(os.path.abspath(__file__))):
    st=f"{D}/{name}.step";shape.exportStep(st);inp=f"{D}/{name}_m.inp"
    r=subprocess.run([BIN+"/gmsh.exe",st,"-3","-order","2","-format","inp","-o",inp,"-clmax",str(size),"-clmin",str(smin or size/4),"-setnumber","Mesh.MeshSizeFromCurvature",str(curv),"-setnumber","Mesh.SaveAll","1","-setnumber","Mesh.SecondOrderLinear","1","-v","2"],capture_output=True,text=True,timeout=70)
    N={};T=[];mode=None;buf=[]
    for l in open(inp):
        if l[0]=="*":
            u=l.upper();mode="n" if u.startswith("*NODE") else "t" if "C3D10" in u else None;continue
        if mode=="n":a=l.split(",");N[int(a[0])]=[float(x) for x in a[1:4]]
        elif mode=="t":
            buf+=[int(x) for x in l.replace("\n","").split(",") if x.strip()]
            if len(buf)>=11:T.append(buf[:11]);buf=buf[11:]
    T=np.array(T)
    if len(T)==0:raise SystemExit("no mesh: "+r.stdout[-500:]+r.stderr[-500:])
    ids=np.unique(T[:,1:]);P=np.array([N[i] for i in ids]);return ids,P,T
def solve(name,M,mat,fix,loads,springs=(),D=os.path.dirname(os.path.abspath(__file__))):
    """fix: list of (mask, 'xyz' part); loads: list of (mask, (fx,fy,fz) total)"""
    ids,P,T=M;f=open(f"{D}/{name}.inp","w");w=f.write;w("*NODE,NSET=NA\n");w("".join(f"{i},{p[0]:.6g},{p[1]:.6g},{p[2]:.6g}\n" for i,p in zip(ids,P)))
    w("*ELEMENT,TYPE=C3D10,ELSET=EA\n");w("".join(",".join(map(str,t))+"\n" for t in T));w(f"*MATERIAL,NAME=M\n*ELASTIC\n{mat[0]},{mat[1]}\n*SOLID SECTION,ELSET=EA,MATERIAL=M\n")
    w("*BOUNDARY\n")
    for m,ax in fix:
        for i in ids[m]:
            for a in ax:w(f"{i},{'xyz'.index(a)+1}\n")
    w("*STEP\n*STATIC\n*CLOAD\n");corner=np.zeros(ids.max()+1,bool);corner[np.unique(T[:,1:5])]=True
    for m,F in loads:
        k=ids[m];assert len(k),"empty load"
        for i in k:
            for a in range(3):
                if F[a]:w(f"{i},{a+1},{F[a]/len(k):.8g}\n")
    w("*NODE FILE\nU,RF\n*EL FILE\nS\n*END STEP\n");f.close()
    e=dict(os.environ,OMP_NUM_THREADS="2");r=subprocess.run([BIN+"/ccx.exe",name],cwd=D,capture_output=True,text=True,env=e)
    U=np.zeros((ids.max()+1,3));Sg=np.zeros((ids.max()+1,6));RF=np.zeros((ids.max()+1,3));cur=None
    if not os.path.exists(f"{D}/{name}.frd"):raise SystemExit(r.stdout[-800:])
    for l in open(f"{D}/{name}.frd"):
        if l.startswith(" -4"):k=l.split()[1];cur=dict(DISP=(U,3),STRESS=(Sg,6),FORC=(RF,3)).get(k)
        elif l.startswith(" -1") and cur:
            i=int(l[3:13]);v=[float(l[13+12*j:25+12*j]) for j in range(cur[1])]
            if i<len(cur[0]):cur[0][i]=v
        elif l.startswith(" -3"):cur=None
    if not np.abs(U).any():raise SystemExit(name+" did not solve: "+r.stdout[-600:])
    s=Sg[ids];vm=np.sqrt(.5*((s[:,0]-s[:,1])**2+(s[:,1]-s[:,2])**2+(s[:,2]-s[:,0])**2)+3*(s[:,3:]**2).sum(1));return U[ids],vm,RF[ids]
