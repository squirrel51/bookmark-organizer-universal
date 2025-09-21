@echo off
chcp 65001 > nul
cd /d "%~dp0"

echo.
echo 🎯 Bookmark Organizer Universal ฅ'ω'ฅ
echo ==========================================
echo.
echo 请选择启动方式：
echo   1. PowerShell版本 (推荐)
echo   2. 命令行版本
echo   3. 查看帮助
echo.
set /p choice="请输入选择 (1-3): "

if "%choice%"=="1" (
    echo 🚀 启动PowerShell版本...
    powershell -ExecutionPolicy Bypass -File "run_universal.ps1"
) else if "%choice%"=="2" (
    echo 🚀 启动命令行版本...
    python bookmark_organizer_universal.py --interactive
) else if "%choice%"=="3" (
    echo 📖 显示帮助信息...
    python bookmark_organizer_universal.py --help
    pause
) else (
    echo ❌ 无效选择
    pause
)