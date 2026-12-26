Unicode true
ManifestDPIAware true
SetCompressor /SOLID lzma
RequestExecutionLevel user

!define APP "گوشی پاکن بهرام"
!define VERSION "2.0.0"
!define PUBLISHER "پدرخوانده — مهندس بهرام بهداد"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\GooshiPakon"

Name "${APP}"
OutFile "..\نصب ${APP} 2.0.exe"
InstallDir "$LOCALAPPDATA\Programs\GooshiPakon"
InstallDirRegKey HKCU "${KEY}" "InstallLocation"
BrandingText "${PUBLISHER}"

!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"
!define MUI_ICON "assets\app.ico"
!define MUI_UNICON "assets\app.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "assets\welcome.bmp"
!define MUI_WELCOMEPAGE_TITLE "نصب ${APP}"
!define MUI_WELCOMEPAGE_TEXT "فولدرهای پرحجم گوشی اندرویدی را پیدا می‌کند و پاک می‌کند.$\r$\n$\r$\nبرای ادامه «بعدی» را بزنید."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "${APP} نصب شد"
!define MUI_FINISHPAGE_RUN "$INSTDIR\${APP}.exe"
!define MUI_FINISHPAGE_RUN_TEXT "اجرای ${APP}"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Farsi"

VIProductVersion "2.0.0.0"
VIAddVersionKey /LANG=${LANG_FARSI} "ProductName" "${APP}"
VIAddVersionKey /LANG=${LANG_FARSI} "CompanyName" "${PUBLISHER}"
VIAddVersionKey /LANG=${LANG_FARSI} "FileDescription" "نصب ${APP}"
VIAddVersionKey /LANG=${LANG_FARSI} "FileVersion" "${VERSION}"
VIAddVersionKey /LANG=${LANG_FARSI} "LegalCopyright" "${PUBLISHER}"

; The background adb server and an open window both lock files in the install folder.
!macro FREE UN
Function ${UN}Free
  IfFileExists "$INSTDIR\${APP}.exe" 0 done
  nsExec::Exec '"$INSTDIR\platform-tools\adb.exe" kill-server'
  Pop $0
  retry:
  ClearErrors
  Rename "$INSTDIR\${APP}.exe" "$INSTDIR\old.tmp"
  IfErrors 0 free
  MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "«${APP}» باز است. آن را ببندید و دوباره امتحان کنید." /SD IDCANCEL IDRETRY retry
  Abort
  free:
  Rename "$INSTDIR\old.tmp" "$INSTDIR\${APP}.exe"
  done:
FunctionEnd
!macroend
!insertmacro FREE ""
!insertmacro FREE "un."

; Only folders and files this installer creates.
!macro CLEAN
  RMDir /r "$INSTDIR\_internal"
  RMDir /r "$INSTDIR\platform-tools"
  Delete "$INSTDIR\${APP}.exe"
!macroend

Section
  Call Free
  !insertmacro CLEAN
  SetOutPath "$INSTDIR"
  File /r "..\${APP}\*.*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\${APP}.lnk" "$INSTDIR\${APP}.exe"
  CreateShortcut "$DESKTOP\${APP}.lnk" "$INSTDIR\${APP}.exe"
  WriteRegStr HKCU "${KEY}" "DisplayName" "${APP}"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${KEY}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\${APP}.exe"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${KEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  WriteRegDWORD HKCU "${KEY}" "EstimatedSize" $0
SectionEnd

Section "Uninstall"
  Call un.Free
  !insertmacro CLEAN
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\${APP}.lnk"
  Delete "$DESKTOP\${APP}.lnk"
  DeleteRegKey HKCU "Software\Pedarkhandeh\GooshiPakon"
  DeleteRegKey HKCU "${KEY}"
SectionEnd
