# verify-task.ps1 - 防虚报自动验证脚本
# 用法: .\verify-task.ps1 -Files "file1","file2" -Services "http://localhost:8080/health" -Processes "node","python"
# 退出码: 0=全部通过, 1=有失败

param(
    [string[]]$Files = @(),
    [string[]]$Services = @(),
    [string[]]$Processes = @(),
    [string[]]$Contains = @()
)

$allPassed = $true
$results = @()

# 检查文件是否存在且非空
foreach ($f in $Files) {
    if (Test-Path $f) {
        $size = (Get-Item $f).Length
        if ($size -gt 0) {
            $results += "[OK] File exists: $f ($size bytes)"
        } else {
            $results += "[WARN] File exists but empty: $f"
            $allPassed = $false
        }
    } else {
        $results += "[FAIL] File not found: $f"
        $allPassed = $false
    }
}

# 检查服务是否可达
foreach ($svc in $Services) {
    try {
        $resp = Invoke-WebRequest -Uri $svc -TimeoutSec 5 -UseBasicParsing
        $results += "[OK] Service reachable: $svc (HTTP $($resp.StatusCode))"
    } catch {
        $results += "[FAIL] Service unreachable: $svc - $($_.Exception.Message)"
        $allPassed = $false
    }
}

# 检查进程是否运行
foreach ($proc in $Processes) {
    $p = Get-Process -Name $proc -ErrorAction SilentlyContinue
    if ($p) {
        $results += "[OK] Process running: $proc (PID: $($p.Id -join ', '))"
    } else {
        $results += "[FAIL] Process not running: $proc"
        $allPassed = $false
    }
}

# 检查文件内容是否包含期望文本
foreach ($item in $Contains) {
    $parts = $item -split "\|", 2
    if ($parts.Count -eq 2) {
        $filePath = $parts[0]
        $expected = $parts[1]
        if (Test-Path $filePath) {
            $content = Get-Content $filePath -Raw -Encoding UTF8
            if ($content -match [regex]::Escape($expected)) {
                $results += "[OK] Content match: $filePath contains '$expected'"
            } else {
                $results += "[FAIL] Content mismatch: $filePath does not contain '$expected'"
                $allPassed = $false
            }
        } else {
            $results += "[FAIL] File not found: $filePath"
            $allPassed = $false
        }
    }
}

# Output results
Write-Host ""
Write-Host "=== Anti-Hallucination Verification ===" -ForegroundColor Cyan
foreach ($r in $results) {
    if ($r -match "^\[OK\]") {
        Write-Host $r -ForegroundColor Green
    } elseif ($r -match "^\[WARN\]") {
        Write-Host $r -ForegroundColor Yellow
    } else {
        Write-Host $r -ForegroundColor Red
    }
}

if ($allPassed) {
    Write-Host ""
    Write-Host "[PASS] All verifications passed" -ForegroundColor Green
    exit 0
} else {
    Write-Host ""
    Write-Host "[FAIL] Verification failed - hallucination risk detected" -ForegroundColor Red
    exit 1
}
