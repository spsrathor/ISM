Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")

Dim repoRoot, pythonExe, scriptPath, cmd

repoRoot = FSO.GetParentFolderName(WScript.ScriptFullName)
pythonExe = repoRoot & "\.venv\Scripts\pythonw.exe"
scriptPath = repoRoot & "\ism\src\main.py"

If Not FSO.FileExists(pythonExe) Then
    MsgBox "Virtual environment not found. Create it with: python -m venv .venv", vbExclamation, "Internet Speed Meter"
    WScript.Quit 1
End If

cmd = """" & pythonExe & """ """ & scriptPath & """"
WshShell.CurrentDirectory = repoRoot & "\ism\src"
WshShell.Run cmd, 0

Set WshShell = Nothing
Set FSO = Nothing
