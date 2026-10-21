param(
  [switch]$Quiet
)
# Shows the current public link for the AICall console and checks it is alive.
$ErrorActionPreference = 'Continue'

$docker = Get-Command docker -ErrorAction SilentlyContinue
if (-not $docker) {
  Write-Output "Docker is not available."
  exit 1
}

$container = 'aicall-tunnel'
$running = docker ps --filter "name=$container" --format "{{.Names}}"
if (-not $running) {
  Write-Output "Tunnel container is not running. Starting it."
  docker rm -f $container 2>&1 | Out-Null
  docker run -d --name $container --restart unless-stopped `
    cloudflare/cloudflared:latest tunnel --no-autoupdate `
    --url http://host.docker.internal:8010 | Out-Null
  Start-Sleep -Seconds 18
}

$url = $null
for ($i = 0; $i -lt 20 -and -not $url; $i++) {
  $m = docker logs $container 2>&1 | Select-String -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' | Select-Object -Last 1
  if ($m) { $url = $m.Matches[0].Value }
  if (-not $url) { Start-Sleep -Seconds 3 }
}

if (-not $url) {
  Write-Output "No tunnel URL yet. Check: docker logs $container"
  exit 1
}

Set-Content -Path (Join-Path $PSScriptRoot 'PUBLIC_URL.txt') -Value $url -Encoding ASCII

$status = 'unknown'
try {
  $r = Invoke-WebRequest -UseBasicParsing "$url/health" -TimeoutSec 20
  $status = $r.StatusCode
} catch {
  $status = "unreachable: $($_.Exception.Message)"
}

if (-not $Quiet) {
  Write-Output ""
  Write-Output "  Public console : $url"
  Write-Output "  Health         : $status"
  Write-Output "  Local          : http://localhost:8010/console"
  Write-Output ""
}
