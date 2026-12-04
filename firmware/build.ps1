# Build (and, only with -Upload, flash) firmware\leonardo_hid for one of the boards of
# firmware\hardware\maplebrain\avr\boards.txt.   firmware\README.md
#
#   firmware\build.ps1                               # compile for "receiver"
#   firmware\build.ps1 -Board receiver_nocdc         # compile without the USB serial port
#   firmware\build.ps1 -Upload -Port COM7            # compile, then flash through the board's serial port
#   firmware\build.ps1 -Upload -Port COM9 -Bootloader   # the board is already in its bootloader (reset double-tapped)
param(
    [ValidateSet('receiver', 'receiver_nocdc')] [string]$Board = 'receiver',
    [switch]$Upload,
    [string]$Port,
    [switch]$Bootloader,
    [string]$Cli = 'C:\Users\Yoav\dev\arduino-cli\arduino-cli.exe'
)
$ErrorActionPreference = 'Stop'
# arduino-cli looks for extra boards in <its user folder>\hardware: point that folder here, so the board entry
# lives in the repo and the installed core is left as it is.
$env:ARDUINO_DIRECTORIES_USER = $PSScriptRoot
$fqbn = "maplebrain:avr:$Board"
$sketch = Join-Path $PSScriptRoot 'leonardo_hid'
$out = Join-Path $PSScriptRoot "build\$Board"

& $Cli compile --fqbn $fqbn --build-path $out --warnings default $sketch
if ($LASTEXITCODE) { throw "compile failed ($LASTEXITCODE)" }
if (-not $Upload) { "built: $out\leonardo_hid.ino.hex (not flashed: -Upload -Port COMx)"; return }
if (-not $Port) { throw '-Upload needs -Port COMx' }
if ($Bootloader) {
    # no 1200-baud touch, no waiting for a new port: the bootloader is listening on $Port now (about 8 s)
    & $Cli upload --fqbn $fqbn --build-path $out -p $Port `
        --upload-property 'upload.use_1200bps_touch=false' --upload-property 'upload.wait_for_upload_port=false' $sketch
} else {
    & $Cli upload --fqbn $fqbn --build-path $out -p $Port $sketch
}
if ($LASTEXITCODE) { throw "upload failed ($LASTEXITCODE)" }
