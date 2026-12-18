@echo off
chcp 65001 >nul
echo.
echo  Kim Konusuyor? arayuzu: otomatik baslatma aciliyor
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0baslatma\otomatik.ps1"
echo.
echo  Bundan sonra bilgisayari actiginizda sadece su adrese gidin:  http://127.0.0.1:7860
echo  (acilistan sonra hazir olmasi 20-30 sn surebilir)
echo.
pause
