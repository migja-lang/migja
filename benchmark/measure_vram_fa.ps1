# Runs measure_vram.py against a temporary second Ollama server (port 11435) with
# flash attention and 8-bit KV cache, without changing the user's main Ollama setup.
param([string[]]$Models = @('qwen3-coder:30b', 'qwen3:8b'))

$root = Split-Path $PSScriptRoot -Parent
# Make sure the main server holds no model in VRAM.
foreach ($m in $Models) {
    try { Invoke-RestMethod -Uri http://127.0.0.1:11434/api/generate -Method Post -ContentType 'application/json' -Body (@{ model = $m; keep_alive = 0; prompt = '' } | ConvertTo-Json) -TimeoutSec 60 | Out-Null } catch {}
}
Start-Sleep 3

$env:OLLAMA_HOST = '127.0.0.1:11435'
$env:OLLAMA_FLASH_ATTENTION = '1'
$env:OLLAMA_KV_CACHE_TYPE = 'q8_0'
$srv = Start-Process -FilePath ollama -ArgumentList 'serve' -PassThru -WindowStyle Hidden `
    -RedirectStandardError "$env:TEMP\ollama-fa-serve.log" -RedirectStandardOutput "$env:TEMP\ollama-fa-serve.out"
try {
    $ok = $false
    for ($i = 0; $i -lt 30; $i++) {
        try { Invoke-RestMethod http://127.0.0.1:11435/api/version -TimeoutSec 2 | Out-Null; $ok = $true; break } catch { Start-Sleep 1 }
    }
    if (-not $ok) { throw 'temporary Ollama server did not start' }
    $env:MEASURE_OLLAMA_URL = 'http://127.0.0.1:11435'
    $env:MEASURE_TAG = 'fa-q8kv'
    python (Join-Path $root 'benchmark\measure_vram.py') --models @Models
}
finally {
    Stop-Process -Id $srv.Id -Force -ErrorAction SilentlyContinue
    Get-Process -Name 'llama-server', 'ollama_llama_server' -ErrorAction SilentlyContinue |
        Where-Object { $_.StartTime -ge $srv.StartTime } | Stop-Process -Force -ErrorAction SilentlyContinue
}
