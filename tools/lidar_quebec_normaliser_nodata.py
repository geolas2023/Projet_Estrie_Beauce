# Certains feuillets MNT marquent leurs marges avec -3.4e38 (float min) au lieu du nodata déclaré -9999.
# Ce script écrit, pour chaque feuillet, un VRT qui déclare le bon nodata, pour que la mosaïque ignore ces marges.
# Si un feuillet contient les deux valeurs, on écrit un GeoTIFF corrigé (-3.4e38 -> -9999).
import glob, os, sys, numpy as np
from osgeo import gdal
gdal.UseExceptions()
r = r'I:\PROJET_ESTRIE_BEAUCE\LIDAR'
out = os.path.join(r, '01_MNT_vrt'); os.makedirs(out, exist_ok=True)
FMIN = -3.4028234663852886e+38
for f in sorted(glob.glob(os.path.join(r, '01_MNT_tuiles', '*.tif'))):
    name = os.path.splitext(os.path.basename(f))[0]
    dst = os.path.join(out, name + '.vrt')
    if os.path.exists(dst) or os.path.exists(dst[:-4] + '.tif'):
        continue
    ds = gdal.Open(f); b = ds.GetRasterBand(1)
    n9 = 0; nf = 0; bx, by = 4096, 4096
    for y in range(0, ds.RasterYSize, by):
        a = b.ReadAsArray(0, y, ds.RasterXSize, min(by, ds.RasterYSize - y))
        n9 += int((a == -9999).sum()); nf += int((a < -1e30).sum())
    if nf and n9:
        a = b.ReadAsArray(); a[a < -1e30] = -9999
        t = gdal.GetDriverByName('GTiff').Create(dst[:-4] + '.tif', ds.RasterXSize, ds.RasterYSize, 1, gdal.GDT_Float32,
                                                 ['TILED=YES', 'COMPRESS=DEFLATE', 'PREDICTOR=3', 'BIGTIFF=YES'])
        t.SetGeoTransform(ds.GetGeoTransform()); t.SetProjection(ds.GetProjection())
        t.GetRasterBand(1).WriteArray(a); t.GetRasterBand(1).SetNoDataValue(-9999); t = None
        mode = 'corrigé (deux valeurs)'
    elif nf:
        gdal.Translate(dst, ds, format='VRT', noData=FMIN); mode = 'nodata = -3.4e38'
    else:
        gdal.Translate(dst, ds, format='VRT', noData=-9999); mode = 'nodata = -9999'
    print(name, mode, 'n9999=%d nfmin=%d' % (n9, nf), flush=True)
