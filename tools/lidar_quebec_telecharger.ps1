# Telecharge les tuiles MNT et MNT_Ombre (Foret ouverte / MRNF) en N processus curl paralleles.
# Relancer ce script reprend les fichiers incomplets (-C -).
param([int]$N = 6)
$r = 'I:\PROJET_ESTRIE_BEAUCE\LIDAR'
$lines = Get-Content "$r\scripts\liste_curl.txt"
$pairs = for ($i = 0; $i -lt $lines.Count; $i += 2) { ,@($lines[$i], $lines[$i + 1]) }
for ($k = 0; $k -lt $N; $k++) {
    $chunk = for ($j = $k; $j -lt $pairs.Count; $j += $N) { $pairs[$j][0]; $pairs[$j][1] }
    $f = "$r\scripts\liste_curl_$k.txt"
    $chunk | Set-Content -Encoding ascii $f
    Start-Process -WindowStyle Hidden -FilePath curl.exe -ArgumentList @('-s','-S','-C','-','--retry','8','--retry-delay','10','--retry-all-errors','-K',$f,'--stderr',"$r\scripts\curl_$k.log")
}
