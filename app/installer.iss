; Inno Setup recipe for the installer (run through build.ps1).
; Installs for the current user only, so no administrator password is needed.
; User data lives in <user folder>\FindMyTracker and is never touched, not even by uninstall.
[Setup]
AppId={{6B0E6C1D-7E0B-4B7E-9D57-2C1C5F3E8A41}
AppName=FindMy Tracker
AppVersion=1.0.0
AppPublisher=s-k-0-1
AppPublisherURL=https://github.com/s-k-0-1/esp32-findmy-tracker
DefaultDirName={autopf}\FindMy Tracker
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
AppMutex=Local\FindMyTrackerApp
OutputDir=dist
OutputBaseFilename=FindMyTracker-Setup
SetupIconFile=build\icon.ico
UninstallDisplayIcon={app}\FindMyTracker.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\FindMyTracker\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\FindMy Tracker"; Filename: "{app}\FindMyTracker.exe"
Name: "{autodesktop}\FindMy Tracker"; Filename: "{app}\FindMyTracker.exe"

[Run]
Filename: "{app}\FindMyTracker.exe"; Description: "Open FindMy Tracker"; Flags: nowait postinstall skipifsilent
