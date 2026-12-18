' Kim Konusuyor? arayuzunu pencere acmadan arka planda baslatir.
' Windows acilisinda "Baslangic" klasorundeki kisayol bu dosyayi calistirir.
' Cikti ve hatalar: kod\arayuz.log
Set fso = CreateObject("Scripting.FileSystemObject")
root = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = root & "\kod"
cmd = "cmd /c set NO_BROWSER=1&& set PYTHONUNBUFFERED=1&& set PYTHONIOENCODING=utf-8&& """ & root & "\.venv\Scripts\python.exe"" app.py > arayuz.log 2>&1"
sh.Run cmd, 0, False
