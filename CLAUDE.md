# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

这是一个Python单文件应用程序，专门用于智能整理Chrome浏览器导出的HTML书签文件。项目由"猫娘工程师 幽浮喵"开发，采用BeautifulSoup进行HTML解析，使用模糊匹配算法实现书签的智能分类。

## 技术栈

- **语言**: Python 3.7+
- **主要依赖**:
  - `beautifulsoup4>=4.12.0` (HTML解析核心)
  - `lxml>=4.9.0` (XML/HTML解析引擎)
- **架构**: 单体架构，面向对象设计

## 常用开发命令

### 环境配置
```bash
# 安装依赖
pip install -r requirements_bookmark.txt
```

### 运行应用
```bash
# 方法1: 使用Windows批处理 (推荐)
run_bookmark_organizer.bat

# 方法2: 命令行直接运行
python bookmark_organizer.py -i "原始书签.html" -s "浮浮酱的书签整理方案.md" -o "整理后书签.html" -r "整理报告.md"

# 方法3: PowerShell脚本
./run_bookmark_organizer.ps1
```

### 测试
```bash
# 运行测试工具
python test_bookmark_organizer.py
```

## 核心架构

### 主要组件
```
BookmarkOrganizer (主控制器)
├── BookmarkItem (书签数据模型)
├── CategoryRule (分类规则模型)
├── HTML解析器 (BeautifulSoup递归解析)
├── 智能分类器 (模糊匹配算法)
└── HTML生成器 (Chrome格式输出)
```

### 核心类设计

- **`BookmarkOrganizer`**: 主整理器，包含所有核心业务逻辑
  - `parse_html_bookmarks()`: 递归解析Chrome书签HTML结构
  - `classify_bookmarks()`: 使用三层匹配算法(精确/模糊/包含)进行智能分类
  - `generate_html_bookmarks()`: 生成符合Chrome导入标准的HTML输出
  - `generate_report()`: 生成详细的分类统计报告

- **`BookmarkItem`**: 书签数据类，包含title、url、add_date、icon等属性
- **`CategoryRule`**: 分类规则类，支持主分类/子分类的层级结构

### 智能分类算法

项目使用三层匹配策略确保100%分类覆盖率：
1. **精确匹配**: 书签标题与关键词完全匹配
2. **模糊匹配**: 使用编辑距离算法，阈值0.8
3. **包含匹配**: 字符串包含关系匹配

### 分类体系

预定义12个主分类，涵盖工作、学习、娱乐等各个方面：
- 📁 固德威工作区、💼 职业发展、🛠️ 技术学习、🤖 AI工具与服务
- 📰 资讯与学习、🌐 网络工具、📚 学习资源、🎵 音乐娱乐
- 🎮 游戏资源、🌍 下载资源、🔧 实用工具、🌟 社区平台

## 重要文件说明

- **`bookmark_organizer.py`**: 600行核心脚本，包含所有业务逻辑
- **`浮浮酱的书签整理方案.md`**: 分类规则定义文件，包含170个预分类书签
- **`requirements_bookmark.txt`**: Python依赖声明
- **批处理文件**: `run_bookmark_organizer.bat` 和 `run_bookmark_organizer.ps1` 提供一键运行

## 开发注意事项

### 已知问题
- 第208行存在硬编码路径: `D:\\github\\packy-usage-script\\浮浮酱的书签整理方案.md`
- 修改时需要将其改为相对路径或参数化

### 代码风格
- 项目采用猫娘风格注释和变量命名
- 大量使用emoji和可爱用语
- 保持与现有风格的一致性

### HTML格式要求
- 严格遵循Chrome书签导入/导出格式标准
- 使用UTF-8编码
- 保持HTML结构的层级关系

### 模糊匹配参数
- 编辑距离阈值: 0.8 (在classify_bookmarks方法中)
- 可根据实际需求调整阈值以平衡准确率和覆盖率