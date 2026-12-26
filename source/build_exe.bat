@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Needs: pip install -r requirements.txt, NSIS 3, and adb in platform-tools (see README).
python -m unittest test_cleaner || exit /b 1
python -m PyInstaller --noconfirm --clean --noconsole --name "گوشی پاکن بهرام" --icon "%CD%\assets\app.ico" --version-file "%CD%\version.txt" --add-data "%CD%\assets;assets" --exclude-module tkinter --exclude-module numpy --distpath .. --workpath "%TEMP%\gooshipakon-build" --specpath "%TEMP%\gooshipakon-build" app.py || exit /b 1
xcopy /e /i /y /q platform-tools "..\گوشی پاکن بهرام\platform-tools" >nul || exit /b 1
"%ProgramFiles(x86)%\NSIS\makensis.exe" /V2 /INPUTCHARSET UTF8 installer.nsi || exit /b 1
echo Done.
