# Chaîne complète : attendre/valider les téléchargements, mosaïquer (COG MTM 7), tuiler (PMTiles).
# Chaque étape est sautée si son résultat existe déjà : on peut relancer le script sans perte.
$ErrorActionPreference = 'Continue'
$r = 'I:\PROJET_ESTRIE_BEAUCE\LIDAR'
$mos = "$r\03_Mosaiques"; $web = "$r\04_Tuiles_web"
New-Item -ItemType Directory -Force $mos, $web | Out-Null
function Log($m) { $l = "{0:yyyy-MM-dd HH:mm:ss}  {1}" -f (Get-Date), $m; $l; Add-Content -Encoding utf8 "$r\scripts\pipeline.log" $l }
function O4W($cmd) { cmd /c "call C:\OSGeo4W\bin\o4w_env.bat >nul && $cmd" }

# 1. téléchargements : attendre la fin des curl, vérifier les tailles, relancer au besoin
for ($pass = 0; $pass -lt 4; $pass++) {
    while (Get-Process curl -ErrorAction SilentlyContinue) { Start-Sleep 60 }
    $lines = Get-Content "$r\scripts\liste_curl.txt"; $bad = 0
    for ($i = 0; $i -lt $lines.Count; $i += 2) {
        $url = ($lines[$i] -split '"')[1]; $out = (($lines[$i + 1] -split '"')[1]) -replace '/', '\'
        $h = curl.exe -sI -m 60 $url | Select-String 'Content-Length:\s*(\d+)'
        $want = if ($h) { [int64]$h.Matches[0].Groups[1].Value } else { -1 }
        $have = if (Test-Path $out) { (Get-Item $out).Length } else { 0 }
        if ($want -gt 0 -and $have -ne $want) { $bad++; Log "incomplet : $out ($have / $want)" }
    }
    Log "vérification $pass : $bad fichier(s) incomplet(s)"
    if ($bad -eq 0) { break }
    & "$r\scripts\telecharger.ps1" -N 6; Start-Sleep 30
}

# 2. mosaïques COG en MTM 7 (EPSG:2949), avec aperçus
$co = '-of COG -co COMPRESS=DEFLATE -co PREDICTOR=YES -co BIGTIFF=YES -co NUM_THREADS=ALL_CPUS -co OVERVIEW_RESAMPLING=AVERAGE -wo NUM_THREADS=ALL_CPUS -multi -wm 2048 --config GDAL_CACHEMAX 4096'
$m1 = "$mos\MNT_LiDAR_1m_EstrieBeauce_MTM7.tif"
if (-not (Test-Path $m1)) {
    Log 'mosaïque MNT 1 m : début'
    Get-ChildItem "$r\01_MNT_tuiles\*.tif" | % FullName | Set-Content -Encoding ascii "$r\scripts\liste_mnt.txt"
    O4W "gdalwarp -t_srs EPSG:2949 -tr 1 1 -tap -r bilinear -srcnodata -9999 -dstnodata -9999 $co --optfile $r\scripts\liste_mnt.txt $m1.part.tif"
    if ($LASTEXITCODE -eq 0) { Move-Item "$m1.part.tif" $m1; Log 'mosaïque MNT 1 m : terminée' } else { Log "mosaïque MNT : ERREUR $LASTEXITCODE"; exit 1 }
}
$m2 = "$mos\MNT_Ombre_LiDAR_2m_EstrieBeauce_MTM7.tif"
if (-not (Test-Path $m2)) {
    Log 'mosaïque relief ombré 2 m : début'
    Get-ChildItem "$r\02_Ombre_tuiles\*.tif" | % FullName | Set-Content -Encoding ascii "$r\scripts\liste_ombre.txt"
    O4W "gdalwarp -t_srs EPSG:2949 -tr 2 2 -tap -r bilinear -srcnodata 0 -dstnodata 0 $co --optfile $r\scripts\liste_ombre.txt $m2.part.tif"
    if ($LASTEXITCODE -eq 0) { Move-Item "$m2.part.tif" $m2; Log 'mosaïque relief ombré : terminée' } else { Log "mosaïque ombre : ERREUR $LASTEXITCODE" }
}

# 3. tuiles web PMTiles (relief multidirectionnel 1 m + MNT en couleurs), zooms 8 à 17
if (-not (Test-Path "$web\info.json")) {
    Log 'tuilage web : début'
    cmd /c "$r\scripts\py.cmd -P -s $r\scripts\tuiler_lidar.py $m1 $web 8 17 7"
    if (Test-Path "$web\info.json") { Log 'tuilage web : terminé' } else { Log 'tuilage web : ERREUR'; exit 1 }
}
Log 'PIPELINE TERMINÉ'
