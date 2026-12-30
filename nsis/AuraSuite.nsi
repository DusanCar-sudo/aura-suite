; Aura Suite — Unified Modular Windows x64 Installer (NSIS 3)
; Built from clean GitHub clones. Zero hardcoded API keys or personal config.
Unicode true

!define APP_NAME "Aura Suite"
!define APP_VERSION "1.0.0"
!define APP_PUBLISHER "Aura Ecosystem"
!define APP_URL "https://github.com/DusanCar-sudo"
!define INSTALL_KEY "Software\AuraSuite"
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\AuraSuite"
!define STAGE_DIR "/mnt/onedata/projects/aura-suite-installer/stage"

Name "${APP_NAME} ${APP_VERSION}"
OutFile "/mnt/onedata/projects/aura-suite-installer/dist/AuraSuite-${APP_VERSION}-Windows-x64-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\AuraSuite"
InstallDirRegKey HKCU "${INSTALL_KEY}" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma

!include "MUI2.nsh"
!include "x64.nsh"
!include "LogicLib.nsh"
!include "WinMessages.nsh"
!include "FileFunc.nsh"

; ── UI Configuration ─────────────────────────────────────────────────────────
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Welcome to Aura Suite Setup"
!define MUI_WELCOMEPAGE_TEXT "Installs the complete Aura ecosystem in one go — built clean from GitHub with zero personal config or keys.$\r$\n$\r$\nAfter install, run 'aura-setup' to add your own API keys.$\r$\nFree API keys available from:$\r$\n  - OpenRouter: https://openrouter.ai/keys$\r$\n  - Kilo Code:  https://app.kilocode.ai$\r$\n  - NVIDIA NIM: https://build.nvidia.com"
!define MUI_FINISHPAGE_RUN "$INSTDIR\bin\aura-setup.cmd"
!define MUI_FINISHPAGE_RUN_TEXT "Run Aura Suite API Setup (OpenRouter / Kilo Code / NVIDIA NIM / Groq)"
!define MUI_FINISHPAGE_RUN_NOTCHECKED
!define MUI_FINISHPAGE_SHOWREADME "$INSTDIR\FREE-API-KEYS.txt"
!define MUI_FINISHPAGE_SHOWREADME_TEXT "View Free API Keys & Quick Start Guide"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

; ── Helpers for safe user PATH management ────────────────────────────────────
Function AddToUserPath
    ReadRegStr $0 HKCU "Environment" "Path"
    ${If} $0 == ""
        WriteRegExpandStr HKCU "Environment" "Path" "$INSTDIR\bin"
    ${Else}
        Push "$0;"
        Push "$INSTDIR\bin;"
        Call StrStr
        Pop $1
        ${If} $1 == ""
            WriteRegExpandStr HKCU "Environment" "Path" "$0;$INSTDIR\bin"
        ${EndIf}
    ${EndIf}
    SendMessage ${HWND_BROADCAST} ${WM_SETTINGCHANGE} 0 "STR:Environment" /TIMEOUT=2000
FunctionEnd

Function StrStr
    Exch $R1 ; needle
    Exch
    Exch $R2 ; haystack
    Push $R3
    Push $R4
    Push $R5
    StrLen $R3 $R1
    StrCpy $R4 0
loop:
    StrCpy $R5 $R2 $R3 $R4
    StrCmp $R5 $R1 found
    StrCmp $R5 "" notfound
    IntOp $R4 $R4 + 1
    Goto loop
found:
    StrCpy $R1 $R2 "" $R4
    Goto done
notfound:
    StrCpy $R1 ""
done:
    Pop $R5
    Pop $R4
    Pop $R3
    Exch $R1
    Exch
    Pop $R2
FunctionEnd

Function .onInit
    ${IfNot} ${RunningX64}
        MessageBox MB_OK|MB_ICONSTOP "Aura Suite requires 64-bit Windows (x64)."
        Abort
    ${EndIf}
    SetShellVarContext current
FunctionEnd

Function un.onInit
    SetShellVarContext current
FunctionEnd

; ── Sections ─────────────────────────────────────────────────────────────────
Section "Core Runtime & API Setup (Required)" SecCore
    SectionIn RO
    SetOutPath "$INSTDIR"
    File "${STAGE_DIR}\FREE-API-KEYS.txt"

    SetOutPath "$INSTDIR\node"
    File /r "${STAGE_DIR}\node\*.*"

    SetOutPath "$INSTDIR\scripts"
    File "${STAGE_DIR}\scripts\aura-setup.ps1"
    File "${STAGE_DIR}\scripts\aura-install-addon.ps1"

    SetOutPath "$INSTDIR\bin"
    File "${STAGE_DIR}\bin\aura-setup.cmd"
    File "${STAGE_DIR}\bin\aura-install-addon.cmd"

    CreateDirectory "$INSTDIR\addons"
    CreateDirectory "$SMPROGRAMS\Aura Suite"
    CreateShortCut "$SMPROGRAMS\Aura Suite\Aura Suite API Setup.lnk" "$INSTDIR\bin\aura-setup.cmd"
    CreateShortCut "$SMPROGRAMS\Aura Suite\Free API Keys Guide.lnk" "notepad.exe" "$INSTDIR\FREE-API-KEYS.txt"

    WriteUninstaller "$INSTDIR\Uninstall.exe"
    CreateShortCut "$SMPROGRAMS\Aura Suite\Uninstall Aura Suite.lnk" "$INSTDIR\Uninstall.exe"

    WriteRegStr HKCU "${INSTALL_KEY}" "InstallDir" "$INSTDIR"
    WriteRegStr HKCU "${INSTALL_KEY}" "Version" "${APP_VERSION}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "${APP_NAME}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "${APP_VERSION}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "${APP_PUBLISHER}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "URLInfoAbout" "${APP_URL}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
    WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
    WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1
SectionEnd

Section "Aura CLI & Web Client (aura, webaura)" SecCli
    SetOutPath "$INSTDIR\apps\aura-code"
    File /r "${STAGE_DIR}\apps\aura-code\*.*"
    SetOutPath "$INSTDIR\bin"
    File "${STAGE_DIR}\bin\aura.cmd"
    File "${STAGE_DIR}\bin\webaura.cmd"
    File "${STAGE_DIR}\bin\aura-codex-bridge.cmd"

    CreateShortCut "$SMPROGRAMS\Aura Suite\Aura CLI.lnk" "$INSTDIR\bin\aura.cmd"
    CreateShortCut "$SMPROGRAMS\Aura Suite\Aura Web Client.lnk" "$INSTDIR\bin\webaura.cmd"
SectionEnd

Section "Aura OP One Client (opone)" SecOpOne
    SetOutPath "$INSTDIR\apps\aura-op-one"
    File /r "${STAGE_DIR}\apps\aura-op-one\*.*"
    SetOutPath "$INSTDIR\bin"
    File "${STAGE_DIR}\bin\opone.cmd"

    CreateShortCut "$SMPROGRAMS\Aura Suite\Aura OP One.lnk" "$INSTDIR\bin\opone.cmd"
SectionEnd

Section "Aura Harness Desktop" SecHarness
    SetOutPath "$INSTDIR\desktop"
    File "${STAGE_DIR}\desktop\aura-harness.exe"
    CreateShortCut "$SMPROGRAMS\Aura Suite\Aura Harness.lnk" "$INSTDIR\desktop\aura-harness.exe"
SectionEnd

Section "AURA APIS Terminal Workspace" SecApis
    SetOutPath "$INSTDIR\desktop"
    File "${STAGE_DIR}\desktop\aura-apis.exe"
    CreateShortCut "$SMPROGRAMS\Aura Suite\AURA APIS.lnk" "$INSTDIR\desktop\aura-apis.exe"
SectionEnd

Section "Aura Voice & Dictation" SecVoice
    SetOutPath "$INSTDIR\apps\aura-mic"
    File /r "${STAGE_DIR}\apps\aura-mic\*.*"
    SetOutPath "$INSTDIR\apps\aura-voice"
    File /r "${STAGE_DIR}\apps\aura-voice\*.*"
    SetOutPath "$INSTDIR\apps\aura-voice-business"
    File /r "${STAGE_DIR}\apps\aura-voice-business\*.*"
    SetOutPath "$INSTDIR\scripts"
    File "${STAGE_DIR}\scripts\aura-dictate-win.ps1"
    SetOutPath "$INSTDIR\bin"
    File "${STAGE_DIR}\bin\ffmpeg.exe"
    File "${STAGE_DIR}\bin\aura-dictate.cmd"
    File "${STAGE_DIR}\bin\aura-mic.cmd"
    File "${STAGE_DIR}\bin\aura-voice.cmd"
    File "${STAGE_DIR}\bin\aura-voice-business.cmd"

    CreateShortCut "$SMPROGRAMS\Aura Suite\Aura Dictation.lnk" "$INSTDIR\bin\aura-dictate.cmd"
    CreateShortCut "$SMPROGRAMS\Aura Suite\Aura Voice Portal.lnk" "$INSTDIR\bin\aura-voice-business.cmd"
SectionEnd

Section "Add Aura Suite to User PATH" SecPath
    Call AddToUserPath
SectionEnd

Section /o "Create Desktop Shortcuts" SecDesktop
    ${If} ${FileExists} "$INSTDIR\desktop\aura-harness.exe"
        CreateShortCut "$DESKTOP\Aura Harness.lnk" "$INSTDIR\desktop\aura-harness.exe"
    ${EndIf}
    ${If} ${FileExists} "$INSTDIR\desktop\aura-apis.exe"
        CreateShortCut "$DESKTOP\AURA APIS.lnk" "$INSTDIR\desktop\aura-apis.exe"
    ${EndIf}
    ${If} ${FileExists} "$INSTDIR\bin\webaura.cmd"
        CreateShortCut "$DESKTOP\Aura Web Client.lnk" "$INSTDIR\bin\webaura.cmd"
    ${EndIf}
    CreateShortCut "$DESKTOP\Aura API Setup.lnk" "$INSTDIR\bin\aura-setup.cmd"
SectionEnd

; ── Section Descriptions ─────────────────────────────────────────────────────
!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
    !insertmacro MUI_DESCRIPTION_TEXT ${SecCore} "Portable Node.js 22 runtime, interactive API setup wizard (OpenRouter, Kilo Code, NVIDIA NIM, Groq), Free API Keys guide, and add-on bundle loader."
    !insertmacro MUI_DESCRIPTION_TEXT ${SecCli} "Aura CLI coding agent (aura), browser web client (webaura), and ChatGPT bridge (aura-codex-bridge). Includes prebuilt Windows ConPTY node-pty binaries."
    !insertmacro MUI_DESCRIPTION_TEXT ${SecOpOne} "Aura OP One minimal agentic client (opone)."
    !insertmacro MUI_DESCRIPTION_TEXT ${SecHarness} "Aura Harness v0.8.0 native GPU desktop workstation (cross-compiled from GitHub)."
    !insertmacro MUI_DESCRIPTION_TEXT ${SecApis} "AURA APIS v0.3.0 native GPU terminal workspace with embedded Aura Harness."
    !insertmacro MUI_DESCRIPTION_TEXT ${SecVoice} "Bundled ffmpeg.exe, Windows Dictation (aura-dictate with DirectShow mic + Groq/OpenAI/ElevenLabs STT + offline SAPI TTS), Aura Voice Portal (:7440), aura-voice, and aura-mic."
    !insertmacro MUI_DESCRIPTION_TEXT ${SecPath} "Adds Aura Suite\bin to your user PATH so commands work immediately in any new terminal."
    !insertmacro MUI_DESCRIPTION_TEXT ${SecDesktop} "Adds shortcuts for Aura Harness, AURA APIS, Aura Web Client, and API Setup to your Desktop."
!insertmacro MUI_FUNCTION_DESCRIPTION_END

; ── Uninstall ────────────────────────────────────────────────────────────────
Section "Uninstall"
    Delete "$DESKTOP\Aura Harness.lnk"
    Delete "$DESKTOP\AURA APIS.lnk"
    Delete "$DESKTOP\Aura Web Client.lnk"
    Delete "$DESKTOP\Aura API Setup.lnk"

    RMDir /r "$SMPROGRAMS\Aura Suite"
    RMDir /r "$INSTDIR\node"
    RMDir /r "$INSTDIR\apps"
    RMDir /r "$INSTDIR\bin"
    RMDir /r "$INSTDIR\desktop"
    RMDir /r "$INSTDIR\scripts"
    Delete "$INSTDIR\FREE-API-KEYS.txt"
    Delete "$INSTDIR\Uninstall.exe"
    ; Preserve addons folder only if non-empty, else remove
    RMDir "$INSTDIR\addons"
    RMDir "$INSTDIR"

    DeleteRegKey HKCU "${UNINSTALL_KEY}"
    DeleteRegKey HKCU "${INSTALL_KEY}"
SectionEnd
