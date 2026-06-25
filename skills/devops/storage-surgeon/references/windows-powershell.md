# Windows PowerShell Commands

For native Windows scanning. Load this reference when on Windows or WSL targeting Windows drives.

## Disk Overview
```powershell
Get-PSDrive -PSProvider FileSystem |
  Select-Object Name, Used, Free,
    @{N='Total';E={$_.Used+$_.Free}} | Format-Table -AutoSize
```

## Top Space Consumers
```powershell
Get-ChildItem "C:\Users\$env:USERNAME" -Directory |
  ForEach-Object {
    $size = (Get-ChildItem $_.FullName -Recurse -ErrorAction SilentlyContinue |
      Measure-Object -Property Length -Sum).Sum
    [PSCustomObject]@{ Folder=$_.FullName; SizeGB=[math]::Round($size/1GB,2) }
  } | Sort-Object SizeGB -Descending | Format-Table -AutoSize
```

## Large Files (>100MB)
```powershell
Get-ChildItem "C:\Users\$env:USERNAME" -Recurse -ErrorAction SilentlyContinue |
  Where-Object { $_.Length -gt 100MB } |
  Select-Object FullName, @{N='SizeMB';E={[math]::Round($_.Length/1MB,1)}} |
  Sort-Object SizeMB -Descending | Select-Object -First 50 | Format-Table -AutoSize
```

## Windows Temp Folders
```powershell
$userTemp = $env:TEMP
$s1 = (Get-ChildItem $userTemp -Recurse -ErrorAction SilentlyContinue |
  Measure-Object Length -Sum).Sum
Write-Host "User Temp ($userTemp): $([math]::Round($s1/1MB,1)) MB"

$sysTemp = "C:\Windows\Temp"
$s2 = (Get-ChildItem $sysTemp -Recurse -ErrorAction SilentlyContinue |
  Measure-Object Length -Sum).Sum
Write-Host "System Temp: $([math]::Round($s2/1MB,1)) MB"
```

## Windows Update Cache
```powershell
$wuPath = "C:\Windows\SoftwareDistribution\Download"
$size = (Get-ChildItem $wuPath -Recurse -ErrorAction SilentlyContinue |
  Measure-Object Length -Sum).Sum
Write-Host "Windows Update Cache: $([math]::Round($size/1GB,2)) GB"
```

## Recycle Bin
```powershell
$shell = New-Object -ComObject Shell.Application
$items = $shell.Namespace(0xA).Items()
$total = ($items | ForEach-Object { $_.Size } | Measure-Object -Sum).Sum
Write-Host "Recycle Bin: $([math]::Round($total/1MB,1)) MB ($($items.Count) items)"
```

## Windows Error Reporting Dumps
```powershell
@("$env:LOCALAPPDATA\Microsoft\Windows\WER",
  "C:\ProgramData\Microsoft\Windows\WER") | ForEach-Object {
  if (Test-Path $_) {
    $s = (Get-ChildItem $_ -Recurse -ErrorAction SilentlyContinue |
      Measure-Object Length -Sum).Sum
    Write-Host "WER at ${_}: $([math]::Round($s/1MB,1)) MB"
  }
}
```

## Browser Caches
```powershell
@{
  "Chrome"  = "$env:LOCALAPPDATA\Google\Chrome\User Data\Default\Cache"
  "Edge"    = "$env:LOCALAPPDATA\Microsoft\Edge\User Data\Default\Cache"
  "Firefox" = "$env:APPDATA\Mozilla\Firefox\Profiles"
}.GetEnumerator() | ForEach-Object {
  if (Test-Path $_.Value) {
    $s = (Get-ChildItem $_.Value -Recurse -ErrorAction SilentlyContinue |
      Measure-Object Length -Sum).Sum
    Write-Host "$($_.Key) Cache: $([math]::Round($s/1MB,1)) MB"
  }
}
```

## Duplicate Files (size-filtered, hash only same-size groups)
```powershell
$dir = "C:\Users\$env:USERNAME"
$filesBySize = Get-ChildItem $dir -Recurse -File -ErrorAction SilentlyContinue |
  Where-Object { $_.Length -gt 1KB } |
  Group-Object Length |
  Where-Object { $_.Count -gt 1 }

$results = foreach ($group in $filesBySize) {
  $hashes = $group.Group | ForEach-Object {
    [PSCustomObject]@{
      Hash = (Get-FileHash $_.FullName -Algorithm MD5 -ErrorAction SilentlyContinue).Hash
      Path = $_.FullName
      SizeMB = [math]::Round($_.Length / 1MB, 1)
    }
  } | Where-Object { $_.Hash -ne $null }
  $hashes | Group-Object Hash | Where-Object { $_.Count -gt 1 }
}

$results | ForEach-Object {
  $_.Group | Select-Object Path, SizeMB, Hash
} | Select-Object -First 60 | Format-Table -AutoSize
```

## Stale Files (>1 year)
```powershell
$cutoff = (Get-Date).AddDays(-365)
Get-ChildItem "C:\Users\$env:USERNAME" -Recurse -File -ErrorAction SilentlyContinue |
  Where-Object { $_.LastAccessTime -lt $cutoff } |
  Select-Object FullName, LastAccessTime,
    @{N='SizeMB';E={[math]::Round($_.Length/1MB,1)}} |
  Sort-Object SizeMB -Descending | Select-Object -First 50 | Format-Table -AutoSize
```

## Orphaned node_modules / venvs (with package.json guard)
```powershell
Get-ChildItem "C:\Users\$env:USERNAME" -Recurse -Directory -ErrorAction SilentlyContinue |
  Where-Object { $_.Name -in @('node_modules','venv','.venv','__pycache__') } |
  Where-Object {
    if ($_.Name -eq 'node_modules') {
      $parent = $_.Parent
      $hasPkg = $false
      for ($i = 0; $i -lt 3 -and $parent -ne $null; $i++) {
        if (Test-Path (Join-Path $parent.FullName "package.json")) {
          $hasPkg = $true; break
        }
        $parent = $parent.Parent
      }
      -not $hasPkg
    } else {
      $true
    }
  } |
  ForEach-Object {
    $s = (Get-ChildItem $_.FullName -Recurse -ErrorAction SilentlyContinue |
      Measure-Object Length -Sum).Sum
    [PSCustomObject]@{ Path=$_.FullName; SizeMB=[math]::Round($s/1MB,1) }
  } | Sort-Object SizeMB -Descending | Format-Table -AutoSize
```

## Orphaned App Installations (%LocalAppData%\Programs)
```powershell
$programsDir = "$env:LOCALAPPDATA\Programs"
if (Test-Path $programsDir) {
  Get-ChildItem $programsDir -Directory | ForEach-Object {
    $s = (Get-ChildItem $_.FullName -Recurse -ErrorAction SilentlyContinue |
      Measure-Object Length -Sum).Sum
    [PSCustomObject]@{ App=$_.Name; SizeMB=[math]::Round($s/1MB,1) }
  } | Sort-Object SizeMB -Descending | Format-Table -AutoSize
}
```

## Store App Cruft (%LocalAppData%\Packages)
```powershell
$packagesDir = "$env:LOCALAPPDATA\Packages"
if (Test-Path $packagesDir) {
  Get-ChildItem $packagesDir -Directory | ForEach-Object {
    $s = (Get-ChildItem $_.FullName -Recurse -ErrorAction SilentlyContinue |
      Measure-Object Length -Sum).Sum
    [PSCustomObject]@{ Package=$_.Name; SizeMB=[math]::Round($s/1GB,2) }
  } | Sort-Object SizeMB -Descending | Select-Object -First 20 | Format-Table -AutoSize
}
```

## Shadow Copies (requires admin)
```powershell
vssadmin list shadowstorage
vssadmin list shadows
```

## Deletion Commands (confirmed items only)

```powershell
# Clear %TEMP%
Remove-Item "$env:TEMP\*" -Recurse -Force -ErrorAction SilentlyContinue

# Empty Recycle Bin
Clear-RecycleBin -Force -ErrorAction SilentlyContinue

# Clear Windows Update cache (REQUIRES ADMIN)
Stop-Service -Name wuauserv -Force
Remove-Item "C:\Windows\SoftwareDistribution\Download\*" -Recurse -Force -ErrorAction SilentlyContinue
Start-Service -Name wuauserv

# Clear Chrome cache
Remove-Item "$env:LOCALAPPDATA\Google\Chrome\User Data\Default\Cache\*" -Recurse -Force -ErrorAction SilentlyContinue

# Clear WER dumps
Remove-Item "$env:LOCALAPPDATA\Microsoft\Windows\WER\*" -Recurse -Force -ErrorAction SilentlyContinue

# Delete Shadow Copies (REQUIRES ADMIN — removes restore points)
vssadmin delete shadows /all /quiet
```
