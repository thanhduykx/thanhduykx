# Weekly refresh of the garden and the 3D contribution graph: pull, redraw, commit, push.
# Started by the Windows scheduled task "GitHub Profile 3D Chart". Log: .git\chart-update.log
$repo = Split-Path -Parent $PSScriptRoot
$log = Join-Path $repo '.git\chart-update.log'
$charts = 'assets/contrib-3d-light.svg', 'assets/contrib-3d-dark.svg', 'assets/garden-light.svg', 'assets/garden-dark.svg'
$env:GIT_TERMINAL_PROMPT = '0'
$env:GCM_INTERACTIVE = 'never'

function Write-Log($text) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $text" | Out-File $log -Append -Encoding utf8
}

function Invoke-Step($name, [scriptblock]$command) {
    $output = & $command 2>&1 | Out-String
    if ($LASTEXITCODE -ne 0) {
        Write-Log "FAILED at ${name}: $($output.Trim())"
        exit 1
    }
}

Set-Location $repo
foreach ($tool in 'git', 'gh', 'python') {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { Write-Log "FAILED: $tool not found"; exit 1 }
}

Invoke-Step 'switch' { git switch main }
Invoke-Step 'pull' { git pull --ff-only }
Invoke-Step 'draw chart' { python -B scripts/contrib3d.py }
Invoke-Step 'draw garden' { python -B scripts/garden.py }
Invoke-Step 'add' { git add -- $charts }
git diff --cached --quiet -- $charts
if ($LASTEXITCODE -ne 0) {
    Invoke-Step 'commit' { git commit -m 'Update garden and 3D contribution graph' -- $charts }
}
Invoke-Step 'push' { git push origin main }
Write-Log 'OK'
