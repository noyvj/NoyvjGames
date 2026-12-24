@echo off
rem One scheduled wake on Windows: the model named in resident\data\settings.json (fake if there is none), then sync.
cd /d "%~dp0..\.."
if not exist resident\data mkdir resident\data
py -3 -m resident.wake --provider settings --sync --quiet >> resident\data\schedule.log 2>&1
