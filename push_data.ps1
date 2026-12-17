# PC에서 혜택을 받아 GitHub의 data 브랜치(기록 없이 한 커밋)로 올려요.
# GitHub 쪽 수집이 실패하면 매일 갱신 작업이 이 데이터를 대신 써요.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$py  = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$git = "C:\Program Files\Git\cmd\git.exe"
$env:PYTHONIOENCODING = "utf-8"; $env:GCM_INTERACTIVE = "never"
& $py -u collect.py
if ($LASTEXITCODE -ne 0) { throw "수집 실패" }
$tmp = Join-Path $env:TEMP "maeil-jiwon-data"
if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
New-Item -ItemType Directory $tmp | Out-Null
Copy-Item site\data\* $tmp -Recurse
Push-Location $tmp
& $git init -q -b data
& $git add .
& $git -c user.name=byejun -c user.email=byejun@users.noreply.github.com commit -q -m "데이터 $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
& $git push -q -f https://github.com/byejun/maeil-jiwon.git data
Pop-Location
Remove-Item -Recurse -Force $tmp
Write-Output "data 브랜치 올림 완료"
