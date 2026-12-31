# A hard stop on the Oracle account: compartment quotas that refuse the creation
# of anything outside the Always Free allowance, even after an upgrade to Pay As
# You Go. Safe to run again. To lift it, delete the quota "gsf-free-only".
#
#   powershell -File oracle\free-only.ps1 [-Oci C:\path\to\oci.exe] [-Check]
param(
    [string]$Oci = "oci",
    [switch]$Check  # only show what the account would refuse now
)
$env:SUPPRESS_LABEL_WARNING = "True"
$tenancy = ((Get-Content "$HOME\.oci\config" | Where-Object { $_ -match "^tenancy" } | Select-Object -First 1) -split "=", 2)[1].Trim()

function Invoke-Oci {
    $text = & $Oci @args | Out-String
    if ($LASTEXITCODE -ne 0) { throw "oci $($args[0..2] -join ' ') failed" }
    if ($text.Trim()) { ($text | ConvertFrom-Json).data }
}

# Families with no Always Free use here are refused entirely.
$paid = "ai-anomaly-detection", "ai-document", "ai-language", "ai-speech", "ai-vision", "analytics", "api-gateway",
    "big-data", "blockchain", "container-engine", "data-flow", "data-integration", "data-science", "devops",
    "digital-assistant", "faas", "fast-connect", "filesystem", "goldengate", "integration", "mysql", "network-firewall",
    "nosql", "ocvp", "open-search", "postgresql", "queue", "redis", "secure-desktops", "streaming", "waas"

$statements = @(
    "zero compute-core quotas in tenancy"
    "set compute-core quota standard-a1-core-count to 2 in tenancy"
    "set compute-core quota standard-a1-core-regional-count to 2 in tenancy"
    "set compute-core quota standard-e2-micro-core-count to 2 in tenancy"
    "zero compute-memory quotas in tenancy"
    "set compute-memory quota standard-a1-memory-count to 12 in tenancy"
    "set compute-memory quota standard-a1-memory-regional-count to 12 in tenancy"
    "zero database quotas in tenancy"
    "set database quota adb-free-count to 2 in tenancy"
    "set block-storage quota total-storage-gb to 200 in tenancy"
    "set block-storage quota backup-count to 5 in tenancy"
    "set object-storage quota storage-bytes to 21474836480 in tenancy"
    "set load-balancer quota lb-10mbps-count to 0 in tenancy"
    "set load-balancer quota lb-100mbps-count to 0 in tenancy"
    "set load-balancer quota lb-400mbps-count to 0 in tenancy"
    "set load-balancer quota lb-8000mbps-count to 0 in tenancy"
    "set load-balancer quota lb-flexible-bandwidth-sum to 10 in tenancy"
) + @($paid | ForEach-Object { "zero $_ quotas in tenancy" })

if (-not $Check) {
    $file = Join-Path ([IO.Path]::GetTempPath()) "gsf-quota.json"
    [IO.File]::WriteAllText($file, (ConvertTo-Json -InputObject $statements))
    $quota = @(Invoke-Oci limits quota list -c $tenancy --name gsf-free-only) | Where-Object { $_ } | Select-Object -First 1
    if ($quota) {
        Invoke-Oci limits quota update --quota-id $quota.id --statements "file://$file" --force | Out-Null
    } else {
        Invoke-Oci limits quota create -c $tenancy --name gsf-free-only `
            --description "Refuse anything outside Always Free" --statements "file://$file" | Out-Null
    }
    Remove-Item $file
}

# What the account says it will now allow. An empty value means no quota applies.
$domain = @(Invoke-Oci iam availability-domain list -c $tenancy)[0].name
foreach ($limit in @(@("compute", "standard-a1-core-count", $domain), @("compute", "standard-e2-micro-core-count", $domain),
        @("compute", "standard-e4-core-count", $domain), @("compute", "standard-a1-memory-count", $domain),
        @("database", "adb-free-count", $null), @("database", "atp-total-storage-tb", $null))) {
    $ask = "limits", "resource-availability", "get", "-c", $tenancy, "--service-name", $limit[0], "--limit-name", $limit[1]
    if ($limit[2]) { $ask += "--availability-domain", $limit[2] }
    try { $value = (Invoke-Oci @ask).'effective-quota-value' } catch { $value = "not readable" }
    "{0,-30} quota: {1}" -f $limit[1], $value
}
