<#
.SYNOPSIS
    Genuine Empirical Verification Test Suite for TB311FU Technical Research Document.
.DESCRIPTION
    Validates physical presence of official factory stock ROM files, dynamically parses
    Table 1.3 from TB311FU_TECHNICAL_RESEARCH.md, computes empirical MD5 and SHA-256
    hashes on disk, validates binary headers (boot.img, vendor_boot.img, super_empty.img,
    EROFS images), confirms verbatim kernel release strings, and verifies 54-partition GPT concordance.
#>

$ErrorActionPreference = "Stop"
$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$workspaceRoot = Split-Path -Parent $scriptRoot
$docPath = Join-Path $workspaceRoot "TB311FU_TECHNICAL_RESEARCH.md"

$romRoot = "C:\ProgramData\RSA\Download\RomFiles\TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024\TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024"
$romImage = Join-Path $romRoot "image"
$toolZip = "C:\ProgramData\RSA\Download\ToolFiles\SP_Flash_Tool_V5.24_TB311.zip"
$bromLog = "C:\ProgramData\SP_FT_Logs\SP_FT_Dump_11-24-2026-17-49-51\BROM_DLL_V5.log"

Write-Host "=========================================================="
Write-Host "TB311FU EMPIRICAL GROUND TRUTH VERIFICATION TEST SUITE"
Write-Host "=========================================================="
Write-Host "Document Path:  $docPath"
Write-Host "Stock ROM Root: $romRoot"
Write-Host "Tool Zip Path:  $toolZip"
Write-Host ""

$failed = 0

# --- STAGE 1: Physical File Presence ---
Write-Host "--- STAGE 1: Stock ROM & Tool File Presence Verification ---"
$requiredFiles = @(
    (Join-Path $romImage "boot.img"),
    (Join-Path $romImage "vendor_boot.img"),
    (Join-Path $romImage "init_boot.img"),
    (Join-Path $romImage "dtbo.img"),
    (Join-Path $romImage "vbmeta.img"),
    (Join-Path $romImage "vbmeta_system.img"),
    (Join-Path $romImage "vbmeta_vendor.img"),
    (Join-Path $romImage "super.img"),
    (Join-Path $romImage "super_empty.img"),
    (Join-Path $romImage "system_dlkm.img"),
    (Join-Path $romImage "vendor_dlkm.img"),
    (Join-Path $romImage "odm_dlkm.img"),
    (Join-Path $romImage "lk.img"),
    (Join-Path $romImage "preloader_tb8786p1_64_k66.bin"),
    (Join-Path $romImage "logo.bin"),
    (Join-Path $romRoot "flash.xml"),
    (Join-Path $romRoot "Rescue.cmd"),
    $toolZip
)

foreach ($f in $requiredFiles) {
    if (Test-Path $f) {
        Write-Host "  [PASS] Present: $(Split-Path $f -Leaf)" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] Missing file: $f" -ForegroundColor Red
        $failed++
    }
}

# --- STAGE 2: Table 1.3 Dynamic Parsing & Cryptographic Recalculation ---
Write-Host "`n--- STAGE 2: Table 1.3 Dynamic Parsing & Cryptographic Recalculation ---"
if (-not (Test-Path $docPath)) {
    Write-Host "  [FAIL] Document not found: $docPath" -ForegroundColor Red
    $failed++
} else {
    $docLines = Get-Content $docPath
    $pathMap = @{
        "boot.img"                      = (Join-Path $romImage "boot.img")
        "vendor_boot.img"               = (Join-Path $romImage "vendor_boot.img")
        "init_boot.img"                 = (Join-Path $romImage "init_boot.img")
        "dtbo.img"                      = (Join-Path $romImage "dtbo.img")
        "vbmeta.img"                    = (Join-Path $romImage "vbmeta.img")
        "vbmeta_system.img"             = (Join-Path $romImage "vbmeta_system.img")
        "vbmeta_vendor.img"             = (Join-Path $romImage "vbmeta_vendor.img")
        "super.img"                     = (Join-Path $romImage "super.img")
        "super_empty.img"               = (Join-Path $romImage "super_empty.img")
        "system_dlkm.img"               = (Join-Path $romImage "system_dlkm.img")
        "vendor_dlkm.img"               = (Join-Path $romImage "vendor_dlkm.img")
        "odm_dlkm.img"                  = (Join-Path $romImage "odm_dlkm.img")
        "lk.img"                        = (Join-Path $romImage "lk.img")
        "preloader_tb8786p1_64_k66.bin" = (Join-Path $romImage "preloader_tb8786p1_64_k66.bin")
        "logo.bin"                      = (Join-Path $romImage "logo.bin")
        "flash.xml"                     = (Join-Path $romRoot "flash.xml")
        "Rescue.cmd"                    = (Join-Path $romRoot "Rescue.cmd")
        "SP_Flash_Tool_V5.24_TB311.zip" = $toolZip
    }

    $parsedRows = @()
    $inTable13 = $false

    foreach ($line in $docLines) {
        if ($line -match '### 1\.3 Cryptographic Hash & Byte-Exact Image Inventory') {
            $inTable13 = $true
            continue
        }
        if ($inTable13 -and $line -match '^##\s+2\.') {
            $inTable13 = $false
            break
        }
        if ($inTable13 -and $line -match '\|\s*`?([^`\|]+?)`?(?:\s*\(sparse\))?\s*\|\s*([\d,]+)\s*\|\s*`?([A-Fa-f0-9]{32})`?\s*\|\s*`?([A-Fa-f0-9]{64})`?\s*\|') {
            $name = $matches[1].Trim()
            $docSize = [int64]($matches[2].Replace(',', '').Trim())
            $docMD5 = $matches[3].Trim().ToUpper()
            $docSHA = $matches[4].Trim().ToUpper()
            $parsedRows += [PSCustomObject]@{
                Name    = $name
                DocSize = $docSize
                DocMD5  = $docMD5
                DocSHA  = $docSHA
            }
        }
    }

    Write-Host "Total Table 1.3 inventory rows parsed dynamically: $($parsedRows.Count) / 18"
    if ($parsedRows.Count -ne 18) {
        Write-Host "  [FAIL] Expected 18 rows parsed in Table 1.3, found $($parsedRows.Count)" -ForegroundColor Red
        $failed++
    }

    foreach ($row in $parsedRows) {
        $name = $row.Name
        if (-not $pathMap.ContainsKey($name)) {
            Write-Host "  [FAIL] ${name}: No mapping defined in pathMap" -ForegroundColor Red
            $failed++
            continue
        }

        $p = $pathMap[$name]
        if (-not (Test-Path $p)) {
            Write-Host "  [FAIL] ${name}: File not found at $p" -ForegroundColor Red
            $failed++
            continue
        }

        $item = Get-Item $p
        $actSize = $item.Length
        $actMD5 = (Get-FileHash -Path $p -Algorithm MD5).Hash.ToUpper()
        $actSHA = (Get-FileHash -Path $p -Algorithm SHA256).Hash.ToUpper()

        $sizePass = ($actSize -eq $row.DocSize)
        $md5Pass = ($actMD5 -eq $row.DocMD5)
        $shaPass = ($actSHA -eq $row.DocSHA)

        if ($sizePass -and $md5Pass -and $shaPass) {
            Write-Host "  [PASS] $name (Size=$actSize B, MD5=$actMD5, SHA-256=$actSHA)" -ForegroundColor Green
        } else {
            Write-Host "  [FAIL] $name verification mismatch:" -ForegroundColor Red
            if (-not $sizePass) { Write-Host "         Size: Claimed $($row.DocSize) vs Actual $actSize" -ForegroundColor Red }
            if (-not $md5Pass)  { Write-Host "         MD5:  Claimed $($row.DocMD5) vs Actual $actMD5" -ForegroundColor Red }
            if (-not $shaPass)  { Write-Host "         SHA:  Claimed $($row.DocSHA) vs Actual $actSHA" -ForegroundColor Red }
            $failed++
        }
    }
}

# --- STAGE 3: Binary Struct & Architectural Header Validation ---
Write-Host "`n--- STAGE 3: Binary Struct & Architectural Header Validation ---"

# 1. boot.img v4 header
$bootFile = Join-Path $romImage "boot.img"
if (Test-Path $bootFile) {
    $bootBytes = [System.IO.File]::ReadAllBytes($bootFile)
    $bMagic = [System.Text.Encoding]::ASCII.GetString($bootBytes, 0, 8)
    $bKernelSize = [BitConverter]::ToUInt32($bootBytes, 8)
    $bRamdiskSize = [BitConverter]::ToUInt32($bootBytes, 12)
    $bHdrSize = [BitConverter]::ToUInt32($bootBytes, 20)
    $bHdrVer = [BitConverter]::ToUInt32($bootBytes, 40)

    if ($bMagic -eq "ANDROID!" -and $bHdrVer -eq 4 -and $bKernelSize -eq 14538864 -and $bRamdiskSize -eq 0 -and $bHdrSize -eq 1584) {
        Write-Host "  [PASS] boot.img: Header v4 verified (Magic=ANDROID!, KernelSize=$bKernelSize B, RamdiskSize=0 B, HdrSize=$bHdrSize B)" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] boot.img header mismatch (Magic=$bMagic, Ver=$bHdrVer, KernelSize=$bKernelSize, RamdiskSize=$bRamdiskSize, HdrSize=$bHdrSize)" -ForegroundColor Red
        $failed++
    }
} else {
    Write-Host "  [FAIL] boot.img not found for struct inspection" -ForegroundColor Red
    $failed++
}

# 2. vendor_boot.img v4 header & recovery entry
$vbFile = Join-Path $romImage "vendor_boot.img"
if (Test-Path $vbFile) {
    $vbBytes = [System.IO.File]::ReadAllBytes($vbFile)
    $vbMagic = [System.Text.Encoding]::ASCII.GetString($vbBytes, 0, 8)
    $vbHdrVer = [BitConverter]::ToUInt32($vbBytes, 8)
    $vbPageSize = [BitConverter]::ToUInt32($vbBytes, 12)
    $vbRamdiskSize = [BitConverter]::ToUInt32($vbBytes, 24)

    if ($vbMagic -eq "VNDRBOOT" -and $vbHdrVer -eq 4 -and $vbPageSize -eq 4096 -and $vbRamdiskSize -eq 24883742) {
        Write-Host "  [PASS] vendor_boot.img: Header v4 verified (Magic=VNDRBOOT, PageSize=$vbPageSize, RamdiskSize=$vbRamdiskSize B)" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] vendor_boot.img header mismatch (Magic=$vbMagic, Ver=$vbHdrVer, PageSize=$vbPageSize, RamdiskSize=$vbRamdiskSize)" -ForegroundColor Red
        $failed++
    }

    # Vendor Ramdisk Table recovery entry check at offset 25042944
    $fs = [System.IO.File]::OpenRead($vbFile)
    [void]$fs.Seek(25042944, [System.IO.SeekOrigin]::Begin)
    $br = New-Object System.IO.BinaryReader($fs)
    $e0_size = $br.ReadUInt32()
    $e0_offset = $br.ReadUInt32()
    $e0_type = $br.ReadUInt32()
    $br.ReadBytes(96) | Out-Null
    $e1_size = $br.ReadUInt32()
    $e1_offset = $br.ReadUInt32()
    $e1_type = $br.ReadUInt32()
    $e1_name = [System.Text.Encoding]::ASCII.GetString($br.ReadBytes(32)).Trim([char]0)
    $fs.Close()

    if ($e0_type -eq 1 -and $e1_type -eq 2 -and $e1_name -eq "recovery" -and $e1_size -eq 17616261) {
        Write-Host "  [PASS] vendor_boot.img: Vendor Ramdisk Table Entry 1 contains 'recovery' (Type=2, Size=$e1_size B)" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] vendor_boot.img recovery table mismatch (e0_type=$e0_type, e1_type=$e1_type, e1_name=$e1_name, e1_size=$e1_size)" -ForegroundColor Red
        $failed++
    }
} else {
    Write-Host "  [FAIL] vendor_boot.img not found for struct inspection" -ForegroundColor Red
    $failed++
}

# 3. super_empty.img LpMetadata geometry check
$seFile = Join-Path $romImage "super_empty.img"
if (Test-Path $seFile) {
    $seBytes = [System.IO.File]::ReadAllBytes($seFile)
    $geomMagic = [BitConverter]::ToUInt32($seBytes, 0)
    $hdrMagic = [BitConverter]::ToUInt32($seBytes, 4096)
    if ($geomMagic -eq 0x616C4467 -and $hdrMagic -eq 0x414C5030) {
        Write-Host "  [PASS] super_empty.img: LpMetadata Geometry (0x616C4467) & Header Magic (ALP0) verified" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] super_empty.img LpMetadata magic mismatch (Geom=0x$($geomMagic.ToString('X')), Hdr=0x$($hdrMagic.ToString('X')))" -ForegroundColor Red
        $failed++
    }
} else {
    Write-Host "  [FAIL] super_empty.img not found for struct inspection" -ForegroundColor Red
    $failed++
}

# 4. EROFS magic check on vendor_dlkm.img, system_dlkm.img, odm_dlkm.img
$erofsImages = @("vendor_dlkm.img", "system_dlkm.img", "odm_dlkm.img")
foreach ($img in $erofsImages) {
    $imgPath = Join-Path $romImage $img
    if (Test-Path $imgPath) {
        $fs = [System.IO.File]::OpenRead($imgPath)
        [void]$fs.Seek(1024, [System.IO.SeekOrigin]::Begin)
        $br = New-Object System.IO.BinaryReader($fs)
        $magic = $br.ReadUInt32()
        $fs.Close()
        if ($magic -eq 0xE0F5E1E2L) {
            Write-Host "  [PASS] ${img}: EROFS Superblock Magic verified (0xE0F5E1E2 at offset 1024)" -ForegroundColor Green
        } else {
            Write-Host "  [FAIL] ${img}: EROFS magic mismatch (0x$($magic.ToString('X')))" -ForegroundColor Red
            $failed++
        }
    }
}

# --- STAGE 4: Kernel Release String Verification ---
Write-Host "`n--- STAGE 4: Verbatim Kernel Release String Verification ---"
if (Test-Path $bootFile) {
    $fs = [System.IO.File]::OpenRead($bootFile)
    [void]$fs.Seek(4096, [System.IO.SeekOrigin]::Begin)
    $gzStream = New-Object System.IO.Compression.GZipStream($fs, [System.IO.Compression.CompressionMode]::Decompress)
    $mem = New-Object System.IO.MemoryStream
    $buffer = New-Object byte[] 65536
    while (($read = $gzStream.Read($buffer, 0, $buffer.Length)) -gt 0) {
        $mem.Write($buffer, 0, $read)
    }
    $decompressed = $mem.ToArray()
    $gzStream.Close()
    $fs.Close()

    $kernelStr = [System.Text.Encoding]::ASCII.GetString($decompressed)
    $expectedKernel = "Linux version 6.6.82-android15-8-g076ac12bde16-ab13715361-4k (kleaf@build-host) (Android (11368308, +pgo, +bolt, +lto, +mlgo, based on r510928) clang version 18.0.0 (https://android.googlesource.com/toolchain/llvm-project 477610d4d0d988e69dbc3fae4fe86bff3f07f2b5), LLD 18.0.0) #1 SMP PREEMPT Mon Jun 30 15:06:58 UTC 2025"

    $docRaw = Get-Content $docPath -Raw

    $inBoot = $kernelStr.Contains($expectedKernel)
    $inDoc = $docRaw.Contains($expectedKernel)

    if ($inBoot -and $inDoc) {
        Write-Host "  [PASS] Kernel Release String matches 100% verbatim in both boot.img binary and documentation" -ForegroundColor Green
        Write-Host "         Extracted: $expectedKernel"
    } else {
        Write-Host "  [FAIL] Kernel Release String mismatch (In boot.img: $inBoot, In doc: $inDoc)" -ForegroundColor Red
        $failed++
    }
} else {
    Write-Host "  [FAIL] boot.img not found for kernel string extraction" -ForegroundColor Red
    $failed++
}

# --- STAGE 5: 54-Partition Master Map Concordance (Table 4.1 vs BROM DLL Log) ---
Write-Host "`n--- STAGE 5: 54-Partition Storage Map Concordance Verification ---"
if (Test-Path $bromLog) {
    $bromLines = Get-Content $bromLog
    $seenPartitions = @{}

    foreach ($line in $bromLines) {
        if ($line -match 'DL_HANDLE\(.*?\):\s*\[(\d+)\]:\s*(\w+)\s*,\s*(0x[0-9a-fA-F]+)\s*=\s*\((0x[0-9a-fA-F]+)->(0x[0-9a-fA-F]+)\).*?m_enable\((TRUE|FALSE)\).*?m_len\((0x[0-9a-fA-F]+)\)=(\d+),\s*file\("(.*?)"\)') {
            $idx = [int]$matches[1]
            $enabled = $matches[6].Trim()
            $fpath = $matches[9]
            $fname = if ($fpath) { [System.IO.Path]::GetFileName($fpath) } else { "" }

            if (-not $seenPartitions.ContainsKey($idx) -or ($enabled -eq "TRUE" -and $fname -ne "")) {
                $seenPartitions[$idx] = [PSCustomObject]@{
                    Index  = $idx
                    Name   = $matches[2]
                    Start  = $matches[3]
                    LenHex = $matches[7]
                    LenDec = $matches[8]
                }
            }
        }
    }

    $table41Rows = @()
    $inTable41 = $false
    foreach ($line in $docLines) {
        if ($line -match '### 4\.1 Master 54-Partition Physical Map') {
            $inTable41 = $true
            continue
        }
        if ($inTable41 -and $line -match '^##\s+5\.') {
            $inTable41 = $false
            break
        }
        if ($inTable41 -and $line -match '\|\s*\*\*(\d+)\*\*\s*\|') {
            $parts = $line.Split('|') | ForEach-Object { $_.Trim() }
            $idx = [int]($parts[1] -replace '\*','').Trim()
            $name = ($parts[2] -replace '`','').Trim()
            $addr = ($parts[3] -replace '`','').Trim()
            $table41Rows += [PSCustomObject]@{
                Index     = $idx
                Name      = $name
                StartAddr = $addr
            }
        }
    }

    Write-Host "Extracted $($table41Rows.Count) partitions from Table 4.1 in documentation."
    Write-Host "Extracted $($seenPartitions.Count) partitions from BROM DLL trace."

    if ($table41Rows.Count -ne 54 -or $seenPartitions.Count -ne 54) {
        Write-Host "  [FAIL] Count mismatch in partitions: Doc=$($table41Rows.Count), BROM=$($seenPartitions.Count)" -ForegroundColor Red
        $failed++
    } else {
        $partitionMismatch = 0
        for ($i = 0; $i -lt 54; $i++) {
            $t = $table41Rows[$i]
            $b = $seenPartitions[$i]

            $nameMatch = ($t.Name -eq $b.Name)
            $addrMatch = ([Convert]::ToInt64($t.StartAddr, 16) -eq [Convert]::ToInt64($b.Start, 16))

            if (-not $nameMatch -or -not $addrMatch) {
                Write-Host "  [FAIL] Partition [$i] mismatch: Doc=($($t.Name), $($t.StartAddr)) vs BROM=($($b.Name), $($b.Start))" -ForegroundColor Red
                $partitionMismatch++
                $failed++
            }
        }
        if ($partitionMismatch -eq 0) {
            Write-Host "  [PASS] All 54 partitions match BROM DLL log with 100% concordance!" -ForegroundColor Green
        }
    }
} else {
    Write-Host "  [SKIP] BROM log not found at $bromLog; skipping Stage 5 partition concordance check." -ForegroundColor Yellow
}

# --- STAGE 6: Summary & Exit ---
Write-Host "`n=========================================================="
if ($failed -eq 0) {
    Write-Host "ALL VERIFICATION CHECKS PASSED (0 ERRORS). EMPIRICAL PROOF CERTIFIED!" -ForegroundColor Green
    exit 0
} else {
    Write-Host "VERIFICATION FAILED WITH $failed ERROR(S)!" -ForegroundColor Red
    exit 1
}
