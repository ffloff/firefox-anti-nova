<# :
@echo off
setlocal
set "ANTINOVA_SELF=%~f0"
powershell -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "& ([scriptblock]::Create([IO.File]::ReadAllText($env:ANTINOVA_SELF))) %*"
set "ANTINOVA_RC=%ERRORLEVEL%"
echo.
pause
exit /b %ANTINOVA_RC%
#>
# Anti-Nova: revert modern slop out of Firefox, stabilizing its status as the
# best browser out there again. See README.md.
param(
    [switch]$Uninstall,
    [switch]$RoundCorners,      # old design only, keep its rounded corners
    [string[]]$FirefoxDir,      # only this Firefox folder (portable installs)
    [switch]$SystemOnly         # internal: the part that runs as admin
)
$ErrorActionPreference = 'Stop'
$TestedMajor = 162
$Failed = $false

# ---------- What gets installed ----------

# Keep this text stable: uninstall only deletes the file if it is exactly this.
$AutoConfigJs = "// autoconfig`npref(`"general.config.filename`", `"firefox.cfg`");`npref(`"general.config.obscure_value`", 0);`n"
$CfgHeader = '// first line is ignored by Firefox, keep it a comment'
$CfgLines = @(
    'lockPref("browser.nova.enabled", false);',
    'defaultPref("toolkit.legacyUserProfileCustomizations.stylesheets", true);'
)

$Css = @'
/* ===== Sharp corners everywhere ===== */

/* Tokens: these also reach into web components (menu buttons, panels, ...).
 * 0px, not 0: some of them are used inside calc(). */
:root, panel, menupopup, panelview, #urlbar, #TabsToolbar, #nav-bar {
  --border-radius-xsmall: 0px !important;
  --border-radius-small: 0px !important;
  --border-radius-medium: 0px !important;
  --border-radius-large: 0px !important;
  --border-radius-xlarge: 0px !important;
  --button-border-radius: 0px !important;
  --toolbarbutton-border-radius: 0px !important;
  --tab-border-radius: 0px !important;
  --tab-group-label-highlight-radius: 0px !important;
  --popup-border-radius: 0px !important;
  --panel-border-radius: 0px !important;
  --panel-menuitem-border-radius: 0px !important;
  --menuitem-border-radius: 0px !important;
  --urlbar-border-radius: 0px !important;
  --urlbar-inner-border-radius: 0px !important;
  --urlbarview-border-radius: 0px !important;
}

/* Everything in the browser UI itself (web pages are not affected) */
*, ::before, ::after,
panel::part(content), menupopup::part(content) {
  border-radius: 0 !important;
}

/* Tab group labels: as high as the focused tab (not for vertical tabs) */
#tabbrowser-tabs[orient="horizontal"] .tab-group-label {
  height: var(--tab-min-height) !important;
  line-height: var(--tab-min-height) !important;
}
#tabbrowser-tabs[orient="horizontal"] .tab-group-label-hover-highlight {
  padding-block: 0 !important;
}
'@ -replace "`r`n", "`n"
$CssBegin = '/* >>> Anti-Nova >>> */'
$CssEnd = '/* <<< Anti-Nova <<< */'

# ---------- Helpers ----------

$Utf8 = New-Object Text.UTF8Encoding $false, $true

function Read-TextFile([string]$Path) {
    $bytes = [IO.File]::ReadAllBytes($Path)
    $bom = $bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF
    $skip = if ($bom) { 3 } else { 0 }
    $enc = $Utf8
    try { $text = $enc.GetString($bytes, $skip, $bytes.Length - $skip) }
    catch { $enc = [Text.Encoding]::GetEncoding(28591); $text = $enc.GetString($bytes) }
    [pscustomobject]@{ Text = $text; Bom = $bom; Encoding = $enc }
}

function Write-TextFile([string]$Path, [string]$Text, $Like) {
    $enc = if ($Like) { $Like.Encoding } else { $Utf8 }
    $bytes = $enc.GetBytes($Text)
    if ($Like -and $Like.Bom) { $bytes = [byte[]](0xEF, 0xBB, 0xBF) + $bytes }
    [IO.File]::WriteAllBytes($Path, $bytes)
}

function Get-FirefoxDirs {
    if ($FirefoxDir) { $found = $FirefoxDir }
    else {
        $found = @("$env:ProgramFiles\Mozilla Firefox", "${env:ProgramFiles(x86)}\Mozilla Firefox", "$env:LOCALAPPDATA\Mozilla Firefox")
        foreach ($root in 'HKLM:\SOFTWARE\Mozilla', 'HKLM:\SOFTWARE\WOW6432Node\Mozilla', 'HKCU:\SOFTWARE\Mozilla') {
            $found += Get-ItemProperty "$root\*\*\Main" -ErrorAction SilentlyContinue |
                ForEach-Object { $_.'Install Directory' } | Where-Object { $_ }
        }
    }
    # An update waiting to be installed replaces the whole folder, so it needs the files too.
    $found | ForEach-Object { $_.TrimEnd('\'); "$($_.TrimEnd('\'))\updated" } |
        Where-Object { Test-Path -LiteralPath "$_\firefox.exe" } | Sort-Object -Unique
}

function Get-ProfileDirs {
    $base = "$env:APPDATA\Mozilla\Firefox"
    if (-not (Test-Path -LiteralPath "$base\profiles.ini")) { return }
    $relative = $true
    $dirs = foreach ($line in [IO.File]::ReadAllLines("$base\profiles.ini")) {
        if ($line -match '^\[') { $relative = $true }
        elseif ($line -match '^IsRelative=(\d)') { $relative = $Matches[1] -eq '1' }
        elseif ($line -match '^Path=(.+)$') {
            $p = $Matches[1].Trim() -replace '/', '\'
            if ($relative) { "$base\$p" } else { $p }
        }
    }
    $dirs | Where-Object { Test-Path -LiteralPath $_ -PathType Container } | Sort-Object -Unique
}

# ---------- Program folder: switch Nova off ----------

# Returns the planned file changes (path -> new text, $null = delete).
function Get-SystemPlan([string]$Dir) {
    $plan = [ordered]@{}
    $prefDir = "$Dir\defaults\pref"
    $js = $null; $cfgName = 'firefox.cfg'
    foreach ($f in Get-ChildItem -LiteralPath $prefDir -Filter *.js -File -ErrorAction SilentlyContinue) {
        $t = (Read-TextFile $f.FullName).Text
        if ($t -match '(?m)^\s*pref\(\s*"general\.config\.filename"\s*,\s*"([^"]+)"') {
            $js = $f.FullName; $cfgName = $Matches[1]; $jsText = $t
        }
    }
    $cfg = "$Dir\$cfgName"
    $old = if (Test-Path -LiteralPath $cfg) { (Read-TextFile $cfg).Text } else { $null }
    $lines = if ($null -ne $old) { @($old.TrimEnd() -split "`r?`n") } else { @() }

    if ($Uninstall) {
        if ($null -eq $old) { return $plan }
        $rest = @($lines | Where-Object { $CfgLines -notcontains $_.Trim() })
        if ($rest.Count -eq $lines.Count) { return $plan }
        $real = @($rest | Where-Object { $_.Trim() -and $_ -notmatch '^\s*//' })
        if ($real.Count -eq 0 -and $js -and ($jsText -replace "`r`n", "`n") -eq $AutoConfigJs) {
            $plan[$js] = $null; $plan[$cfg] = $null
        } else { $plan[$cfg] = ($rest -join "`n") + "`n" }
        return $plan
    }

    if ($js -and $jsText -notmatch '"general\.config\.obscure_value"\s*,\s*0\s*\)') {
        throw "$Dir already has an encoded AutoConfig file ($cfgName). Ask whoever manages this PC."
    }
    if (-not $js) {
        if (Test-Path -LiteralPath "$prefDir\autoconfig.js") { throw "$prefDir\autoconfig.js exists but is not an AutoConfig file." }
        $plan["$prefDir\autoconfig.js"] = $AutoConfigJs
    }
    $missing = @($CfgLines | Where-Object { @($lines | ForEach-Object { $_.Trim() }) -notcontains $_ })
    if ($missing.Count) {
        if (-not $lines.Count) { $lines = @($CfgHeader) }
        $plan[$cfg] = (@($lines) + $missing -join "`n") + "`n"
    }
    $plan
}

function Invoke-SystemPlan($Plan) {
    foreach ($path in $Plan.Keys) {
        if ($null -eq $Plan[$path]) { Remove-Item -LiteralPath $path -Force; continue }
        [void][IO.Directory]::CreateDirectory((Split-Path $path))
        $like = if (Test-Path -LiteralPath $path) { Read-TextFile $path } else { $null }
        Write-TextFile $path $Plan[$path] $like
    }
}

function Test-Writable([string]$Dir) {
    $probe = "$Dir\anti-nova-$([guid]::NewGuid()).tmp"
    try { [IO.File]::WriteAllText($probe, ''); [IO.File]::Delete($probe); $true } catch { $false }
}

function Invoke-AsAdmin([string[]]$Dirs) {
    # Run a temp copy: an admin process often cannot see mapped network drives.
    $copy = "$env:TEMP\anti-nova-$([guid]::NewGuid()).cmd"
    [IO.File]::Copy($env:ANTINOVA_SELF, $copy)
    try {
        $quote = { "'" + ($args[0] -replace "'", "''") + "'" }
        $list = ($Dirs | ForEach-Object { & $quote $_ }) -join ','
        $cmd = "& ([scriptblock]::Create([IO.File]::ReadAllText($(& $quote $copy)))) -SystemOnly -FirefoxDir $list"
        if ($Uninstall) { $cmd += ' -Uninstall' }
        $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd))
        Start-Process powershell -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-EncodedCommand', $enc
    } finally { Remove-Item -LiteralPath $copy -Force -ErrorAction SilentlyContinue }
}

# ---------- Profiles: sharp corners ----------

function Update-Profile([string]$Dir) {
    $file = "$Dir\chrome\userChrome.css"
    $old = if (Test-Path -LiteralPath $file) { Read-TextFile $file } else { $null }
    $text = if ($old) { $old.Text } else { '' }
    $nl = if ($text -match "`r`n") { "`r`n" } else { "`n" }

    # Take out an earlier block, also one that was pasted in by hand without markers.
    $new = [regex]::Replace($text, '(\r?\n){0,2}' + [regex]::Escape($CssBegin) + '[\s\S]*?' + [regex]::Escape($CssEnd) + '(\r?\n)?', '')
    foreach ($c in $Css, ($Css -replace "`n", "`r`n")) {
        $at = $new.IndexOf($c, [StringComparison]::Ordinal)
        if ($at -ge 0) { $new = $new.Substring(0, $at).TrimEnd("`r", "`n") + $new.Substring($at + $c.Length).TrimEnd("`r", "`n") }
    }
    if (-not $Uninstall -and -not $RoundCorners) {
        $block = ($CssBegin, $Css.TrimEnd("`n"), $CssEnd, '' -join "`n") -replace "`n", $nl
        $new = if ($new) { $new + $nl + $nl + $block } else { $block }
    }
    if ($new -ceq $text) { return 'nothing to change' }

    if (-not $new.Trim()) {
        Remove-Item -LiteralPath $file -Force
        if (-not (Get-ChildItem -LiteralPath "$Dir\chrome" -Force)) { Remove-Item -LiteralPath "$Dir\chrome" }
        return 'sharp corners removed'
    }
    [void][IO.Directory]::CreateDirectory("$Dir\chrome")
    if ($old -and -not (Test-Path -LiteralPath "$file.anti-nova-backup")) { Copy-Item -LiteralPath $file "$file.anti-nova-backup" }
    Write-TextFile $file $new $old
    if ($Uninstall -or $RoundCorners) { 'sharp corners removed' } else { 'sharp corners added' }
}

# ---------- Run ----------

if ($SystemOnly) {
    foreach ($dir in $FirefoxDir) { Invoke-SystemPlan (Get-SystemPlan $dir) }
    exit 0
}

Write-Host "Anti-Nova $(if ($Uninstall) { 'uninstall' } else { 'install' })`n"

$dirs = @(Get-FirefoxDirs)
if (-not $dirs) { Write-Host 'No Firefox found. (The Microsoft Store version is not supported.)' -ForegroundColor Red; exit 1 }

$needAdmin = @(); $planned = @()
foreach ($dir in $dirs) {
    try {
        $plan = Get-SystemPlan $dir
        if ($plan.Count) {
            $planned += $dir
            if (Test-Writable $dir) { Invoke-SystemPlan $plan } else { $needAdmin += $dir }
        }
    } catch { Write-Host "  $_" -ForegroundColor Red; $Failed = $true }
}
if ($needAdmin) {
    Write-Host 'Windows will ask for admin rights to change the Firefox program folder.'
    try { Invoke-AsAdmin $needAdmin } catch { Write-Host "  Admin step did not run: $($_.Exception.Message)" -ForegroundColor Red }
}

Write-Host 'Firefox:'
foreach ($dir in $dirs) {
    $version = (Get-Item -LiteralPath "$dir\firefox.exe").VersionInfo.ProductVersion
    try { $open = (Get-SystemPlan $dir).Count } catch { $open = 1 }
    if ($open) { $state = 'FAILED, not changed'; $Failed = $true }
    elseif ($planned -notcontains $dir) { $state = 'nothing to change' }
    elseif ($Uninstall) { $state = 'override removed' } else { $state = 'Nova switched off' }
    Write-Host "  $version  $dir  ->  $state"
    if (-not $Uninstall -and $version -match '^(\d+)' -and [int]$Matches[1] -gt $TestedMajor) {
        Write-Host "    Newer than the tested version ($TestedMajor). If Nova is still there, Mozilla removed the old design." -ForegroundColor Yellow
    }
}

Write-Host "Profiles of ${env:USERNAME}:"
$profiles = @(Get-ProfileDirs)
if (-not $profiles) { Write-Host '  none yet. Start Firefox once, then run this again for sharp corners.' -ForegroundColor Yellow }
foreach ($p in $profiles) {
    try { Write-Host "  $(Split-Path $p -Leaf)  ->  $(Update-Profile $p)" }
    catch { Write-Host "  $(Split-Path $p -Leaf)  ->  FAILED: $($_.Exception.Message)" -ForegroundColor Red; $Failed = $true }
}

if ($Failed) { Write-Host "`nNot everything worked, see above." -ForegroundColor Red; exit 1 }
Write-Host "`nDone. Restart Firefox to see it." -ForegroundColor Green
exit 0
