# Reprise : nodata des feuillets normalisé (-3.4e38 vs -9999), nouvelle mosaïque MNT, nouveau tuilage, relief ombré 1 m.
$r = 'I:\PROJET_ESTRIE_BEAUCE\LIDAR'; $mos = "$r\03_Mosaiques"; $web = "$r\04_Tuiles_web"
function Log($m) { $l = "{0:yyyy-MM-dd HH:mm:ss}  {1}" -f (Get-Date), $m; Add-Content -Encoding utf8 "$r\scripts\pipeline.log" $l }
function O4W($cmd) { cmd /c "call C:\OSGeo4W\bin\o4w_env.bat >nul && $cmd" }
$py = "$r\scripts\py.cmd -P -s"

Log 'reprise : normalisation du nodata des feuillets MNT'
cmd /c "$py $r\scripts\normaliser_nodata.py >> $r\scripts\normaliser_nodata.log 2>&1"
Get-ChildItem "$r\01_MNT_vrt\*" -Include *.vrt, *.tif | % FullName | Set-Content -Encoding ascii "$r\scripts\liste_mnt.txt"
Log ("{0} feuillets normalisés" -f (Get-Content "$r\scripts\liste_mnt.txt").Count)

$m1 = "$mos\MNT_LiDAR_1m_EstrieBeauce_MTM7.tif"
Log 'mosaïque MNT 1 m (v2) : début'
$co = '-of COG -co COMPRESS=DEFLATE -co PREDICTOR=YES -co BIGTIFF=YES -co NUM_THREADS=ALL_CPUS -co OVERVIEW_RESAMPLING=AVERAGE -wo NUM_THREADS=ALL_CPUS -multi -wm 2048 --config GDAL_CACHEMAX 4096'
O4W "gdalwarp -overwrite -t_srs EPSG:2949 -tr 1 1 -tap -r bilinear -dstnodata -9999 $co --optfile $r\scripts\liste_mnt.txt $m1.part.tif"
if ($LASTEXITCODE -ne 0) { Log "mosaïque MNT v2 : ERREUR $LASTEXITCODE"; exit 1 }
Remove-Item $m1 -Force -ErrorAction SilentlyContinue; Move-Item "$m1.part.tif" $m1; Log 'mosaïque MNT 1 m (v2) : terminée'

Log 'tuilage web (v2) : début'
Remove-Item "$web\*" -Force -ErrorAction SilentlyContinue
cmd /c "$py $r\scripts\tuiler_lidar.py $m1 $web 8 17 7"
if (Test-Path "$web\info.json") { Log 'tuilage web (v2) : terminé' } else { Log 'tuilage web (v2) : ERREUR'; exit 1 }

$o = "$mos\MNT_Ombre_multidir_1m_EstrieBeauce_MTM7.tif"
Log 'relief ombré 1 m multidirectionnel : début'
O4W "gdaldem hillshade -multidirectional -alt 45 -compute_edges -of COG -co COMPRESS=DEFLATE -co PREDICTOR=YES -co BIGTIFF=YES -co NUM_THREADS=ALL_CPUS -co OVERVIEW_RESAMPLING=AVERAGE --config GDAL_CACHEMAX 4096 $m1 $o.part.tif"
if ($LASTEXITCODE -eq 0) { Move-Item "$o.part.tif" $o -Force; Log 'relief ombré 1 m : terminé' } else { Log "relief ombré 1 m : ERREUR $LASTEXITCODE" }
Log 'PIPELINE V2 TERMINÉ'
