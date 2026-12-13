<#
Creates, or removes, the Start menu entry that starts the Household app.

    npm --prefix window run shortcut                 create the Start menu entry
    npm --prefix window run shortcut -- -Desktop     and one on the desktop
    npm --prefix window run shortcut -- -Remove      remove both

The entry is an ordinary Windows shortcut file named Household, pointing at
the built window program, with the house icon. Nothing is written to the
registry and no administrator rights are needed. Removing it deletes the
shortcut files only; profiles and settings are not touched.
See docs/desktop-window.md.
#>
param(
    [switch]$Desktop,
    [switch]$Remove,
    # For the tests: make the entry in this folder instead of the Start menu
    # (and the desktop one in its "Desktop" subfolder).
    [string]$Folder
)

$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$program = Join-Path $project 'window\src-tauri\target\release\Household.exe'
$name = 'Household.lnk'

if ($Folder) {
    $startMenuEntry = Join-Path $Folder $name
    $desktopEntry = Join-Path (Join-Path $Folder 'Desktop') $name
} else {
    $startMenuEntry = Join-Path ([Environment]::GetFolderPath('Programs')) $name
    $desktopEntry = Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) $name
}

if ($Remove) {
    foreach ($entry in $startMenuEntry, $desktopEntry) {
        if (Test-Path -LiteralPath $entry) {
            Remove-Item -LiteralPath $entry -Force
            "Removed $entry"
        }
    }
    if ($Folder) {
        $made = Join-Path $Folder 'Desktop'
        if ((Test-Path -LiteralPath $made) -and -not (Get-ChildItem -LiteralPath $made -Force)) {
            Remove-Item -LiteralPath $made
        }
    }
    'Household is no longer in the Start menu. Your profiles and settings were not touched.'
    exit 0
}

if (-not (Test-Path -LiteralPath $program)) {
    'The window program has not been built yet. Build it first:'
    '    npm --prefix window run build'
    exit 1
}

$entries = @($startMenuEntry)
if ($Desktop) { $entries += $desktopEntry }
$shell = New-Object -ComObject WScript.Shell
foreach ($entry in $entries) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $entry) | Out-Null
    $shortcut = $shell.CreateShortcut($entry)
    $shortcut.TargetPath = $program
    $shortcut.WorkingDirectory = $project
    $shortcut.IconLocation = "$program,0"
    $shortcut.Description = 'Household: home and personal finance'
    $shortcut.Save()
    "Created $entry"
}
'Start the app by choosing Household in the Start menu.'
