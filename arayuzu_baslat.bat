@echo off
chcp 65001 >nul
cd /d "%~dp0kod"
set PYTHONUNBUFFERED=1
set NO_BROWSER=1
echo.
echo  Kim Konusuyor? arayuzu baslatiliyor, model yukleniyor (10-20 sn)...
echo  Hazir olunca tarayici kendiliginden acilacak.
echo  Acilmazsa tarayiciya su adresi yazin:  http://127.0.0.1:7860
echo  Kapatmak icin bu pencereyi kapatin.
echo.
rem Sunucu cevap verene kadar bekle, sonra varsayilan tarayicida ac
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for($i=0;$i -lt 120;$i++){try{Invoke-WebRequest 'http://127.0.0.1:7860' -UseBasicParsing -TimeoutSec 2 | Out-Null; Start-Process 'http://127.0.0.1:7860'; break}catch{Start-Sleep 1}}"
"%~dp0.venv\Scripts\python.exe" app.py
echo.
echo  Arayuz kapandi. Yukarida hata mesaji varsa Claude'a iletin.
pause
