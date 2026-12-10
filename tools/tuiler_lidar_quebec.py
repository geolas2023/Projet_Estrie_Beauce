# Tuilage web (PMTiles, WebP) du MNT LiDAR 1 m : relief ombré multidirectionnel + MNT en couleurs hypsométriques.
# Lit la mosaïque COG (avec aperçus) et écrit deux fichiers PMTiles prêts pour Cloudflare R2.
# Usage : py.cmd -P -s tuiler_lidar.py MOSAIQUE.tif DOSSIER_SORTIE [zmin] [zmax] [processus]
import math, os, sys, time, json
from multiprocessing import Pool
import numpy as np
from osgeo import gdal, osr
gdal.UseExceptions()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pmtiles_writer import PMTilesWriter

R = 6378137.0
ORIG = math.pi * R
META = 8          # métatuile = 8 x 8 tuiles de 256 px
QUALITE = 80
# rampe hypsométrique adaptée à l'Estrie et la Beauce (≈ 30 à 1200 m)
RAMPE = [(20, '#1a9850'), (150, '#66bd63'), (250, '#a6d96a'), (350, '#d9ef8b'), (450, '#fee08b'),
         (600, '#fdae61'), (750, '#f46d43'), (900, '#a50026'), (1200, '#f7f7f7')]
_rv = np.array([v for v, _ in RAMPE], dtype=np.float32)
_rc = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for _, c in RAMPE], dtype=np.float32)

SRC = None


def init(path):
    global SRC
    gdal.SetCacheMax(512 * 1024 * 1024)
    SRC = gdal.Open(path)


def tile_bounds(z, x, y):
    s = 2 * ORIG / (1 << z)
    return (-ORIG + x * s, ORIG - (y + 1) * s, -ORIG + (x + 1) * s, ORIG - y * s)


def lonlat_to_tile(z, lon, lat):
    n = 1 << z
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    return min(max(x, 0), n - 1), min(max(y, 0), n - 1)


def hillshade(dem, px, zf):
    """Relief multidirectionnel (4 azimuts pondérés par l'orientation), dem avec 1 px de marge."""
    a = dem
    dzdx = ((a[:-2, 2:] + 2 * a[1:-1, 2:] + a[2:, 2:]) - (a[:-2, :-2] + 2 * a[1:-1, :-2] + a[2:, :-2])) / (8 * px)
    dzdy = ((a[2:, :-2] + 2 * a[2:, 1:-1] + a[2:, 2:]) - (a[:-2, :-2] + 2 * a[:-2, 1:-1] + a[:-2, 2:])) / (8 * px)
    dzdx *= zf; dzdy *= zf
    slope = np.arctan(np.hypot(dzdx, dzdy))
    aspect = np.arctan2(dzdy, -dzdx)
    alt = math.radians(45)
    tot = np.zeros_like(slope); wsum = np.zeros_like(slope)
    for az in (225, 270, 315, 360):
        azr = math.radians(360 - az + 90)
        hs = math.sin(alt) * np.cos(slope) + math.cos(alt) * np.sin(slope) * np.cos(azr - aspect)
        w = np.sin(aspect - math.radians(az - 90)) ** 2 + 0.05
        tot += w * hs; wsum += w
    # terrain plat = gris moyen (128), contraste accentué pour la superposition sur la géologie
    return np.clip(0.5 + (tot / wsum - math.sin(alt)) * 1.8, 0, 1)


def encode(rgba):
    h, w, _ = rgba.shape
    mem = gdal.GetDriverByName('MEM').Create('', w, h, 4, gdal.GDT_Byte)
    for i in range(4):
        mem.GetRasterBand(i + 1).WriteArray(rgba[:, :, i])
    p = '/vsimem/t_%d.webp' % os.getpid()
    gdal.GetDriverByName('WEBP').CreateCopy(p, mem, options=['QUALITY=%d' % QUALITE])
    f = gdal.VSIFOpenL(p, 'rb'); gdal.VSIFSeekL(f, 0, 2); n = gdal.VSIFTellL(f); gdal.VSIFSeekL(f, 0, 0)
    data = gdal.VSIFReadL(1, n, f); gdal.VSIFCloseL(f); gdal.Unlink(p)
    return data


def job(args):
    z, mx, my, nx, ny = args
    b0 = tile_bounds(z, mx, my + ny - 1); b1 = tile_bounds(z, mx + nx - 1, my)
    res = 2 * ORIG / (256 << z)
    W, H = 256 * nx, 256 * ny
    ds = gdal.Warp('', SRC, format='MEM', dstSRS='EPSG:3857',
                   outputBounds=(b0[0] - res, b0[1] - res, b1[2] + res, b1[3] + res), width=W + 2, height=H + 2,
                   resampleAlg='bilinear', srcNodata=-9999, dstNodata=np.nan, outputType=gdal.GDT_Float32,
                   multithread=False)
    dem = ds.GetRasterBand(1).ReadAsArray().astype(np.float32); ds = None
    valid = np.isfinite(dem)
    if not valid[1:-1, 1:-1].any():
        return z, []
    # combler les trous (marges) par la valeur voisine pour éviter des bords noirs dans le relief
    fill = np.where(valid, dem, np.nanmean(dem[valid]))
    lat = math.degrees(math.atan(math.sinh(((b0[1] + b1[3]) / 2) / R)))
    px = res * math.cos(math.radians(lat))
    zf = 1.0 + max(0, 15 - z) * 0.35   # légère exagération aux petits zooms
    hs = (hillshade(fill, px, zf) * 255).astype(np.uint8)
    core = dem[1:-1, 1:-1]; ok = valid[1:-1, 1:-1]
    alpha = np.where(ok, 255, 0).astype(np.uint8)
    # MNT en couleurs
    e = np.where(ok, core, _rv[0])
    rgb = np.stack([np.interp(e, _rv, _rc[:, i]) for i in range(3)], axis=-1).astype(np.uint8)
    out = []
    for ix in range(nx):
        for iy in range(ny):
            sl = (slice(iy * 256, iy * 256 + 256), slice(ix * 256, ix * 256 + 256))
            a = alpha[sl]
            if not a.any():
                continue
            g = hs[sl]
            t_hs = encode(np.dstack([g, g, g, a]))
            t_mnt = encode(np.dstack([rgb[sl], a]))
            out.append((mx + ix, my + iy, t_hs, t_mnt))
    return z, out


def main():
    src, outdir = sys.argv[1], sys.argv[2]
    zmin = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    zmax = int(sys.argv[4]) if len(sys.argv) > 4 else 17
    nproc = int(sys.argv[5]) if len(sys.argv) > 5 else 6
    os.makedirs(outdir, exist_ok=True)
    ds = gdal.Open(src); gt = ds.GetGeoTransform()
    srs = osr.SpatialReference(wkt=ds.GetProjection()); srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    wgs = osr.SpatialReference(); wgs.ImportFromEPSG(4326); wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    ct = osr.CoordinateTransformation(srs, wgs)
    xs = [gt[0], gt[0] + gt[1] * ds.RasterXSize]; ys = [gt[3], gt[3] + gt[5] * ds.RasterYSize]
    pts = [ct.TransformPoint(x, y)[:2] for x in xs for y in ys]
    w = min(p[0] for p in pts); e = max(p[0] for p in pts); s = min(p[1] for p in pts); n = max(p[1] for p in pts)
    ds = None
    bounds = (round(w, 6), round(s, 6), round(e, 6), round(n, 6))
    jobs = []
    for z in range(zmin, zmax + 1):
        x0, y0 = lonlat_to_tile(z, w, n); x1, y1 = lonlat_to_tile(z, e, s)
        for mx in range(x0, x1 + 1, META):
            for my in range(y0, y1 + 1, META):
                jobs.append((z, mx, my, min(META, x1 - mx + 1), min(META, y1 - my + 1)))
    print('Emprise', bounds, '-', len(jobs), 'métatuiles, zooms', zmin, 'à', zmax, flush=True)
    whs = PMTilesWriter(os.path.join(outdir, 'relief_lidar.pmtiles'), 'webp')
    wmn = PMTilesWriter(os.path.join(outdir, 'mnt_lidar.pmtiles'), 'webp')
    t0 = time.time(); nt = 0; prog = os.path.join(outdir, 'progression.txt')
    with Pool(nproc, initializer=init, initargs=(src,)) as pool:
        for i, (z, out) in enumerate(pool.imap_unordered(job, jobs, chunksize=1)):
            for x, y, a, b in out:
                whs.add(z, x, y, a); wmn.add(z, x, y, b); nt += 1
            if i % 50 == 0 or i == len(jobs) - 1:
                el = time.time() - t0; rest = el / (i + 1) * (len(jobs) - i - 1)
                msg = '%d/%d métatuiles, %d tuiles, %.0f min écoulées, ~%.0f min restantes' % (i + 1, len(jobs), nt, el / 60, rest / 60)
                print(msg, flush=True); open(prog, 'w', encoding='utf-8').write(msg)
    meta = {'attribution': 'LiDAR © MRNF Québec (Forêt ouverte) · PACES Estrie-Beauce · GeoLAS (UQAM)', 'format': 'webp'}
    o1 = whs.finalize(bounds, dict(meta, name='Relief ombré LiDAR 1 m'))
    o2 = wmn.finalize(bounds, dict(meta, name='MNT LiDAR 1 m', rampe=RAMPE))
    info = {'bounds': list(bounds), 'minzoom': zmin, 'maxzoom': zmax, 'tuiles': nt,
            'relief_octets': o1, 'mnt_octets': o2, 'rampe': RAMPE}
    json.dump(info, open(os.path.join(outdir, 'info.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('Terminé', info, flush=True)


if __name__ == '__main__':
    main()
