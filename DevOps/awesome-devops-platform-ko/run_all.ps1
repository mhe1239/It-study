$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
Set-Location $root
$env:PYTHONIOENCODING = 'utf-8'

function Step($name, $cmd) {
    Write-Host "== $name"
    & python @cmd
    if ($LASTEXITCODE -ne 0) { throw "$name failed (exit $LASTEXITCODE)" }
}

Step '01 split'        @('scripts/01_split.py')
Step 'sample translate (2)'   @('scripts/02_translate.py', '--limit', '2')
Step 'sample verify'      @('scripts/03_verify.py', '--retranslate')
if (Test-Path work/failed_report.md) { throw 'sample verify failed: see work/failed_report.md' }
Step 'translate all'      @('scripts/02_translate.py', '--workers', '4')
Step 'verify all'      @('scripts/03_verify.py', '--retranslate')
Step 'merge'           @('scripts/04_merge.py')

$gitRoot = (git rev-parse --show-toplevel).Trim()
git -C $gitRoot add -- 'DevOps/awesome-devops-platform-ko' .gitignore
git -C $gitRoot diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    git -C $gitRoot commit -m 'docs: add Korean translation of awesome-devops-platform'
    git -C $gitRoot push -u origin main
}
if (Test-Path work/failed_report.md) { Write-Host 'failed chunks: work/failed_report.md' }
Write-Host 'done'
