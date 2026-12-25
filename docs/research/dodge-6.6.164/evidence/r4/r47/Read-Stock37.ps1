# Read-only Windows collector. Default mode reads files only.
# -Probe requires a separate, manual bootloader session. No serial in the report.
[CmdletBinding()]
param(
    [switch]$Probe,
    [string]$Tools = 'C:\Program Files\platform-tools',
    [string]$Stock = [IO.Path]::Combine([Environment]::GetFolderPath('DesktopDirectory'), 'stock')
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
$Expected = @{
    'fastboot.exe' = 'e1b1537a9f5e73c746a96f6f2fe3461477320867a4206b7ece138ac1aeef5300'
    'AdbWinApi.dll' = 'db92f418f6c384faeebccadbc592fb339af3d51ecfec3ec04bd3572080247bae'
    'AdbWinUsbApi.dll' = '3ba13420d47c60d958e0d5b333440f9895704879bb7c983b55f195717f621a3e'
    'boot.img' = 'd7072cc15bd1f0e12cfbc38e7e1ee18a6f56677d0b5cb8c7608f6073b7866a8e'
    'init_boot.img' = '8ff5eb6a2626d6166b1714a8dc9b8149c265e7cce325b8ee486e1f9bcbd0da07'
}
$Queries = @(
    'is-userspace','product','unlocked','current-slot','slot-count','snapshot-update-status',
    'slot-successful:b','slot-unbootable:b','has-slot:boot','has-slot:init_boot',
    'has-slot:boot_b','has-slot:init_boot_b',
    'is-logical:boot_b','is-logical:init_boot_b','partition-size:boot_b','partition-size:init_boot_b',
    'max-download-size','slot-retry-count:b'
)

function Read-CheckedFile([string]$Folder, [string]$Name) {
    $Item = Get-Item -LiteralPath (Join-Path $Folder $Name)
    if ($Item -isnot [IO.FileInfo] -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Expected regular file $Name"
    }
    $Hash = (Get-FileHash -LiteralPath $Item.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($Hash -cne $Expected[$Name]) { throw "Unexpected SHA256 for $Name ($Hash)" }
    return @{bytes=$Item.Length; sha256=$Hash}
}

function Read-FastbootResult([string]$Query, [string]$Target) {
    if ($Query -ceq '--version' -or $Query -ceq 'devices') {
        $Parameters = $Query
    } elseif ($Queries -ccontains $Query -and $Target -cmatch '^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$') {
        $Parameters = "-s $Target getvar $Query"
    } else {
        throw 'Unexpected request'
    }
    $Process = New-Object System.Diagnostics.Process
    try {
        $Process.StartInfo.FileName = $Client
        $Process.StartInfo.WorkingDirectory = $Tools
        $Process.StartInfo.Arguments = $Parameters
        $Process.StartInfo.UseShellExecute = $false
        $Process.StartInfo.RedirectStandardOutput = $true
        $Process.StartInfo.RedirectStandardError = $true
        $Process.StartInfo.CreateNoWindow = $true
        if (!$Process.Start()) { throw 'Client start failed' }
        $Stdout = $Process.StandardOutput.ReadToEndAsync()
        $Stderr = $Process.StandardError.ReadToEndAsync()
        if (!$Process.WaitForExit(10000)) {
            $Process.Kill()
            throw "Local client timeout on $Query"
        }
        if ($Process.ExitCode -ne 0) { throw "Client failed on $Query" }
        $Lines = @((($Stdout.Result + [Environment]::NewLine + $Stderr.Result) -split '\r?\n') |
            ForEach-Object { $_.Trim() } | Where-Object { $_ })
        if (!$Lines.Count) { throw "Empty reply on $Query" }
        return $Lines
    } finally {
        $Process.Dispose()
    }
}

function Read-OnlyTarget {
    $Lines = @(Read-FastbootResult 'devices' '')
    if ($Lines.Count -ne 1) { throw 'Expected one USB bootloader' }
    $Found = [regex]::Match($Lines[0], '^([A-Za-z0-9][A-Za-z0-9_.-]{0,127})\s+fastboot$')
    if (!$Found.Success) { throw 'Expected USB bootloader' }
    return $Found.Groups[1].Value
}

function Read-DodgeVariables {
    $Version = @(Read-FastbootResult '--version' '')
    if ($Version.Count -ne 2 -or $Version[0] -cne 'fastboot version 35.0.2-12147458' -or
        $Version[1] -cnotmatch '^Installed as .+$') { throw 'Unexpected client' }
    $Id = Read-OnlyTarget
    $Values = [ordered]@{}
    foreach ($Name in $Queries) {
        $Result = @(Read-FastbootResult $Name $Id)
        $Pattern = '^' + [regex]::Escape($Name) + ':\s*([A-Za-z0-9_-]+)$'
        if ($Result.Count -ne 2 -or $Result[1] -cnotmatch '^Finished\. Total time: [0-9]+\.[0-9]+s$') {
            throw "Unexpected status on $Name"
        }
        $Found = [regex]::Match($Result[0], $Pattern)
        if (!$Found.Success) { throw "Unexpected reply on $Name" }
        $Values[$Name] = $Found.Groups[1].Value
    }
    if ((Read-OnlyTarget) -cne $Id) { throw 'Target changed' }
    return $Values
}

if (![IO.Path]::IsPathRooted($Tools) -or ![IO.Path]::IsPathRooted($Stock)) { throw 'Absolute paths required' }
$Client = (Get-Item -LiteralPath (Join-Path $Tools 'fastboot.exe')).FullName
$Exe = Read-CheckedFile $Tools 'fastboot.exe'
$Report = [ordered]@{
    client_sha256=$Exe.sha256
    api_sha256=(Read-CheckedFile $Tools 'AdbWinApi.dll').sha256
    usb_sha256=(Read-CheckedFile $Tools 'AdbWinUsbApi.dll').sha256
    host_images=@{boot=(Read-CheckedFile $Stock 'boot.img'); init_boot=(Read-CheckedFile $Stock 'init_boot.img')}
}
if (!$Probe) {
    $Report['scope'] = 'FILES_ONLY'
    $Report | ConvertTo-Json -Depth 4
    return
}
if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) { throw 'Windows only' }
$Report['host'] = 'Windows'
$Report['client'] = '35.0.2-12147458'
$Report['device_count'] = 1
$Report['getvar'] = Read-DodgeVariables
$Report | ConvertTo-Json -Depth 4
