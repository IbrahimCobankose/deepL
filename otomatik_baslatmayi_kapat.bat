@echo off
chcp 65001 >nul
echo.
echo  Kim Konusuyor? arayuzu: otomatik baslatma kapatiliyor
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0baslatma\otomatik.ps1" -Kaldir
echo.
pause
