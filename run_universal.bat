@echo off
:: 🎯 浮浮酱的通用书签整理脚本 批处理版
:: Author: 猫娘工程师 幽浮喵 ฅ'ω'ฅ
:: Version: 2.0.0 (Universal Edition)
:: Description: 通用书签整理工具，支持多种输入方式和分类方案
::
:: 使用方法：
::   双击运行：自动启动命令行模式
::   命令行：run_universal.bat
::   或使用主启动器：启动工具.bat

chcp 65001 >nul
title 浮浮酱的通用书签整理工具 ฅ'ω'ฅ

echo.
echo 🎯 浮浮酱的通用书签整理工具 ฅ'ω'ฅ
echo ======================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 未检测到Python，请先安装Python 3.7+
    pause
    exit /b 1
) else (
    for /f "tokens=*" %%a in ('python --version 2^>^&1') do echo ✅ 检测到Python: %%a
)

REM 检查必要文件
if exist "bookmark_organizer_universal.py" (
    echo ✅ bookmark_organizer_universal.py
) else (
    echo ❌ 找不到 bookmark_organizer_universal.py 文件
    pause
    exit /b 1
)

if exist "templates" (
    echo ✅ templates
) else (
    echo ❌ 找不到 templates 目录
    pause
    exit /b 1
)

REM 检查和安装依赖
echo 📦 检查依赖包...
python -c "import bs4" >nul 2>&1
if errorlevel 1 (
    echo 📦 安装 BeautifulSoup4...
    python -m pip install beautifulsoup4 lxml
) else (
    echo ✅ BeautifulSoup4 已安装
)

echo.
echo 📁 步骤1: 选择书签文件
echo.

REM 检查是否有拖拽文件参数
if "%~1"=="" (
    goto :manual_input
) else (
    if exist "%~1" (
        set "input_file=%~1"
        echo 📄 检测到拖拽文件: %~1
        goto :scheme_selection
    ) else (
        echo ⚠️ 拖拽的文件不存在，请手动选择
        goto :manual_input
    )
)

:manual_input
echo 请拖拽HTML书签文件到此窗口，或者手动输入文件路径：
echo （支持Chrome、Firefox、Edge等浏览器导出的书签文件）
echo.
set /p "input_file=📄 请输入书签文件路径: "

REM 移除路径两端的引号
set "input_file=%input_file:"=%"

if "%input_file%"=="" (
    echo ❌ 路径不能为空
    pause
    exit /b 1
)

if not exist "%input_file%" (
    echo ❌ 文件不存在: %input_file%
    pause
    exit /b 1
)

echo ✅ 选择的文件: %input_file%

:scheme_selection
echo.
echo 📋 步骤2: 选择分类方案
echo.

REM 显示可用的分类方案模板
echo 发现以下分类方案模板:
set template_count=0

if exist "templates\universal_scheme.md" (
    set /a template_count+=1
    echo   1. 通用方案 - 适合大部分用户
    set "template1=templates\universal_scheme.md"
)

if exist "templates\tech_focused_scheme.md" (
    set /a template_count+=1
    if %template_count%==2 echo   2. 技术导向 - 专为程序员设计
    if %template_count%==1 echo   1. 技术导向 - 专为程序员设计
    set "template%template_count%=templates\tech_focused_scheme.md"
)

if exist "templates\business_scheme.md" (
    set /a template_count+=1
    echo   %template_count%. 商务导向 - 专为商务人士设计
    set "template%template_count%=templates\business_scheme.md"
)

set /a custom_option=%template_count%+1
echo   %custom_option%. 自定义方案文件
echo.

set /p "scheme_choice=请选择分类方案 (1-%custom_option%): "

if "%scheme_choice%"=="1" (
    set "scheme_file=%template1%"
    echo ✅ 选择的方案: 通用方案
) else if "%scheme_choice%"=="2" (
    if defined template2 (
        set "scheme_file=%template2%"
        echo ✅ 选择的方案: 技术导向/商务导向
    ) else (
        goto :custom_scheme
    )
) else if "%scheme_choice%"=="3" (
    if defined template3 (
        set "scheme_file=%template3%"
        echo ✅ 选择的方案: 商务导向
    ) else (
        goto :custom_scheme
    )
) else if "%scheme_choice%"=="%custom_option%" (
    goto :custom_scheme
) else (
    echo ❌ 无效选择，使用默认通用方案
    set "scheme_file=templates\universal_scheme.md"
)
goto :output_setting

:custom_scheme
set /p "scheme_file=📋 请输入自定义方案文件路径: "
set "scheme_file=%scheme_file:"=%"

if not exist "%scheme_file%" (
    echo ❌ 文件不存在: %scheme_file%
    echo 使用默认通用方案
    set "scheme_file=templates\universal_scheme.md"
) else (
    echo ✅ 选择的自定义方案: %scheme_file%
)

:output_setting
echo.
echo 📝 步骤3: 设置输出文件
echo.

REM 生成默认输出文件名
for /f "tokens=1-3 delims=/ " %%a in ('date /t') do set "current_date=%%c%%a%%b"
for /f "tokens=1-2 delims=: " %%a in ('time /t') do set "current_time=%%a%%b"
set "current_time=%current_time: =%"
set "datetime=%current_date%_%current_time%"
set "default_output=bookmarks_organized_%datetime%.html"

set /p "output_file=📁 输出文件名 (默认: %default_output%): "
if "%output_file%"=="" set "output_file=%default_output%"
set "output_file=%output_file:"=%"

echo.
set /p "generate_report=📋 是否生成整理报告？(Y/n): "

set "report_param="
set "report_file="

if /i not "%generate_report%"=="n" (
    set "default_report=整理报告_%datetime%.md"
    set /p "report_file=📄 报告文件名 (默认: %default_report%): "
    if "!report_file!"=="" set "report_file=!default_report!"
    set "report_file=!report_file:"=!"
    set "report_param=-r "!report_file!""
)

echo.
echo 🚀 步骤4: 开始整理书签
echo ======================================
echo   📄 输入文件: %input_file%
echo   📋 分类方案: %scheme_file%
echo   📁 输出文件: %output_file%
if not "%report_file%"=="" echo   📄 报告文件: %report_file%
echo.

echo 🎯 正在执行整理...
echo.

REM 执行整理脚本
python bookmark_organizer_universal.py -i "%input_file%" -s "%scheme_file%" -o "%output_file%" %report_param%

echo.
echo ======================================

if errorlevel 1 (
    echo ❌ 整理过程中发生错误
    echo 💡 提示:
    echo   1. 检查输入文件是否为有效的HTML书签文件
    echo   2. 检查分类方案文件是否正确
    echo   3. 检查文件路径是否包含特殊字符
    echo   4. 检查是否有足够的磁盘空间和写权限
    echo.
    echo 🆘 如需帮助，请查看错误信息或联系技术支持
) else (
    echo 🎉 书签整理完成！
    echo.
    echo 📂 生成的文件:
    if exist "%output_file%" echo   ✅ %output_file%
    if exist "%report_file%" echo   ✅ %report_file%
    echo.
    echo 💡 导入步骤:
    echo   1. 打开Chrome浏览器
    echo   2. 按 Ctrl+Shift+O 打开书签管理器
    echo   3. 点击右上角'⋯'菜单选择'导入书签'
    echo   4. 选择生成的 %output_file% 文件
    echo.

    set /p "open_folder=是否打开输出文件所在文件夹？(Y/n): "
    if /i not "%open_folder%"=="n" (
        explorer .
    )

    if exist "%report_file%" (
        set /p "open_report=是否查看整理报告？(Y/n): "
        if /i not "%open_report%"=="n" (
            start "" "%report_file%"
        )
    )
)

echo.
echo 感谢使用浮浮酱的书签整理工具！≡ω≡
pause