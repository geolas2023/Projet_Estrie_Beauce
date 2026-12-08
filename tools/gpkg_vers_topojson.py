import sqlite3, struct, json, sys, math, time
import numpy as np
# GeoPackage (MTM) -> TopoJSON WGS84 pour data/carte_quaternaire.topojson
# Usage : python gpkg_vers_topojson.py entree.gpkg data/carte_quaternaire.topojson [tolerance_m=4] [lon0=-70.5] [table=carte_quaternaire]
#   lon0 : méridien central du fuseau MTM des données (-70.5 = MTM 7 / EPSG:2949 ; -73.5 = MTM 8 / EPSG:2950)
SRC=sys.argv[1]; OUT=sys.argv[2]; TOL=float(sys.argv[3]) if len(sys.argv)>3 else 4.0
LON0=float(sys.argv[4]) if len(sys.argv)>4 else -70.5
TABLE=sys.argv[5] if len(sys.argv)>5 else 'carte_quaternaire'
Q=0.5  # metres, snapping grid for topology
t0=time.time()
c=sqlite3.connect(SRC)
# Champs gardés : ceux de cette liste qui existent dans la table (CODE_CGC est obligatoire)
CANDIDATS=['CODE_CGC','AIRE_M2','NB_POLY','CODE','MAT_IRDA','REGLE_CGC','CHG_CGC','SOL1','IDENTIF']
cols=[r[1] for r in c.execute('pragma table_info("%s")'%TABLE)]
FIELDS=[f for f in CANDIDATS if f in cols]
try: GEOM=c.execute('select column_name from gpkg_geometry_columns where table_name=?',(TABLE,)).fetchone()[0]
except Exception: GEOM='Shape'
rows=c.execute('select "%s",'%GEOM+','.join('"%s"'%f for f in FIELDS)+' from "%s"'%TABLE).fetchall()

def parse(b):
    flags=b[3]; env=(flags>>1)&7; hl=8+[0,32,48,48,64,0,0,0][env]
    w=memoryview(b)[hl:]; off=0
    def geom(off):
        bo=w[off]; e='<' if bo==1 else '>'
        t=struct.unpack_from(e+'I',w,off+1)[0]%1000; off+=5
        polys=[]
        if t==6:
            n=struct.unpack_from(e+'I',w,off)[0]; off+=4
            for _ in range(n):
                p,off=geom(off); polys+=p
            return polys,off
        if t==3:
            nr=struct.unpack_from(e+'I',w,off)[0]; off+=4; rings=[]
            for _ in range(nr):
                np_=struct.unpack_from(e+'I',w,off)[0]; off+=4
                a=np.frombuffer(w,dtype=e+'f8',count=np_*2,offset=off).reshape(-1,2); off+=np_*16
                rings.append(a)
            return [rings],off
        raise ValueError(t)
    return geom(0)[0]

feats=[]   # list of (polys(list of rings as int tuples lists), props)
for r in rows:
    polys=parse(r[0]) if r[0] else []
    qp=[]
    for rings in polys:
        qr=[]
        for a in rings:
            q=np.round(a/Q).astype(np.int64)
            pts=[tuple(p) for p in q.tolist()]
            # dedupe consecutive
            d=[pts[0]]
            for p in pts[1:]:
                if p!=d[-1]: d.append(p)
            if d[0]!=d[-1]: d.append(d[0])
            if len(d)>=4: qr.append(d)
        if qr: qp.append(qr)
    feats.append((qp,r[1:]))
print('parsed',len(feats),time.time()-t0)

# junction detection: point is junction if its set of neighbours has >2 distinct points
from collections import defaultdict
nb=defaultdict(set)
for qp,_ in feats:
    for rings in qp:
        for d in rings:
            n=len(d)-1
            for i in range(n):
                p=d[i]; nb[p].add(d[i-1] if i>0 else d[n-1]); nb[p].add(d[i+1])
junc=set(p for p,s in nb.items() if len(s)>2)
del nb
print('junctions',len(junc),time.time()-t0)

def dp(pts,tol2):
    n=len(pts)
    if n<3: return pts
    keep=[False]*n; keep[0]=keep[-1]=True
    stack=[(0,n-1)]
    while stack:
        s,e=stack.pop()
        if e<=s+1: continue
        x1,y1=pts[s]; x2,y2=pts[e]; dx=x2-x1; dy=y2-y1; L=dx*dx+dy*dy
        best=-1; bi=-1
        for i in range(s+1,e):
            x,y=pts[i]
            if L==0: dd=(x-x1)**2+(y-y1)**2
            else:
                t=((x-x1)*dx+(y-y1)*dy)/L
                t=0 if t<0 else (1 if t>1 else t)
                px=x1+t*dx-x; py=y1+t*dy-y; dd=px*px+py*py
            if dd>best: best=dd; bi=i
        if best>tol2:
            keep[bi]=True; stack.append((s,bi)); stack.append((bi,e))
    return [p for p,k in zip(pts,keep) if k]

tol2=(TOL/Q)**2
arcs=[]; raws=[]; arcidx={}
def arc_id(seg):
    k=(seg[0],seg[-1],seg[1] if len(seg)>2 else None)
    kr=(seg[-1],seg[0],seg[-2] if len(seg)>2 else None)
    if k in arcidx: return arcidx[k]
    if kr in arcidx: return ~arcidx[kr]
    s=dp(seg,tol2)
    arcs.append(s); raws.append(seg); i=len(arcs)-1; arcidx[k]=i
    return i
out_geoms=[]
for qp,_ in feats:
    gp=[]
    for rings in qp:
        gr=[]
        for d in rings:
            ring=d[:-1]; n=len(ring)
            js=[i for i,p in enumerate(ring) if p in junc]
            if not js:
                # closed ring w/o junction: rotate to min point for canonical; split in two arcs
                m=min(range(n),key=lambda i:ring[i]); ring=ring[m:]+ring[:m]
                h=n//2
                js=[0,h] if n>=4 else [0]
            else:
                ring=ring[js[0]:]+ring[:js[0]]; js=[j-js[0] for j in js]
            ring=ring+[ring[0]]
            ids=[]
            for a,b in zip(js,js[1:]+[n]):
                ids.append(arc_id(ring[a:b+1]))
            gr.append(ids)
        gp.append(gr)
    out_geoms.append(gp)
fixed=0
for gp in out_geoms:
    for gr in gp:
        for ids in gr:
            n=sum(len(arcs[i if i>=0 else ~i])-1 for i in ids)
            if n<3:
                fixed+=1
                for i in ids: arcs[i if i>=0 else ~i]=raws[i if i>=0 else ~i]
print('restored rings',fixed)
del raws
print('arcs',len(arcs),'pts',sum(map(len,arcs)),time.time()-t0)

# reproject arcs MTM (fuseau LON0) -> lon/lat (GRS80 ~ WGS84)
a=6378137.0; f=1/298.257222101; e2=f*(2-f); k0=0.9999; lon0=math.radians(LON0); FE=304800.0
ep2=e2/(1-e2); e1=(1-math.sqrt(1-e2))/(1+math.sqrt(1-e2))
allp=np.array([p for s in arcs for p in s],dtype=np.float64)*Q
x=allp[:,0]-FE; y=allp[:,1]
M=y/k0; mu=M/(a*(1-e2/4-3*e2**2/64-5*e2**3/256))
phi1=mu+(3*e1/2-27*e1**3/32)*np.sin(2*mu)+(21*e1**2/16-55*e1**4/32)*np.sin(4*mu)+(151*e1**3/96)*np.sin(6*mu)+(1097*e1**4/512)*np.sin(8*mu)
C1=ep2*np.cos(phi1)**2; T1=np.tan(phi1)**2; N1=a/np.sqrt(1-e2*np.sin(phi1)**2); R1=a*(1-e2)/(1-e2*np.sin(phi1)**2)**1.5
D=x/(N1*k0)
lat=phi1-(N1*np.tan(phi1)/R1)*(D**2/2-(5+3*T1+10*C1-4*C1**2-9*ep2)*D**4/24+(61+90*T1+298*C1+45*T1**2-252*ep2-3*C1**2)*D**6/720)
lon=lon0+(D-(1+2*T1+C1)*D**3/6+(5-2*C1+28*T1-3*C1**2+8*ep2+24*T1**2)*D**5/120)/np.cos(phi1)
LON=np.round(np.degrees(lon)*1e5).astype(np.int64); LAT=np.round(np.degrees(lat)*1e5).astype(np.int64)
print('bbox',LON.min()/1e5,LAT.min()/1e5,LON.max()/1e5,LAT.max()/1e5)
# topojson with quantized delta arcs: transform scale 1e-5
tarcs=[]; k=0
for s in arcs:
    n=len(s); xs=LON[k:k+n]; ys=LAT[k:k+n]; k+=n
    dxs=np.diff(xs,prepend=0); dys=np.diff(ys,prepend=0)
    tarcs.append([[int(u),int(v)] for u,v in zip(dxs,dys)])
geoms=[]
for gp,(_,props) in zip(out_geoms,feats):
    if not gp: continue
    p={}
    for fn,v in zip(FIELDS,props):
        if v is None or v=='': continue
        if fn=='AIRE_HA': v=round(v,2)
        if fn=='AIRE_M2': v=int(round(v))
        p[fn]=v
    if len(gp)==1: geoms.append({"type":"Polygon","arcs":gp[0],"properties":p})
    else: geoms.append({"type":"MultiPolygon","arcs":gp,"properties":p})
topo={"type":"Topology","transform":{"scale":[1e-5,1e-5],"translate":[0,0]},
      "objects":{"carte":{"type":"GeometryCollection","geometries":geoms}},"arcs":tarcs}
json.dump(topo,open(OUT,'w'),separators=(',',':'))
import os; print('written',os.path.getsize(OUT)/1e6,'MB',time.time()-t0)
