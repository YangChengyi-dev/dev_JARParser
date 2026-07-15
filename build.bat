@echo off
chcp 65001 >nul
echo ============================================
echo   JARParser - 打包为独立 EXE
echo ============================================
echo.

REM 检查 PyInstaller
python -c "import PyInstaller" 2>nul
if %errorlevel% neq 0 (
    echo [1/3] 安装 PyInstaller...
    pip install pyinstaller
)

echo [2/3] 清理旧构建...
if exist build rmdir /s /q build
if exist dist  rmdir /s /q dist

echo [3/3] 打包 EXE...
pyinstaller JARParser.spec --clean --noconfirm

echo.
echo ============================================
echo   打包完成! EXE 位置: dist\JARParser.exe
echo ============================================
pause
