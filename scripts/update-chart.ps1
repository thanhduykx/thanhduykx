# Copyright (c) Thanh Duy-Steve Author (@thanhduykx) - original contributions. https://github.com/thanhduykx
# Weekly refresh of the garden and the 3D contribution graph: pull, redraw, publish.
# Images go to the "render" branch, which is replaced by a single parentless commit
# every time, so old versions do not pile up in the repository.
# Started by the Windows scheduled task "GitHub Profile 3D Chart". Log: .git\chart-update.log
$repo = Split-Path -Parent $PSScriptRoot
$log = Join-Path $repo '.git\chart-update.log'
$images = 'garden.webp', 'contrib-3d-light.svg', 'contrib-3d-dark.svg'
$env:GIT_TERMINAL_PROMPT = '0'
$env:GCM_INTERACTIVE = 'never'

function Write-Log($text) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $text" | Out-File $log -Append -Encoding utf8
}

# Runs a command, returns its output, and stops the script if it fails.
function Invoke-Step($name, [scriptblock]$command) {
    $output = (& $command 2>&1 | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) {
        Write-Log "FAILED at ${name}: $output"
        exit 1
    }
    $output
}

Set-Location $repo
foreach ($tool in 'git', 'gh', 'python') {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { Write-Log "FAILED: $tool not found"; exit 1 }
}

$null = Invoke-Step 'switch' { git switch main }
$null = Invoke-Step 'pull' { git pull --ff-only }
foreach ($image in $images) { Remove-Item "build\$image" -ErrorAction Ignore }
$null = Invoke-Step 'draw chart' { python -B scripts/contrib3d.py }
$null = Invoke-Step 'draw garden' { python -B scripts/garden.py }

# Build the commit from a throwaway index, leaving the working tree alone.
$env:GIT_INDEX_FILE = Join-Path $repo '.git\render-index'
Remove-Item $env:GIT_INDEX_FILE -ErrorAction Ignore
foreach ($image in $images) {
    $blob = Invoke-Step "store $image" { git hash-object -w --no-filters "build/$image" }
    $null = Invoke-Step "index $image" { git update-index --add --cacheinfo "100644,$blob,$image" }
}
$tree = Invoke-Step 'tree' { git write-tree }
Remove-Item $env:GIT_INDEX_FILE -ErrorAction Ignore
Remove-Item Env:GIT_INDEX_FILE
$commit = Invoke-Step 'commit' { git commit-tree $tree -m 'Latest garden and 3D contribution graph' }
$null = Invoke-Step 'push' { git push --force origin "${commit}:refs/heads/render" }
Write-Log 'OK'
