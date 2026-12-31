# Puts the dedicated server and the card rooms on one Always Free Oracle VM.
# Run it again to update: what already exists (by name "gsf...") is reused.
#
#   powershell -File oracle\deploy.ps1 [-Oci C:\path\to\oci.exe] [-Shape VM.Standard.E2.1.Micro] [-Tries 100] [-BundleOnly]
#
# Needs: a configured OCI CLI, ssh, tar, git clone of ENet in godot\native\enet,
# and "npm install" in rooms\cloudflare (for esbuild and the workerd pin).
param(
    [string]$Oci = "oci",
    [ValidateSet("VM.Standard.A1.Flex", "VM.Standard.E2.1.Micro")]
    [string]$Shape = "VM.Standard.A1.Flex",
    [string]$Key = "$HOME\.ssh\gsf_oracle",
    [int]$Tries = 5,  # launch attempts; after the fifth, one every 5 minutes
    [switch]$BundleOnly  # pack the sources into out\oracle and touch nothing else
)

$env:SUPPRESS_LABEL_WARNING = "True"
$root = Split-Path $PSScriptRoot -Parent
$work = Join-Path $root "out\oracle"
$bundle = Join-Path $work "bundle"
New-Item -ItemType Directory -Force $work | Out-Null

function Invoke-Oci {
    $text = & $Oci @args | Out-String
    if ($LASTEXITCODE -ne 0) { throw "oci $($args[0..2] -join ' ') failed" }
    if ($text.Trim()) { ($text | ConvertFrom-Json).data }
}
function Get-First { @(Invoke-Oci @args) | Where-Object { $_ } | Select-Object -First 1 }
function Set-JsonFile($name, $value) {
    $path = Join-Path $work $name
    [IO.File]::WriteAllText($path, (ConvertTo-Json -InputObject $value -Depth 6))
    "file://$path"
}

# --- programs --------------------------------------------------------------
if (Test-Path $bundle) { Remove-Item -Recurse -Force $bundle }
foreach ($folder in "include", "src", "games", "tests", "apps", "server", "enet") {
    New-Item -ItemType Directory -Force (Join-Path $bundle $folder) | Out-Null
}
foreach ($folder in "include", "src", "games", "tests") { Copy-Item -Recurse -Force "$root\$folder\*" "$bundle\$folder" }
Copy-Item "$root\apps\options.hpp" "$bundle\apps"
Copy-Item "$root\godot\native\server\gsf_server.cpp" "$bundle\server"
Copy-Item -Recurse -Force "$root\godot\native\enet\include", "$root\godot\native\enet\*.c" "$bundle\enet"

$esbuild = "$root\rooms\cloudflare\node_modules\.bin\esbuild.cmd"
& $esbuild "$root\rooms\cloudflare\src\index.ts" --bundle --format=esm --external:cloudflare:workers `
    "--outfile=$bundle\rooms.js" --log-level=warning
if ($LASTEXITCODE -ne 0) { throw "bundling the Worker failed" }

$lock = Get-Content -Raw "$root\rooms\cloudflare\package-lock.json"
$pins = foreach ($pair in @(@("aarch64", "workerd-linux-arm64"), @("x86_64", "workerd-linux-64"))) {
    $entry = [regex]::Match($lock, "`"node_modules/@cloudflare/$($pair[1])`":\s*\{[^}]*?`"resolved`":\s*`"([^`"]+)`",\s*`"integrity`":\s*`"([^`"]+)`"")
    if (-not $entry.Success) { throw "no pin for $($pair[1]) in package-lock.json" }
    "$($pair[0]) $($entry.Groups[1].Value) $($entry.Groups[2].Value)"
}
[IO.File]::WriteAllText("$bundle\workerd.txt", ($pins -join "`n") + "`n")
foreach ($name in "setup.sh", "build.sh", "rooms.capnp") {
    [IO.File]::WriteAllText("$bundle\$name", ((Get-Content -Raw "$PSScriptRoot\$name") -replace "`r`n", "`n"))
}
& "$env:SystemRoot\System32\tar.exe" -czf "$work\bundle.tgz" -C $bundle .
if ($LASTEXITCODE -ne 0) { throw "packing failed" }
if ($BundleOnly) { Write-Host "bundle: $work\bundle.tgz"; return }

$tenancy = ((Get-Content "$HOME\.oci\config" | Where-Object { $_ -match "^tenancy" } | Select-Object -First 1) -split "=", 2)[1].Trim()
$domain = (Get-First iam availability-domain list -c $tenancy).name

# --- network ---------------------------------------------------------------
$vcn = Get-First network vcn list -c $tenancy --display-name gsf-vcn
if (-not $vcn) {
    $vcn = Invoke-Oci network vcn create -c $tenancy --display-name gsf-vcn --dns-label gsf `
        --cidr-blocks (Set-JsonFile cidr.json @("10.0.0.0/16")) --wait-for-state AVAILABLE
}
$gateway = Get-First network internet-gateway list -c $tenancy --vcn-id $vcn.id
if (-not $gateway) {
    $gateway = Invoke-Oci network internet-gateway create -c $tenancy --vcn-id $vcn.id --is-enabled true `
        --display-name gsf-internet --wait-for-state AVAILABLE
}
Invoke-Oci network route-table update --rt-id $vcn.'default-route-table-id' --force `
    --route-rules (Set-JsonFile routes.json @(@{ destination = "0.0.0.0/0"; destinationType = "CIDR_BLOCK"; networkEntityId = $gateway.id })) | Out-Null

# SSH only from this computer's address; the game and web ports from anywhere.
$myAddress = (Invoke-RestMethod https://checkip.amazonaws.com).Trim()
function New-TcpRule($source, $port) {
    @{ protocol = "6"; source = $source; tcpOptions = @{ destinationPortRange = @{ min = $port; max = $port } } }
}
$inbound = @(
    (New-TcpRule "$myAddress/32" 22),
    (New-TcpRule "0.0.0.0/0" 80),
    (New-TcpRule "0.0.0.0/0" 443),
    @{ protocol = "17"; source = "0.0.0.0/0"; udpOptions = @{ destinationPortRange = @{ min = 7777; max = 7777 } } }
)
Invoke-Oci network security-list update --security-list-id $vcn.'default-security-list-id' --force `
    --ingress-security-rules (Set-JsonFile inbound.json $inbound) `
    --egress-security-rules (Set-JsonFile outbound.json @(@{ protocol = "all"; destination = "0.0.0.0/0" })) | Out-Null

$subnet = Get-First network subnet list -c $tenancy --vcn-id $vcn.id --display-name gsf-subnet
if (-not $subnet) {
    $subnet = Invoke-Oci network subnet create -c $tenancy --vcn-id $vcn.id --display-name gsf-subnet `
        --dns-label games --cidr-block 10.0.0.0/24 --wait-for-state AVAILABLE
}

# --- machine ---------------------------------------------------------------
if (-not (Test-Path $Key)) {
    New-Item -ItemType Directory -Force (Split-Path $Key) | Out-Null
    ssh-keygen -q -t ed25519 -N '""' -C gsf-oracle -f $Key
}
function Find-Machine {
    @(Invoke-Oci compute instance list -c $tenancy --display-name gsf) |
        Where-Object { $_ -and $_.'lifecycle-state' -notin "TERMINATED", "TERMINATING" } | Select-Object -First 1
}
$vm = Find-Machine
if (-not $vm) {
    $image = Get-First compute image list -c $tenancy --operating-system "Canonical Ubuntu" `
        --operating-system-version "24.04" --shape $Shape --sort-by TIMECREATED --sort-order DESC --limit 1
    $launch = @("compute", "instance", "launch", "-c", $tenancy, "--availability-domain", $domain,
        "--display-name", "gsf", "--shape", $Shape, "--image-id", $image.id, "--subnet-id", $subnet.id,
        "--assign-public-ip", "true", "--ssh-authorized-keys-file", "$Key.pub", "--wait-for-state", "RUNNING")
    # A quarter of the Always Free Arm allowance is plenty.
    if ($Shape -like "*Flex") { $launch += "--shape-config", (Set-JsonFile shape.json @{ ocpus = 1; memoryInGBs = 6 }) }
    # Oracle often refuses free machines for a while: "Too many requests" or
    # "Out of host capacity".
    for ($try = 1; -not $vm; $try++) {
        try { $vm = Invoke-Oci @launch }
        catch {
            $vm = Find-Machine
            if ($vm) { break }
            if ($try -ge $Tries) { throw "no machine after $try tries; try later, or -Shape VM.Standard.E2.1.Micro" }
            Write-Host "refused, try $try of $Tries; waiting $([Math]::Min($try, 5)) minute(s)"
            Start-Sleep -Seconds (60 * [Math]::Min($try, 5))
        }
    }
}
$address = (Get-First compute instance list-vnics --instance-id $vm.id).'public-ip'
if (-not $address) { throw "the machine has no public address" }

# --- install ---------------------------------------------------------------
$options = "-i", $Key, "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=10", "-o", "BatchMode=yes"
$deadline = (Get-Date).AddMinutes(5)
do {
    ssh @options "ubuntu@$address" true 2>$null
    if ($LASTEXITCODE -eq 0) { break }
    Start-Sleep -Seconds 10
} while ((Get-Date) -lt $deadline)

scp @options "$work\bundle.tgz" "ubuntu@${address}:bundle.tgz"
if ($LASTEXITCODE -ne 0) { throw "copying to the machine failed" }
ssh @options "ubuntu@$address" "rm -rf gsf && mkdir gsf && tar -xzf bundle.tgz -C gsf && sudo bash gsf/setup.sh $address"
if ($LASTEXITCODE -ne 0) { throw "setup on the machine failed" }
