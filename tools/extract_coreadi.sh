#!/bin/bash
# Runs inside WSL. Downloads Apple's iTunes 12.8.3 installer and extracts the CoreADI library.
# Output: ~/coreadi-work/CoreADI.fat  (universal binary; get-coreadi.ps1 keeps only the x86_64 part)
set -euo pipefail
URL="https://secure-appldnld.apple.com/itunes12/041-56365-20210413-79A5AC6D-6B0A-46EC-B399-5A381183E3BE/iTunes12.8.3.dmg"
for t in 7z cpio curl; do
  command -v "$t" >/dev/null || { echo "MISSING:$t  ->  run:  sudo apt-get install -y p7zip-full cpio curl"; exit 2; }
done
mkdir -p ~/coreadi-work && cd ~/coreadi-work
[ -s iTunes12.8.3.dmg ] || curl -fL -sS -o iTunes12.8.3.dmg "$URL"
rm -rf itunes pkg payload coreadi && mkdir -p itunes pkg payload coreadi
7z x iTunes12.8.3.dmg -oitunes >/dev/null
7z e "itunes/iTunes/Install iTunes.pkg" "CoreADI.pkg/Payload" -opkg >/dev/null
7z e pkg/Payload -opayload >/dev/null
(cd coreadi && cpio -idmu --quiet < ../payload/Payload~)
cp coreadi/System/Library/PrivateFrameworks/CoreADI.framework/Versions/A/CoreADI CoreADI.fat
echo "OK"
