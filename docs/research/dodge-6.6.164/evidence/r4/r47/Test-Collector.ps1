# Test actual file inputs, then replace only the native query function with a stub.
# Does not start fastboot. No -Probe mode.
param([Parameter(Mandatory=$true)][string]$Tools, [Parameter(Mandatory=$true)][string]$Stock)
$ErrorActionPreference = 'Stop'
$Data = . (Join-Path $PSScriptRoot 'Read-Stock37.ps1') -Tools $Tools -Stock $Stock
$Parsed = ($Data | ConvertFrom-Json)
if ($Parsed.scope -ne 'FILES_ONLY' -or $Parsed.host_images.boot.bytes -ne 100663296 -or
    $Parsed.host_images.init_boot.bytes -ne 8388608) { throw 'Unexpected local evidence' }
$Fake = @{
    'is-userspace'='no'; 'product'='sun'; 'unlocked'='yes'; 'current-slot'='b'; 'slot-count'='2'
    'snapshot-update-status'='none'; 'slot-successful:b'='yes'; 'slot-unbootable:b'='no'
    'has-slot:boot'='yes'; 'has-slot:init_boot'='yes'; 'has-slot:boot_b'='no'; 'has-slot:init_boot_b'='no'
    'is-logical:boot_b'='no'; 'is-logical:init_boot_b'='no'
    'partition-size:boot_b'='0x6000000'; 'partition-size:init_boot_b'='0x800000'
    'max-download-size'='0x10000000'; 'slot-retry-count:b'='0'
}
function Read-FastbootResult([string]$Query, [string]$Target) {
    if ($Query -eq '--version') {
        if ($Case -eq 'version') { return 'unknown' }
        return 'fastboot version 35.0.2-12147458','Installed as test'
    }
    if ($Query -eq 'devices') {
        $script:Seen++
        if ($Case -eq 'multiple') { return 'DUMMY fastboot','SECOND fastboot' }
        if ($Case -eq 'network') { return 'tcp:invalid fastboot' }
        if ($Case -eq 'changed' -and $script:Seen -eq 2) { return 'SECOND fastboot' }
        return 'DUMMY fastboot'
    }
    if (!$Fake.ContainsKey($Query) -or $Target -cne 'DUMMY') { throw 'Unexpected argument' }
    $Answer = $Query + ':  ' + $Fake[$Query]
    $End = 'Finished. Total time: 0.032s'
    if ($Case -eq 'extra') { return $Answer,$Answer,$End }
    if ($Case -eq 'wrong-name') { return 'unknown: no',$End }
    if ($Case -eq 'failure') { return $Answer,'FAILED' }
    if ($Case -eq 'timeout') { throw 'Simulation' }
    return $Answer,$End
}
foreach ($Case in @('ok','version','multiple','network','changed','extra','wrong-name','failure','timeout')) {
    $script:Seen = 0
    $Failed = $false
    try { $Got = Read-DodgeVariables } catch { $Failed = $true }
    if ($Failed -ne ($Case -ne 'ok')) { throw "Unexpected result in $Case" }
    if (!$Failed) {
        if ($Got.Count -ne $Fake.Count -or $Seen -ne 2) { throw 'Incomplete trace' }
        foreach ($Key in $Fake.Keys) {
            if ($Got[$Key] -cne $Fake[$Key]) { throw "Mismatch in $Key" }
        }
        if (($Got | ConvertTo-Json) -match 'DUMMY') { throw 'Unexpected identifier' }
    }
}
'PASS files and 9 simulated cases, no fastboot process'
