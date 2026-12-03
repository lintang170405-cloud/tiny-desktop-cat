#define MyAppName "Tiny Desktop Cat"
#define MyAppVersion "4.0.0"
#define MyAppPublisher "Tiny Desktop Cat"
#define MyAppExeName "TinyDesktopCat.exe"

[Setup]
AppId={{6B20B1F4-7A17-4B68-9E2D-7D4C0F8A9C31}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\TinyDesktopCat
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputDir=output
OutputBaseFilename=TinyDesktopCat_Setup_v4
SetupIconFile=cat.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
Uninstallable=yes

[Files]
Source: "dist\TinyDesktopCat.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Tiny Desktop Cat"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\Tiny Desktop Cat"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{userstartup}\Tiny Desktop Cat"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Jalankan Tiny Desktop Cat sekarang"; Flags: nowait postinstall skipifsilent
