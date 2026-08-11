[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$InstallerArgs
)

$ErrorActionPreference = "Stop"
$Repository = if ($env:NOVEL_SKILLS_REPOSITORY) {
    $env:NOVEL_SKILLS_REPOSITORY
} else {
    "abinzhao/xiaoshuo-skill-tools"
}
$Ref = if ($env:NOVEL_SKILLS_REF) { $env:NOVEL_SKILLS_REF } else { "main" }
$TempDirectory = $null

function Get-PythonCommand {
    if (Get-Command python3 -ErrorAction SilentlyContinue) {
        return @("python3")
    }
    if (Get-Command python -ErrorAction SilentlyContinue) {
        return @("python")
    }
    if (Get-Command py -ErrorAction SilentlyContinue) {
        return @("py", "-3")
    }
    throw "Python 3 is required but was not found."
}

function Get-SourceRoot {
    if ($PSScriptRoot -and
        (Test-Path (Join-Path $PSScriptRoot "installer.py")) -and
        (Test-Path (Join-Path $PSScriptRoot "skills"))) {
        return $PSScriptRoot
    }

    $script:TempDirectory = Join-Path ([System.IO.Path]::GetTempPath()) (
        "novel-skill-tools-" + [guid]::NewGuid().ToString("N")
    )
    $archive = Join-Path $script:TempDirectory "source.zip"
    $extract = Join-Path $script:TempDirectory "extract"
    New-Item -ItemType Directory -Path $extract -Force | Out-Null
    $uri = "https://github.com/$Repository/archive/refs/heads/$Ref.zip"
    Invoke-WebRequest -Uri $uri -OutFile $archive -UseBasicParsing
    Expand-Archive -Path $archive -DestinationPath $extract -Force
    $source = Get-ChildItem -Path $extract -Directory | Select-Object -First 1
    if (-not $source) {
        throw "Downloaded archive does not contain a source directory."
    }
    return $source.FullName
}

try {
    $python = Get-PythonCommand
    $sourceRoot = Get-SourceRoot
    if (-not $InstallerArgs -or $InstallerArgs.Count -eq 0) {
        $InstallerArgs = @("install")
    } elseif ($InstallerArgs[0].StartsWith("-")) {
        $InstallerArgs = @("install") + $InstallerArgs
    }
    $executable = $python[0]
    $prefix = if ($python.Count -gt 1) { $python[1..($python.Count - 1)] } else { @() }
    & $executable @prefix (Join-Path $sourceRoot "installer.py") @InstallerArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Installer exited with code $LASTEXITCODE."
    }
} finally {
    if ($TempDirectory -and (Test-Path $TempDirectory)) {
        Remove-Item -Path $TempDirectory -Recurse -Force
    }
}
