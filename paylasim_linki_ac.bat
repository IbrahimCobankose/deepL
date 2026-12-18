@echo off
chcp 65001 >nul
cd /d "%~dp0kod"
echo.
echo  Kim Konusuyor? arayuzu INTERNETE ACILIYOR (herkese acik gecici link)
echo  Model yukleniyor ve link olusturuluyor, 20-40 sn surebilir...
echo.
rem Arka planda calisan yerel arayuz varsa durdur (ayni port kullaniliyor)
powershell -NoProfile -Command "$c = Get-NetTCPConnection -LocalPort 7860 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1; if ($c) { $p = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $c.OwningProcess); if ($p.CommandLine -like '*app.py*') { Stop-Process -Id $p.ProcessId -Force; Start-Sleep 2 } }"
rem Link hazir olunca tarayicida ac
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "$f = '%~dp0kod\paylasim_linki.txt'; Remove-Item $f -ErrorAction SilentlyContinue; for($i=0;$i -lt 120;$i++){ if (Test-Path $f) { Start-Process ((Get-Content $f -Raw).Trim()); break }; Start-Sleep 1 }"
set SHARE=1
set NO_BROWSER=1
set PYTHONUNBUFFERED=1
"%~dp0.venv\Scripts\python.exe" app.py
echo.
echo  Arayuz kapandi, paylasim linki artik calismiyor.
pause
