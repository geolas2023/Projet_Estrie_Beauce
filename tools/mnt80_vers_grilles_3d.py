# Grilles de la page 3D à partir du MNT 10 m du projet (MNTtif1.tif, NAD83 UTM 19N) déjà moyenné à 80 m
# par tools/agreger_mnt_bigtiff.py. Grille de 150 m en MTM 7 sur l emprise de la carte, ombrage à 75 m.
# Usage : python tools/mnt80_vers_grilles_3d.py  (chemin du .npy à adapter en tête)
import numpy as np, json, math
from pyproj import Transformer
from PIL import Image
a=np.load('/mnt/user-data/uploads/MNT/_web3d/MNTtif1_moyenne80m_UTM19N.npy')
PX=10.0000144910*8; UX0=87647.3950294004-10.0000144910/2; UY1=5150963.4062448321+10.0000144910/2
W,S,E,N=-72.65,44.50,-70.30,46.21; P=150.0
m7=Transformer.from_crs(4326,2949,always_xy=True); g7=Transformer.from_crs(2949,4326,always_xy=True); u=Transformer.from_crs(2949,26919,always_xy=True)
cx,cy=m7.transform([W,E,E,W,(W+E)/2,(W+E)/2],[S,S,N,N,S,N])
X0,X1=math.floor(min(cx)/1000)*1000,math.ceil(max(cx)/1000)*1000; Y0,Y1=math.floor(min(cy)/1000)*1000,math.ceil(max(cy)/1000)*1000
nx,ny=int((X1-X0)/P),int((Y1-Y0)/P); X1,Y0=X0+nx*P,Y1-ny*P
def samp(k):
    xs=X0+(np.arange(nx*k)+0.5)*P/k; ys=Y1-(np.arange(ny*k)+0.5)*P/k
    gx,gy=np.meshgrid(xs,ys); ux,uy=u.transform(gx,gy)
    fi=(ux-UX0)/PX-0.5; fj=(UY1-uy)/PX-0.5
    i=np.floor(fi).astype(int); j=np.floor(fj).astype(int); ok=(i>=0)&(j>=0)&(i<a.shape[1]-1)&(j<a.shape[0]-1)
    i=np.clip(i,0,a.shape[1]-2); j=np.clip(j,0,a.shape[0]-2); ti=fi-i; tj=fj-j
    v=(a[j,i]*(1-ti)+a[j,i+1]*ti)*(1-tj)+(a[j+1,i]*(1-ti)+a[j+1,i+1]*ti)*tj
    nn=a[np.clip(np.round(fj).astype(int),0,a.shape[0]-1),np.clip(np.round(fi).astype(int),0,a.shape[1]-1)]
    v=np.where(np.isnan(v),nn,v); v[~ok]=np.nan
    lon,lat=g7.transform(gx,gy); v[(lon<W)|(lon>E)|(lat<S)|(lat>N)]=np.nan
    return v
mnt=samp(1); print('grille',nx,ny,np.nanmin(mnt),np.nanmax(mnt),np.isnan(mnt).mean())
out='data/3d/'
np.where(np.isfinite(mnt),np.round(mnt*10),-32768).astype('<i2').tofile(out+'mnt_40m.i16')
h=samp(2); hf=np.where(np.isfinite(h),h,np.nanmedian(h)); gy_,gx_=np.gradient(hf,P/2)
az,alt=math.radians(315),math.radians(45); pente=np.arctan(np.hypot(gx_,gy_)*1.5); asp=np.arctan2(-gx_,gy_)
o=np.clip((np.sin(alt)*np.cos(pente)+np.cos(alt)*np.sin(pente)*np.cos(az-asp))*255,0,255).astype(np.uint8); o[np.isnan(h)]=235
Image.fromarray(o).save(out+'ombrage.jpg',quality=85)
lo,la=g7.transform([X0,X1,X0,X1],[Y1,Y1,Y0,Y0]); v=mnt[np.isfinite(mnt)]
meta={"nx":nx,"ny":ny,"pixel":P,"bornes":[X0,Y0,X1,Y1],"epsg":2949,"proj":{"nom":"MTM7","lon0":-70.5,"k0":0.9999,"x0":304800},
 "coins_lonlat":{"no":[lo[0],la[0]],"ne":[lo[1],la[1]],"so":[lo[2],la[2]],"se":[lo[3],la[3]]},
 "echelle":0.1,"nodata":-32768,"texture":"ombrage.jpg","stats":{"mnt_min":float(v.min()),"mnt_max":float(v.max())},
 "source":"MNT 10 m du projet (MNTtif1.tif, modèle 3D INRS 2021), moyenne à 80 m puis grille de 150 m en MTM 7"}
json.dump(meta,open(out+'meta.json','w'),ensure_ascii=False,indent=1)
im=Image.open(out+'ombrage.jpg'); im.thumbnail((800,800)); im.save('/tmp/omb2.jpg')
