# 🎯 Bookmark Organizer Universal - Main Launcher
# Version: 3.0.0

# 设置控制台编码
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::InputEncoding = [System.Text.Encoding]::UTF8

Write-Host ""
Write-Host "🎯 Bookmark Organizer Universal ฅ'ω'ฅ" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "请选择启动方式：" -ForegroundColor Yellow
Write-Host "  1. 图形界面模式 (推荐)"
Write-Host "  2. 命令行模式"
Write-Host "  3. 查看帮助"
Write-Host ""

$choice = Read-Host "请输入选择 (1-3)"

switch ($choice) {
    "1" {
        Write-Host "🚀 启动图形界面模式..." -ForegroundColor Green
        & .\run_universal.ps1
    }
    "2" {
        Write-Host "🚀 启动命令行模式..." -ForegroundColor Green
        python bookmark_organizer_universal.py --interactive
    }
    "3" {
        Write-Host "📖 显示帮助信息..." -ForegroundColor Green
        python bookmark_organizer_universal.py --help
        Read-Host "按回车键继续"
    }
    default {
        Write-Host "❌ 无效选择" -ForegroundColor Red
        Read-Host "按回车键退出"
    }
}