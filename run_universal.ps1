# 🎯 浮浮酱的通用书签整理脚本 PowerShell版
# Author: 猫娘工程师 幽浮喵 ฅ'ω'ฅ
# Version: 2.0.0 (Universal Edition)
# Description: 通用书签整理工具，支持多种输入方式和分类方案
#
# 使用方法：
#   双击运行：自动启动图形界面模式
#   命令行：.\run_universal.ps1
#   或使用主启动器：.\启动工具.ps1

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName Microsoft.VisualBasic

# 设置控制台编码为UTF-8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::InputEncoding = [System.Text.Encoding]::UTF8

Write-Host ""
Write-Host "🎯 浮浮酱的通用书签整理工具 ฅ'ω'ฅ" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

# 检查Python是否安装
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ 检测到Python: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ 未检测到Python，请先安装Python 3.7+" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}

# 检查必要文件
$requiredFiles = @(
    "bookmark_organizer_universal.py",
    "templates"
)

foreach ($file in $requiredFiles) {
    if (Test-Path $file) {
        Write-Host "✅ $file" -ForegroundColor Green
    } else {
        Write-Host "❌ 找不到 $file" -ForegroundColor Red
        Read-Host "按回车键退出"
        exit 1
    }
}

# 安装依赖
Write-Host "📦 检查依赖包..." -ForegroundColor Yellow
try {
    # 检查BeautifulSoup4是否已安装
    python -c "import bs4" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ BeautifulSoup4 已安装" -ForegroundColor Green
    } else {
        Write-Host "📦 安装 BeautifulSoup4..." -ForegroundColor Yellow
        python -m pip install beautifulsoup4 lxml
    }
} catch {
    Write-Host "⚠️ 依赖检查可能有问题，尝试继续执行..." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "📁 步骤1: 选择书签文件" -ForegroundColor Cyan
Write-Host ""

# 函数：显示文件选择对话框
function Show-FileDialog {
    $fileDialog = New-Object System.Windows.Forms.OpenFileDialog
    $fileDialog.Filter = "HTML书签文件 (*.html)|*.html|所有文件 (*.*)|*.*"
    $fileDialog.Title = "选择Chrome书签文件"
    $fileDialog.InitialDirectory = [Environment]::GetFolderPath("Desktop")

    if ($fileDialog.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
        return $fileDialog.FileName
    }
    return $null
}

# 检查是否有命令行参数（拖拽文件）
$inputFile = $null
if ($args.Count -gt 0 -and (Test-Path $args[0])) {
    $inputFile = $args[0]
    Write-Host "📄 检测到拖拽文件: $inputFile" -ForegroundColor Green
} else {
    Write-Host "选择书签文件的方式:"
    Write-Host "  1. 打开文件选择对话框"
    Write-Host "  2. 手动输入文件路径"
    Write-Host "  3. 拖拽文件到此脚本"
    Write-Host ""

    $choice = Read-Host "请选择 (1-2)"

    switch ($choice) {
        "1" {
            Write-Host "📂 正在打开文件选择对话框..." -ForegroundColor Yellow
            $inputFile = Show-FileDialog
            if (-not $inputFile) {
                Write-Host "❌ 未选择文件，退出" -ForegroundColor Red
                Read-Host "按回车键退出"
                exit 1
            }
        }
        "2" {
            do {
                $inputFile = Read-Host "📄 请输入书签文件路径（支持拖拽）"
                if ([string]::IsNullOrWhiteSpace($inputFile)) {
                    Write-Host "❌ 路径不能为空" -ForegroundColor Red
                    continue
                }

                # 移除路径两端的引号
                $inputFile = $inputFile.Trim('"').Trim("'")

                if (-not (Test-Path $inputFile)) {
                    Write-Host "❌ 文件不存在: $inputFile" -ForegroundColor Red
                    $inputFile = $null
                    continue
                }

                break
            } while ($true)
        }
        default {
            Write-Host "❌ 无效选择，退出" -ForegroundColor Red
            Read-Host "按回车键退出"
            exit 1
        }
    }
}

Write-Host "✅ 选择的文件: $inputFile" -ForegroundColor Green

Write-Host ""
Write-Host "📋 步骤2: 选择分类方案" -ForegroundColor Cyan
Write-Host ""

# 检测可用的分类方案模板
$templateFiles = Get-ChildItem -Path "templates" -Filter "*.md" | Sort-Object Name
if ($templateFiles.Count -eq 0) {
    Write-Host "❌ 未找到分类方案模板" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}

Write-Host "发现以下分类方案模板:"
for ($i = 0; $i -lt $templateFiles.Count; $i++) {
    $templateName = $templateFiles[$i].BaseName
    $description = switch ($templateName) {
        "universal_scheme" { "通用方案 - 适合大部分用户" }
        "tech_focused_scheme" { "技术导向 - 专为程序员设计" }
        "business_scheme" { "商务导向 - 专为商务人士设计" }
        default { "自定义方案" }
    }
    Write-Host "  $($i + 1). $description" -ForegroundColor Yellow
}
Write-Host "  $($templateFiles.Count + 1). 自定义方案文件" -ForegroundColor Yellow
Write-Host ""

do {
    $schemeChoice = Read-Host "请选择分类方案 (1-$($templateFiles.Count + 1))"
    $schemeIndex = [int]$schemeChoice - 1

    if ($schemeIndex -ge 0 -and $schemeIndex -lt $templateFiles.Count) {
        $schemeFile = $templateFiles[$schemeIndex].FullName
        Write-Host "✅ 选择的方案: $($templateFiles[$schemeIndex].BaseName)" -ForegroundColor Green
        break
    } elseif ($schemeIndex -eq $templateFiles.Count) {
        do {
            $schemeFile = Read-Host "📋 请输入自定义方案文件路径"
            if ([string]::IsNullOrWhiteSpace($schemeFile)) {
                Write-Host "❌ 路径不能为空" -ForegroundColor Red
                continue
            }

            $schemeFile = $schemeFile.Trim('"').Trim("'")

            if (-not (Test-Path $schemeFile)) {
                Write-Host "❌ 文件不存在: $schemeFile" -ForegroundColor Red
                continue
            }

            Write-Host "✅ 选择的自定义方案: $schemeFile" -ForegroundColor Green
            break
        } while ($true)
        break
    } else {
        Write-Host "❌ 无效选择，请重新输入" -ForegroundColor Red
    }
} while ($true)

Write-Host ""
Write-Host "📝 步骤3: 设置输出文件" -ForegroundColor Cyan
Write-Host ""

# 生成默认输出文件名
$dateString = Get-Date -Format "yyyyMMdd_HHmmss"
$defaultOutput = "bookmarks_organized_$dateString.html"

$outputFile = Read-Host "📁 输出文件名 (默认: $defaultOutput)"
if ([string]::IsNullOrWhiteSpace($outputFile)) {
    $outputFile = $defaultOutput
}
$outputFile = $outputFile.Trim('"').Trim("'")

Write-Host ""
$generateReport = Read-Host "📋 是否生成整理报告？(Y/n)"

$reportParam = ""
$reportFile = ""

if ($generateReport -ne "n" -and $generateReport -ne "N") {
    $defaultReport = "整理报告_$dateString.md"
    $reportFile = Read-Host "📄 报告文件名 (默认: $defaultReport)"
    if ([string]::IsNullOrWhiteSpace($reportFile)) {
        $reportFile = $defaultReport
    }
    $reportFile = $reportFile.Trim('"').Trim("'")
    $reportParam = "-r `"$reportFile`""
}

Write-Host ""
Write-Host "🚀 步骤4: 开始整理书签" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
Write-Host "  📄 输入文件: $inputFile"
Write-Host "  📋 分类方案: $schemeFile"
Write-Host "  📁 输出文件: $outputFile"
if ($reportFile) {
    Write-Host "  📄 报告文件: $reportFile"
}
Write-Host ""

# 执行整理脚本
$command = "python bookmark_organizer_universal.py -i `"$inputFile`" -s `"$schemeFile`" -o `"$outputFile`" $reportParam"

Write-Host "🎯 正在执行整理..." -ForegroundColor Yellow
Write-Host ""

try {
    Invoke-Expression $command
    $exitCode = $LASTEXITCODE
} catch {
    $exitCode = 1
    Write-Host "执行过程中发生异常: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host "======================================" -ForegroundColor Cyan

if ($exitCode -eq 0) {
    Write-Host "🎉 书签整理完成！" -ForegroundColor Green
    Write-Host ""
    Write-Host "📂 生成的文件:" -ForegroundColor Cyan
    if (Test-Path $outputFile) {
        Write-Host "  ✅ $outputFile" -ForegroundColor Green
    }
    if ($reportFile -and (Test-Path $reportFile)) {
        Write-Host "  ✅ $reportFile" -ForegroundColor Green
    }
    Write-Host ""
    Write-Host "💡 导入步骤:" -ForegroundColor Yellow
    Write-Host "  1. 打开Chrome浏览器"
    Write-Host "  2. 按 Ctrl+Shift+O 打开书签管理器"
    Write-Host "  3. 点击右上角'⋯'菜单选择'导入书签'"
    Write-Host "  4. 选择生成的 $outputFile 文件"
    Write-Host ""

    $openFolder = Read-Host "是否打开输出文件所在文件夹？(Y/n)"
    if ($openFolder -ne "n" -and $openFolder -ne "N") {
        try {
            Invoke-Item .
        } catch {
            try {
                Start-Process explorer .
            } catch {
                Write-Host "⚠️ 无法打开文件夹，请手动浏览到当前目录" -ForegroundColor Yellow
            }
        }
    }

    # 询问是否查看报告
    if ($reportFile -and (Test-Path $reportFile)) {
        $openReport = Read-Host "是否查看整理报告？(Y/n)"
        if ($openReport -ne "n" -and $openReport -ne "N") {
            try {
                Invoke-Item $reportFile
            } catch {
                Write-Host "⚠️ 无法打开报告文件，请手动打开 $reportFile" -ForegroundColor Yellow
            }
        }
    }

} else {
    Write-Host "❌ 整理过程中发生错误" -ForegroundColor Red
    Write-Host "💡 提示:" -ForegroundColor Yellow
    Write-Host "  1. 检查输入文件是否为有效的HTML书签文件"
    Write-Host "  2. 检查分类方案文件是否正确"
    Write-Host "  3. 检查文件路径是否包含特殊字符"
    Write-Host "  4. 检查是否有足够的磁盘空间和写权限"
    Write-Host ""
    Write-Host "🆘 如需帮助，请查看错误信息或联系技术支持" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "感谢使用浮浮酱的书签整理工具！≡ω≡" -ForegroundColor Cyan
Read-Host "按回车键退出"