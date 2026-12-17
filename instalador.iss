; Inno Setup 6: gera Saida\ToramPTBR-Instalador.exe
[Setup]
AppName=Toram PT-BR
AppVersion=0.1.0
DefaultDirName={localappdata}\Programs\ToramPTBR
DefaultGroupName=Toram PT-BR
PrivilegesRequired=lowest
OutputDir=Saida
OutputBaseFilename=ToramPTBR-Instalador
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\ToramPTBR.exe

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"

[Files]
Source: "dist\ToramPTBR\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Toram PT-BR"; Filename: "{app}\ToramPTBR.exe"
Name: "{userdesktop}\Toram PT-BR"; Filename: "{app}\ToramPTBR.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ToramPTBR.exe"; Description: "Abrir o Toram PT-BR"; Flags: nowait postinstall skipifsilent
