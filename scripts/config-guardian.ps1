#requires -Version 5.1
<#
  Codex Config Guardian v2 - version-aware hybrid protection
  - Version UNCHANGED (Codex self-rewrite): restore config.toml from .good (proven effective)
  - Version CHANGED (upgrade): read new Codex config, re-apply ONLY our fixes, save as new .good
  - Always: guard catalog (astron context=120000 + strip BOM), sync D-drive config
  - On version change: log alert to check marker version / schema

  Fixes guarded (the outcomes of the 2026-06-21 session):
    config.toml:
      model_context_window           = 120000
      model_auto_compact_token_limit = 90000
      [mcp_servers.minimax.tools.understand_image] approval_mode = "auto"  (never is illegal)
    catalog (cc-switch-model-catalog.json):
      astron-code-latest.context_window     = 120000
      astron-code-latest.max_context_window = 120000
      no BOM at file start
#>

$ErrorActionPreference = 'Continue'

# --- paths ---
$IConfig     = 'I:\.codex\config.toml'
$IConfigGood = 'I:\.codex\config.toml.good'
$DConfig     = 'D:\Users\Administrator\.codex\config.toml'
$Catalog     = 'I:\.codex\cc-switch-model-catalog.json'
$VersionFile = 'I:\.codex\.guardian-last-version'
$LogFile     = 'I:\.hermes\logs\config-guardian.log'

# --- the values we enforce ---
$CTX_WINDOW  = 512000
$COMPACT     = 400000

function Log($msg) {
    $ts = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
    "$ts $msg" | Out-File -Append -FilePath $LogFile -Encoding utf8
}

function Get-CodexVersion {
    try {
        $pkg = Get-AppxPackage -Name 'OpenAI.Codex' -ErrorAction Stop
        return "$($pkg.Version)::$($pkg.InstallLocation)"
    } catch { return 'unknown' }
}

# --- catalog guards ---
function Test-CatalogBom($path) {
    if (-not (Test-Path $path)) { return $false }
    $b = [System.IO.File]::ReadAllBytes($path)
    return ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF)
}

function Remove-CatalogBom($path) {
    $b = [System.IO.File]::ReadAllBytes($path)
    $nb = New-Object byte[] ($b.Length - 3)
    [Array]::Copy($b, 3, $nb, 0, $nb.Length)
    [System.IO.File]::WriteAllBytes($path, $nb)
}

function Fix-Catalog($path) {
    # strip BOM
    if (Test-CatalogBom $path) {
        Remove-CatalogBom $path
        Log "[CATALOG] stripped BOM from $path"
    }
    # patch astron context via json parse (robust to formatting)
    try {
        $j = Get-Content $path -Raw | ConvertFrom-Json
        $changed = $false
        foreach ($m in $j.models) {
            if ($m.slug -eq 'astron-code-latest') {
                if ($m.context_window -ne $CTX_WINDOW)     { $m.context_window = $CTX_WINDOW;     $changed = $true }
                if ($m.max_context_window -ne $CTX_WINDOW) { $m.max_context_window = $CTX_WINDOW; $changed = $true }
                if ($m.truncation_policy.limit -ne 400000)  { $m.truncation_policy.limit = 400000;  $changed = $true }
            }
        }
        if ($changed) {
            $j | ConvertTo-Json -Depth 20 | Out-File $path -Encoding utf8 -NoNewline
            Log "[CATALOG] restored astron context_window/max to $CTX_WINDOW"
        }
    } catch {
        Log "[CATALOG] WARN parse failed for $path : $($_.Exception.Message)"
    }
}

# --- config.toml precise field patch (used after an upgrade to preserve new fields) ---
# Applies ONLY our 3 fixes in-place; leaves every other line untouched.
function Patch-ConfigFields($path) {
    if (-not (Test-Path $path)) { return }
    $c0 = [System.IO.File]::ReadAllText($path, [System.Text.UTF8Encoding]::new($false))
    if ($c0 -match '(?m)^model\s*=\s*"(xopglm51|gpt-[^"]+)"') {
        $c0 = [regex]::Replace($c0, '(?m)^model\s*=\s*"[^"]*"', 'model = "xopglm52"')
        [System.IO.File]::WriteAllText($path, $c0, [System.Text.UTF8Encoding]::new($false))
        Log "[CONFIG] $path model -> xopglm52"
    }
    $lines = Get-Content $path -Encoding UTF8
    $out = New-Object System.Collections.Generic.List[string]
    $inMinimaxTool = $false
    $sawApproval = $false
    foreach ($raw in $lines) {
        $line = $raw
        if ($raw -match '^\[mcp_servers\.minimax\.tools\.understand_image\]') { $inMinimaxTool = $true }
        elseif ($raw -match '^\[') { $inMinimaxTool = $false }

        if ($raw -match '^\s*model_context_window\s*=') {
            $line = "model_context_window = $CTX_WINDOW"
        } elseif ($raw -match '^\s*model_auto_compact_token_limit\s*=') {
            $line = "model_auto_compact_token_limit = $COMPACT"
        } elseif ($inMinimaxTool -and ($raw -match '^\s*approval_mode\s*=')) {
            $line = 'approval_mode = "auto"'; $sawApproval = $true
        }
        $out.Add($line)
    }
    # if the [mcp_servers.minimax.tools.understand_image] block lacks approval_mode, inject it
    if (-not $sawApproval) {
        $insertAt = -1
        for ($i = 0; $i -lt $out.Count; $i++) {
            if ($out[$i] -match '^\[mcp_servers\.minimax\.tools\.understand_image\]') { $insertAt = $i + 1; break }
        }
        if ($insertAt -ge 0) { $out.Insert($insertAt, 'approval_mode = "auto"') }
    }
    [System.IO.File]::WriteAllLines($path, $out, [System.Text.UTF8Encoding]::new($false))
}

function Test-ConfigNeedsRestore($path, $goodPath) {
    # version-unchanged path: detect Codex self-rewrite ONLY by our guarded fields.
    # Note: [windows] sandbox = "unelevated" is a NORMAL setting, do not treat as bad.
    if (-not (Test-Path $goodPath)) { return $false }
    $cur = [System.IO.File]::ReadAllText($path)
    # minimax MCP block must still exist (Codex sometimes strips MCP servers)
    if ($cur -notmatch 'mcp_servers\.minimax')                          { return $true }
    # our context-window / compact fixes must be intact
    if ($cur -notmatch "model_context_window\s*=\s*$CTX_WINDOW\b")      { return $true }
    if ($cur -match '(?m)^model\s*=\s*"xopglm51"')                       { return $true }
    if ($cur -notmatch "model_auto_compact_token_limit\s*=\s*$COMPACT\b"){ return $true }
    # MCP tool approval_mode must be "auto", not the illegal "never"
    if ($cur -match '(?ms)\[mcp_servers\.minimax\.tools\.understand_image\].*?approval_mode\s*=\s*"never"') { return $true }
    return $false
}

# --- main loop ---
Log "[START] config-guardian v3 online"

# seed version file if missing
if (-not (Test-Path $VersionFile)) {
    Get-CodexVersion | Out-File $VersionFile -Encoding utf8
    Log "[INIT] seeded version file"
}

while ($true) {
    Start-Sleep -Seconds 30
    try {
        # 1. version check
        $currentVer = Get-CodexVersion
        $lastVer = if (Test-Path $VersionFile) { (Get-Content $VersionFile -Raw).Trim() } else { '' }
        $versionChanged = ($currentVer -ne $lastVer -and $currentVer -ne 'unknown')

        if ($versionChanged) {
            Log "[VERSION] Codex upgraded: '$lastVer' -> '$currentVer'"
            Log "[VERSION] ALERT: please verify sandbox marker version matches new Codex, and exe-path hashes in config.toml (notify/node_repl paths)"
            # rebuild .good from the CURRENT (upgraded) config, re-applying only our fixes
            foreach ($cfg in @($IConfig, $DConfig)) {
                if (Test-Path $cfg) {
                    Patch-ConfigFields $cfg
                    Log "[VERSION] precise-patched $cfg"
                }
            }
            # I-drive good = patched live config
            if (Test-Path $IConfig) { Copy-Item $IConfig $IConfigGood -Force }
            $currentVer | Out-File $VersionFile -Encoding utf8
            Log "[VERSION] rebuilt .good from upgraded config; resuming guard"
        }
        else {
            # 2a. I-drive config: restore from .good if Codex rewrote it
            if (Test-ConfigNeedsRestore $IConfig $IConfigGood) {
                Copy-Item $IConfigGood $IConfig -Force
                Log "[CONFIG] I-drive config.toml was rewritten by Codex; restored from .good"
            }
            # 2b. D-drive config: precise patch (no .good there; keep our values without clobbering the rest)
            Patch-ConfigFields $DConfig
        }

        # 3. catalog guard (always)
        Fix-Catalog $Catalog

        # 4. keep D-drive config in sync with the key values (belt-and-suspenders)
        if (-not $versionChanged -and (Test-Path $DConfig)) {
            $d = [System.IO.File]::ReadAllText($DConfig)
            if ($d -notmatch "model_context_window\s*=\s*$CTX_WINDOW\b" -or $d -notmatch "model_auto_compact_token_limit\s*=\s*$COMPACT\b") {
                Patch-ConfigFields $DConfig
                Log "[CONFIG] D-drive config drift detected; re-patched"
            }
        }
    } catch {
        Log "[ERROR] $($_.Exception.Message)"
    }
}
