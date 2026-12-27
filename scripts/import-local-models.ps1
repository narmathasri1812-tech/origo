# Start scripts/start-local-ai.ps1 first. This script never changes credentials.
$ErrorActionPreference = 'Stop'
$folder = Join-Path (Split-Path $PSScriptRoot -Parent) '.local-ai'
New-Item -ItemType Directory -Force -Path $folder | Out-Null
$binary = Join-Path $folder 'ollama\ollama.exe'
if (!(Test-Path -LiteralPath $binary)) {
    $binary = (Get-Command ollama.exe -ErrorAction Stop).Source
}
$env:OLLAMA_HOST = '127.0.0.1:11437'
$env:OLLAMA_NO_CLOUD = '1'
$null = Invoke-RestMethod 'http://127.0.0.1:11437/api/version' -TimeoutSec 5
$weights = Join-Path $folder 'Qwen3-0.6B-Q4_K_M.gguf'
if (!(Test-Path -LiteralPath $weights)) {
    curl.exe -fsSL --retry 2 -o $weights 'https://huggingface.co/unsloth/Qwen3-0.6B-GGUF/resolve/main/Qwen3-0.6B-Q4_K_M.gguf'
    if ($LASTEXITCODE) { throw 'Could not download Qwen weights.' }
}
if ((Get-FileHash -LiteralPath $weights -Algorithm SHA256).Hash -ne 'ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a') {
    throw 'Qwen checksum mismatch. Inspect the downloaded weights before proceeding.'
}
$recipe = Join-Path $folder 'Modelfile'
Set-Content -LiteralPath $recipe -Encoding ascii -Value 'FROM ./Qwen3-0.6B-Q4_K_M.gguf'
& $binary create projectpath-qwen:0.6b -f $recipe
if ($LASTEXITCODE) { throw 'Could not register Qwen.' }
& $binary pull all-minilm:22m
if ($LASTEXITCODE) { throw 'Could not download MiniLM.' }
& $binary list
