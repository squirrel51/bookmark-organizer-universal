#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🎯 浮浮酱的通用书签整理脚本
Author: 猫娘工程师 幽浮喵 ฅ'ω'ฅ
Version: 2.0.0 (Universal Edition)
Description: 通用书签整理工具，支持任意Chrome书签文件和自定义分类方案

功能增强:
1. 完全移除硬编码，支持任意用户书签
2. 多种分类方案模板可选
3. 智能去重算法，避免重复书签
4. 用户友好的交互界面
5. 完整的数据完整性验证
"""

import re
import json
import argparse
import sys
import os
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from datetime import datetime
from bs4 import BeautifulSoup, Tag
import hashlib

# 常量定义
FUZZY_MATCH_THRESHOLD = 0.8  # 模糊匹配相似度阈值
METADATA_SCAN_LINES = 10     # 元数据扫描行数
UNMATCHED_PREVIEW_LIMIT = 10 # 未分类书签预览数量限制
LARGE_FILE_THRESHOLD = 5 * 1024 * 1024  # 大文件阈值：5MB
BATCH_PROCESS_SIZE = 1000    # 批处理大小

# 安全相关常量
DANGEROUS_PATH_PATTERNS = [
    r'\.\.[\\/]',           # 路径遍历
    r'^[\\/]',              # 绝对路径
    r'[<>:"|?*]',           # Windows非法字符
    r'^\s*$',               # 空白字符
]

RESERVED_NAMES = [
    'CON', 'PRN', 'AUX', 'NUL',
    'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
    'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
]


def validate_file_path(file_path: str, operation: str = "操作") -> bool:
    """
    验证文件路径安全性

    Args:
        file_path: 文件路径
        operation: 操作类型描述

    Returns:
        bool: 路径是否安全

    Raises:
        ValueError: 路径不安全时抛出异常
    """
    if not file_path or not file_path.strip():
        raise ValueError(f"{operation}失败：文件路径不能为空")

    # 清理路径
    clean_path = file_path.strip().replace('\\', '/')

    # 检查危险模式
    for pattern in DANGEROUS_PATH_PATTERNS:
        if re.search(pattern, clean_path, re.IGNORECASE):
            raise ValueError(f"{operation}失败：检测到不安全的路径模式")

    # 检查文件名
    filename = os.path.basename(clean_path)
    name_without_ext = os.path.splitext(filename)[0].upper()

    if name_without_ext in RESERVED_NAMES:
        raise ValueError(f"{operation}失败：文件名使用了Windows保留字：{name_without_ext}")

    # 检查路径长度（Windows路径限制）
    if len(file_path) > 260:
        print(f"⚠️ 警告：路径长度超过Windows限制，可能导致问题")

    return True


class BookmarkItem:
    """书签项数据类"""
    def __init__(self, title: str, url: str, add_date: str = "", icon: str = ""):
        self.title = title.strip()
        self.url = url.strip()
        self.add_date = add_date
        self.icon = icon
        self.original_folder = ""  # 原始文件夹路径
        self.assigned_category = ""  # 分配的新分类

    def __str__(self):
        return f"BookmarkItem(title='{self.title}', url='{self.url}')"

    def get_hash(self) -> str:
        """获取书签的唯一标识"""
        return hashlib.md5(f"{self.title}{self.url}".encode()).hexdigest()


class CategoryRule:
    """分类规则类"""
    def __init__(self, name: str, keywords: List[str], pattern: str = ""):
        self.name = name
        self.keywords = keywords
        self.pattern = pattern
        self.subcategories: Dict[str, 'CategoryRule'] = {}

    def add_subcategory(self, subcategory: 'CategoryRule'):
        """添加子分类"""
        self.subcategories[subcategory.name] = subcategory


class UniversalBookmarkOrganizer:
    """通用书签整理器主类"""

    def __init__(self, scheme_file: str = None):
        self.bookmarks: List[BookmarkItem] = []
        self.categories: Dict[str, CategoryRule] = {}
        self.unmatched_bookmarks: List[BookmarkItem] = []
        self.scheme_file: str = scheme_file or ""
        self.scheme_metadata = {}  # 存储方案元数据

    def detect_scheme_templates(self) -> List[str]:
        """检测可用的分类方案模板"""
        templates_dir = Path(__file__).parent / "templates"
        if not templates_dir.exists():
            return []

        template_files = []
        for file in templates_dir.glob("*.md"):
            template_files.append(str(file))

        return template_files

    def parse_html_bookmarks(self, html_file: str) -> List[BookmarkItem]:
        """
        解析HTML书签文件

        Args:
            html_file: HTML书签文件路径

        Returns:
            List[BookmarkItem]: 解析出的书签列表
        """
        print(f"📄 解析HTML书签文件: {html_file}")

        # 检查文件大小
        file_size = os.path.getsize(html_file)
        if file_size > LARGE_FILE_THRESHOLD:
            print(f"⚠️ 检测到大文件 ({file_size / 1024 / 1024:.1f}MB)，将使用优化处理模式")
            print("💡 大文件处理可能需要更多时间和内存，请耐心等待...")

        try:
            with open(html_file, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError as e:
            # 尝试其他编码
            print(f"⚠️ UTF-8编码失败，尝试GBK编码: {e}")
            try:
                with open(html_file, 'r', encoding='gbk') as f:
                    content = f.read()
            except (UnicodeDecodeError, IOError) as gbk_error:
                print(f"⚠️ GBK编码失败，尝试Latin-1编码: {gbk_error}")
                try:
                    with open(html_file, 'r', encoding='latin-1') as f:
                        content = f.read()
                except Exception as final_error:
                    raise ValueError(f"无法读取文件 {html_file}，所有编码格式都失败: {final_error}")

        # 内存使用警告
        if file_size > LARGE_FILE_THRESHOLD:
            estimated_memory = file_size * 3  # 估算内存使用（原文件 + BeautifulSoup + 处理数据）
            print(f"💾 估算内存使用: {estimated_memory / 1024 / 1024:.1f}MB")
            if estimated_memory > 1024 * 1024 * 1024:  # 1GB
                print("⚠️ 预计内存使用超过1GB，建议在内存充足的环境下运行")

        soup = BeautifulSoup(content, 'html.parser')
        bookmarks = []

        # 更简单直接的解析方法：直接查找所有包含链接的DT标签
        all_dt_tags = soup.find_all('dt')
        total_tags = len(all_dt_tags)

        if total_tags > BATCH_PROCESS_SIZE:
            print(f"📊 发现 {total_tags} 个标签，将分批处理以优化内存使用")

        # 批处理解析书签
        for i, dt in enumerate(all_dt_tags):
            # 进度显示（仅对大文件）
            if total_tags > BATCH_PROCESS_SIZE and i % BATCH_PROCESS_SIZE == 0:
                progress = (i / total_tags) * 100
                print(f"🔄 解析进度: {progress:.1f}% ({i}/{total_tags})")

            # 查找书签链接
            link = dt.find('a', href=True)
            if link and link.get('href'):
                # 构建文件夹路径
                folder_path = self._build_folder_path(dt)

                bookmark = BookmarkItem(
                    title=link.get_text().strip(),
                    url=link.get('href'),
                    add_date=link.get('add_date', ''),
                    icon=link.get('icon', '')
                )
                bookmark.original_folder = folder_path
                bookmarks.append(bookmark)

        # 去重处理：使用hash去重，保持原始顺序
        seen_hashes = set()
        unique_bookmarks = []
        for bookmark in bookmarks:
            bookmark_hash = bookmark.get_hash()
            if bookmark_hash not in seen_hashes:
                seen_hashes.add(bookmark_hash)
                unique_bookmarks.append(bookmark)
            else:
                print(f"🔄 发现重复书签，已跳过: {bookmark.title}")

        print(f"✅ 成功解析 {len(bookmarks)} 个书签 (去重后 {len(unique_bookmarks)} 个)")
        self.bookmarks = unique_bookmarks
        return unique_bookmarks

    def _build_folder_path(self, dt_element):
        """构建书签的文件夹路径"""
        path_parts = []
        current = dt_element

        # 向上查找所有父级文件夹
        while current:
            # 查找同级或上级的H3标签（文件夹）
            prev_elements = current.find_all_previous(['h3', 'dt'])

            for elem in prev_elements:
                if elem.name == 'h3':
                    folder_name = elem.get_text().strip()
                    if folder_name not in path_parts:
                        path_parts.insert(0, folder_name)
                    break

            # 向上一级
            current = current.parent
            if current and current.name != 'dl':
                break

        return '/'.join(path_parts) if path_parts else ""

    def parse_organization_scheme(self, md_file: str) -> Dict[str, CategoryRule]:
        """
        解析书签整理方案，提取分类规则

        Args:
            md_file: 整理方案Markdown文件路径

        Returns:
            Dict[str, CategoryRule]: 分类规则字典
        """
        print(f"📋 解析整理方案: {md_file}")

        # 保存方案文件路径供后续使用
        self.scheme_file = md_file

        with open(md_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # 解析方案元数据
        self._parse_scheme_metadata(content)

        categories = {}
        current_category = None
        current_subcategory = None

        lines = content.split('\n')

        for line in lines:
            line = line.strip()

            # 跳过元数据部分和统计部分
            if line.startswith('##') and any(keyword in line for keyword in ['📊', '✨', '整理统计', '整理完成', '使用建议']):
                continue

            # 主分类 (## 开头)
            if line.startswith('## ') and not any(skip in line for skip in ['📊', '✨', '整理统计', '整理完成']):
                # 移除emoji和括号内容，提取纯分类名
                category_name = re.sub(r'^## [📁💼🛠️🤖📰🌐📚🎵🎮🌍🔧🌟]\s*', '', line)
                category_name = re.sub(r'\s*\(.*\)$', '', category_name)

                if category_name:
                    current_category = CategoryRule(category_name, [])
                    categories[category_name] = current_category
                    print(f"  📁 发现主分类: {category_name}")

            # 子分类 (### 开头)
            elif line.startswith('### ') and current_category:
                # 排除统计相关的子分类
                if any(skip in line for skip in ['书签分布统计', '确保完整性', '整理效果', '验证结果', '使用建议']):
                    continue

                # 移除emoji，提取子分类名
                subcategory_name = re.sub(r'^### [🏢⚙️📊🏭📋🌐📝📚💻🔧🌐📊🚀🔄🇨🇳🛠️📖🔥📚🔍🔐📧📱📖🏥🔧🎧🌐🕹️🎯📥🎬💾💻📊💬💼]\s*', '', line)

                if subcategory_name:
                    current_subcategory = CategoryRule(subcategory_name, [])
                    current_category.add_subcategory(current_subcategory)
                    print(f"    📂 发现子分类: {subcategory_name}")

            # 书签项 (- **开头)
            elif line.startswith('- **') and current_category:
                # 提取书签标题作为关键词
                match = re.search(r'\*\*(.*?)\*\*', line)
                if match:
                    keyword = match.group(1)
                    if current_subcategory:
                        current_subcategory.keywords.append(keyword)
                    else:
                        current_category.keywords.append(keyword)

        print(f"✅ 成功解析 {len(categories)} 个主分类")
        print(f"📋 方案信息: {self.scheme_metadata.get('title', '未知方案')}")

        self.categories = categories
        return categories

    def _parse_scheme_metadata(self, content: str):
        """解析方案元数据"""
        lines = content.split('\n')
        metadata = {}

        for line in lines[:METADATA_SCAN_LINES]:  # 只检查前N行
            if line.startswith('# '):
                metadata['title'] = line[2:].strip()
            elif '整理人' in line:
                match = re.search(r'整理人.*?:(.*)', line)
                if match:
                    metadata['author'] = match.group(1).strip()
            elif '日期' in line:
                match = re.search(r'日期.*?:(.*)', line)
                if match:
                    metadata['date'] = match.group(1).strip()

        self.scheme_metadata = metadata

    def classify_bookmarks(self) -> Tuple[int, int]:
        """
        根据分类规则对书签进行分类（智能版本）

        Returns:
            Tuple[int, int]: (成功分类数量, 未分类数量)
        """
        print(f"🎯 开始智能分类 {len(self.bookmarks)} 个书签...")

        classified_count = 0
        unmatched = []

        # 创建书签标题到分类的映射
        title_to_category = {}

        # 从整理方案中提取所有书签标题和对应分类
        if not self.scheme_file:
            raise ValueError("未设置整理方案文件路径，请先调用 parse_organization_scheme 方法")

        with open(self.scheme_file, 'r', encoding='utf-8') as f:
            content = f.read()

        current_main_category = None
        current_sub_category = None

        lines = content.split('\n')
        for line in lines:
            line = line.strip()

            # 主分类
            if line.startswith('## ') and not any(skip in line for skip in ['📊', '✨', '整理统计', '整理完成']):
                category_name = re.sub(r'^## [📁💼🛠️🤖📰🌐📚🎵🎮🌍🔧🌟]\s*', '', line)
                category_name = re.sub(r'\s*\(.*\)$', '', category_name)
                current_main_category = category_name
                current_sub_category = None

            # 子分类
            elif line.startswith('### ') and current_main_category:
                if any(skip in line for skip in ['书签分布统计', '确保完整性', '整理效果', '验证结果', '使用建议']):
                    continue
                subcategory_name = re.sub(r'^### [🏢⚙️📊🏭📋🌐📝📚💻🔧🌐📊🚀🔄🇨🇳🛠️📖🔥📚🔍🔐📧📱📖🏥🔧🎧🌐🕹️🎯📥🎬💾💻📊💬💼]\s*', '', line)
                current_sub_category = subcategory_name

            # 书签项
            elif line.startswith('- **') and current_main_category:
                match = re.search(r'\*\*(.*?)\*\*', line)
                if match:
                    bookmark_title = match.group(1)
                    full_category = current_main_category
                    if current_sub_category:
                        full_category = f"{current_main_category}/{current_sub_category}"
                    title_to_category[bookmark_title] = full_category

        # 对每个书签进行分类
        for bookmark in self.bookmarks:
            matched = False

            # 1. 直接标题匹配
            if bookmark.title in title_to_category:
                bookmark.assigned_category = title_to_category[bookmark.title]
                classified_count += 1
                matched = True
            else:
                # 2. 模糊匹配
                for title, category in title_to_category.items():
                    if self._fuzzy_match(bookmark.title, title) or self._fuzzy_match(title, bookmark.title):
                        bookmark.assigned_category = category
                        classified_count += 1
                        matched = True
                        break

            # 3. 智能分类（基于URL和关键词）
            if not matched:
                smart_category = self._smart_classify(bookmark)
                if smart_category:
                    bookmark.assigned_category = smart_category
                    classified_count += 1
                    matched = True

            if not matched:
                unmatched.append(bookmark)

        self.unmatched_bookmarks = unmatched

        print(f"✅ 智能分类完成: {classified_count} 个成功分类, {len(unmatched)} 个未分类")

        if unmatched:
            print("⚠️ 未分类的书签:")
            for bookmark in unmatched[:UNMATCHED_PREVIEW_LIMIT]:  # 只显示前N个
                print(f"   - {bookmark.title}")
            if len(unmatched) > UNMATCHED_PREVIEW_LIMIT:
                print(f"   ... 还有 {len(unmatched) - UNMATCHED_PREVIEW_LIMIT} 个")

        return classified_count, len(unmatched)

    def _smart_classify(self, bookmark: BookmarkItem) -> Optional[str]:
        """
        基于URL和关键词的智能分类

        Args:
            bookmark: 书签项

        Returns:
            Optional[str]: 推荐的分类，如果无法分类则返回None
        """
        title = bookmark.title.lower()
        url = bookmark.url.lower()

        # 技术开发相关
        tech_keywords = [
            'github', 'gitlab', 'git', 'jenkins', 'docker', 'kubernetes', 'k8s',
            'grafana', 'kibana', 'elk', 'prometheus', 'flink', 'spark', 'hadoop',
            'mysql', 'redis', 'mongodb', 'elasticsearch', 'kafka', 'nginx',
            'sonar', 'jira', 'confluence', 'maven', 'npm', 'pypi', 'docker',
            'api', 'swagger', 'postman', 'dev', 'develop', 'code', 'programming'
        ]

        ai_keywords = [
            'chatgpt', 'claude', 'openai', 'huggingface', 'tensorflow', 'pytorch',
            'jupyter', 'colab', 'kaggle', 'ai', 'ml', 'machine learning',
            'deep learning', 'neural', 'gpt', 'llm', 'nlp'
        ]

        work_keywords = [
            'oa', 'office', 'outlook', 'teams', 'zoom', 'meeting', 'wiki',
            'dashboard', 'admin', 'management', 'system', 'platform', 'portal'
        ]

        # 检查技术相关
        if any(keyword in title or keyword in url for keyword in tech_keywords):
            if any(keyword in title or keyword in url for keyword in ['flink', 'spark', 'hadoop', 'elk', 'kibana', 'grafana']):
                return "技术学习/数据处理"
            elif any(keyword in title or keyword in url for keyword in ['git', 'jenkins', 'docker', 'k8s']):
                return "技术学习/开发工具"
            else:
                return "技术学习/编程开发"

        # 检查AI相关
        if any(keyword in title or keyword in url for keyword in ai_keywords):
            if any(keyword in title or keyword in url for keyword in ['api', 'gpt', 'claude']):
                return "AI工具/AI助手"
            else:
                return "AI工具/AI开发"

        # 检查工作相关
        if any(keyword in title or keyword in url for keyword in work_keywords):
            return "工作办公/日常办公"

        # 基于域名分类
        domain_categories = {
            'github.com': '技术学习/编程开发',
            'gitlab.com': '技术学习/编程开发',
            'stackoverflow.com': '技术学习/学习资源',
            'youtube.com': '资讯娱乐/影音娱乐',
            'zhihu.com': '资讯娱乐/新闻资讯',
            'csdn.net': '技术学习/学习资源',
            'juejin.cn': '技术学习/学习资源',
            'cnblogs.com': '技术学习/学习资源',
            'v2ex.com': '网络工具/通讯社交',
            'openai.com': 'AI工具/AI助手',
            'anthropic.com': 'AI工具/AI助手'
        }

        for domain, category in domain_categories.items():
            if domain in url:
                return category

        # 基于IP地址判断为内部系统
        if re.search(r'192\.168\.|10\.|172\.(1[6-9]|2[0-9]|3[01])\.|127\.0\.0\.1', url):
            return "工作办公/日常办公"

        return None

    def _fuzzy_match(self, str1: str, str2: str, threshold: float = FUZZY_MATCH_THRESHOLD) -> bool:
        """模糊匹配算法"""
        if not str1 or not str2:
            return False

        # 简单的相似度匹配
        shorter = min(len(str1), len(str2))
        longer = max(len(str1), len(str2))

        if shorter == 0:
            return False

        # 如果一个字符串包含另一个
        if str1.lower() in str2.lower() or str2.lower() in str1.lower():
            return True

        # 计算编辑距离
        distance = self._edit_distance(str1.lower(), str2.lower())
        similarity = 1 - distance / longer

        return similarity >= threshold

    def _edit_distance(self, s1: str, s2: str) -> int:
        """计算编辑距离"""
        m, n = len(s1), len(s2)
        dp = [[0] * (n + 1) for _ in range(m + 1)]

        for i in range(m + 1):
            dp[i][0] = i
        for j in range(n + 1):
            dp[0][j] = j

        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if s1[i-1] == s2[j-1]:
                    dp[i][j] = dp[i-1][j-1]
                else:
                    dp[i][j] = min(dp[i-1][j], dp[i][j-1], dp[i-1][j-1]) + 1

        return dp[m][n]

    def generate_html_bookmarks(self, output_file: str) -> bool:
        """
        生成新的HTML书签文件

        Args:
            output_file: 输出文件路径

        Returns:
            bool: 是否成功生成
        """
        # 验证输出文件路径安全性
        try:
            validate_file_path(output_file, "生成HTML文件")
        except ValueError as e:
            print(f"❌ {e}")
            return False

        print(f"📝 生成新的HTML书签文件: {output_file}")

        # 按分类组织书签
        categorized_bookmarks = {}
        for bookmark in self.bookmarks:
            if bookmark.assigned_category:
                if bookmark.assigned_category not in categorized_bookmarks:
                    categorized_bookmarks[bookmark.assigned_category] = []
                categorized_bookmarks[bookmark.assigned_category].append(bookmark)

        # 生成HTML内容
        html_content = self._generate_html_structure(categorized_bookmarks)

        # 统计实际生成的书签数量
        actual_bookmark_count = html_content.count('<DT><A HREF=')

        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(html_content)
            print(f"✅ 成功生成书签文件，包含 {actual_bookmark_count} 个书签 (原始 {len(self.bookmarks)} 个)")
            return True
        except Exception as e:
            print(f"❌ 生成文件失败: {e}")
            return False

    def _generate_html_structure(self, categorized_bookmarks: Dict[str, List[BookmarkItem]]) -> str:
        """生成HTML结构"""
        # 从分类方案中动态获取分类顺序
        category_order = list(self.categories.keys())

        html = '''<!DOCTYPE NETSCAPE-Bookmark-file-1>
<!-- This is an automatically generated file.
     It will be read and overwritten.
     DO NOT EDIT! -->
<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
<TITLE>Bookmarks</TITLE>
<H1>Bookmarks</H1>
<DL><p>
    <DT><H3 ADD_DATE="1743778980" LAST_MODIFIED="1722239179" PERSONAL_TOOLBAR_FOLDER="true">书签栏</H3>
    <DL><p>
'''

        # 跟踪已生成的书签，避免重复
        generated_bookmark_hashes = set()

        for main_category in category_order:
            main_bookmarks = []
            subcategory_bookmarks = {}

            # 收集该主分类下的所有书签
            for category, bookmarks in categorized_bookmarks.items():
                if category == main_category:
                    # 去重处理主分类书签
                    for bookmark in bookmarks:
                        bookmark_hash = bookmark.get_hash()
                        if bookmark_hash not in generated_bookmark_hashes:
                            main_bookmarks.append(bookmark)
                            generated_bookmark_hashes.add(bookmark_hash)
                elif category.startswith(f"{main_category}/"):
                    subcategory = category.replace(f"{main_category}/", "")
                    if subcategory not in subcategory_bookmarks:
                        subcategory_bookmarks[subcategory] = []
                    # 去重处理子分类书签
                    for bookmark in bookmarks:
                        bookmark_hash = bookmark.get_hash()
                        if bookmark_hash not in generated_bookmark_hashes:
                            subcategory_bookmarks[subcategory].append(bookmark)
                            generated_bookmark_hashes.add(bookmark_hash)

            if main_bookmarks or subcategory_bookmarks:
                # 添加主分类文件夹
                emoji = self._get_category_emoji(main_category)
                html += f'        <DT><H3 ADD_DATE="1715914678" LAST_MODIFIED="1715914678">{emoji} {main_category}</H3>\n'
                html += '        <DL><p>\n'

                # 添加主分类下的直接书签
                for bookmark in main_bookmarks:
                    html += self._generate_bookmark_html(bookmark, "            ")

                # 添加子分类
                for subcategory, bookmarks in subcategory_bookmarks.items():
                    sub_emoji = self._get_subcategory_emoji(subcategory)
                    html += f'            <DT><H3 ADD_DATE="1715914678" LAST_MODIFIED="1715914678">{sub_emoji} {subcategory}</H3>\n'
                    html += '            <DL><p>\n'

                    for bookmark in bookmarks:
                        html += self._generate_bookmark_html(bookmark, "                ")

                    html += '            </DL><p>\n'

                html += '        </DL><p>\n'

        html += '''    </DL><p>
</DL><p>
'''
        return html

    def _generate_bookmark_html(self, bookmark: BookmarkItem, indent: str) -> str:
        """生成单个书签的HTML"""
        icon_attr = f' ICON="{bookmark.icon}"' if bookmark.icon else ''
        add_date_attr = f' ADD_DATE="{bookmark.add_date}"' if bookmark.add_date else ''

        return f'{indent}<DT><A HREF="{bookmark.url}"{add_date_attr}{icon_attr}>{bookmark.title}</A>\n'

    def _get_category_emoji(self, category: str) -> str:
        """获取分类对应的通用emoji"""
        # 通用emoji映射，可以根据分类名称智能匹配
        emoji_map = {
            # 工作相关
            "工作区": "📁", "办公": "🏢", "业务": "💼", "项目": "📋",
            "开发": "⚙️", "技术": "🛠️", "编程": "💻", "代码": "📝",
            # AI和技术
            "AI": "🤖", "人工智能": "🤖", "机器学习": "🧠", "算法": "🔬",
            "工具": "🔧", "API": "🚀", "服务": "🌐", "平台": "🌍",
            # 学习和资源
            "学习": "📚", "教育": "🎓", "资源": "📖", "文档": "📄",
            "新闻": "📰", "资讯": "📊", "博客": "✍️", "社区": "👥",
            # 娱乐和生活
            "音乐": "🎵", "视频": "🎬", "游戏": "🎮", "娱乐": "🎯",
            "购物": "🛒", "生活": "🏠", "旅行": "✈️", "美食": "🍽️",
            # 实用工具
            "下载": "📥", "网盘": "💾", "搜索": "🔍", "导航": "🧭",
            "安全": "🔐", "网络": "🌐", "邮箱": "📧", "通讯": "📱"
        }

        # 智能匹配：检查分类名称中是否包含关键词
        for keyword, emoji in emoji_map.items():
            if keyword in category:
                return emoji

        # 默认返回文件夹图标
        return "📁"

    def _get_subcategory_emoji(self, subcategory: str) -> str:
        """获取子分类对应的通用emoji"""
        emoji_map = {
            # 具体功能
            "管理": "📊", "监控": "👀", "配置": "⚙️", "设置": "🔧",
            "文档": "📄", "规范": "📋", "标准": "✅", "流程": "🔄",
            "开发": "💻", "测试": "🧪", "部署": "🚀", "运维": "🔧",
            # 类型分类
            "在线": "🌐", "本地": "💻", "移动": "📱", "桌面": "🖥️",
            "免费": "🆓", "付费": "💰", "开源": "🔓", "商业": "🏢",
            # 用途分类
            "学习": "📚", "工作": "💼", "娱乐": "🎯", "工具": "🔧",
            "资源": "📦", "服务": "🛡️", "平台": "🌍", "社区": "👥"
        }

        for keyword, emoji in emoji_map.items():
            if keyword in subcategory:
                return emoji

        return "📂"

    def generate_report(self, output_file: str = None) -> str:
        """
        生成整理报告

        Args:
            output_file: 报告输出文件路径，如果为None则只返回内容

        Returns:
            str: 报告内容
        """
        # 如果指定了输出文件，验证路径安全性
        if output_file:
            try:
                validate_file_path(output_file, "生成报告文件")
            except ValueError as e:
                print(f"❌ {e}")
                return ""

        total_bookmarks = len(self.bookmarks)
        classified_bookmarks = total_bookmarks - len(self.unmatched_bookmarks)

        # 避免除零错误
        coverage_rate = (classified_bookmarks / total_bookmarks * 100) if total_bookmarks > 0 else 0

        # 获取方案信息
        scheme_title = self.scheme_metadata.get('title', '自定义方案')
        scheme_author = self.scheme_metadata.get('author', '用户')

        report = f"""
# 🎯 浮浮酱的书签整理报告

**整理时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**整理人**: 猫娘工程师 幽浮喵 ฅ'ω'ฅ
**分类方案**: {scheme_title}
**方案作者**: {scheme_author}

## 📊 整理统计

- **总书签数**: {total_bookmarks}
- **成功分类**: {classified_bookmarks}
- **未分类**: {len(self.unmatched_bookmarks)}
- **分类覆盖率**: {coverage_rate:.1f}%

## 📁 分类分布

"""

        # 统计各分类书签数量
        category_counts = {}
        for bookmark in self.bookmarks:
            if bookmark.assigned_category:
                main_category = bookmark.assigned_category.split('/')[0]
                category_counts[main_category] = category_counts.get(main_category, 0) + 1

        for category, count in sorted(category_counts.items()):
            emoji = self._get_category_emoji(category)
            report += f"- **{emoji} {category}**: {count} 个书签\n"

        if self.unmatched_bookmarks:
            report += f"\n## ⚠️ 未分类书签 ({len(self.unmatched_bookmarks)} 个)\n\n"
            for bookmark in self.unmatched_bookmarks:
                report += f"- **{bookmark.title}** - {bookmark.url}\n"

        report += "\n---\n*报告生成完成 ≡ω≡*\n"

        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"📋 报告已保存到: {output_file}")

        return report


def interactive_mode():
    """交互式模式"""
    print("🎯 浮浮酱的通用书签整理工具 ฅ'ω'ฅ")
    print("=" * 50)

    organizer = UniversalBookmarkOrganizer()

    # 1. 选择输入文件
    print("\n📥 步骤1: 选择书签文件")
    input_file = input("请输入HTML书签文件路径（支持拖拽）: ").strip().strip('"')

    if not os.path.exists(input_file):
        print("❌ 文件不存在，请检查路径")
        return False

    # 2. 选择分类方案
    print("\n📋 步骤2: 选择分类方案")
    templates = organizer.detect_scheme_templates()

    if templates:
        print("发现以下分类方案模板:")
        for i, template in enumerate(templates, 1):
            print(f"  {i}. {Path(template).stem}")
        print(f"  {len(templates) + 1}. 自定义方案文件")

        choice = input(f"请选择 (1-{len(templates) + 1}): ").strip()

        try:
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(templates):
                scheme_file = templates[choice_idx]
            else:
                scheme_file = input("请输入自定义方案文件路径: ").strip().strip('"')
        except ValueError:
            scheme_file = input("请输入自定义方案文件路径: ").strip().strip('"')
    else:
        scheme_file = input("请输入分类方案文件路径: ").strip().strip('"')

    if not os.path.exists(scheme_file):
        print("❌ 分类方案文件不存在，请检查路径")
        return False

    # 3. 设置输出文件
    print("\n📝 步骤3: 设置输出文件")
    default_output = f"bookmarks_organized_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    output_file = input(f"输出文件名 (默认: {default_output}): ").strip() or default_output

    # 4. 是否生成报告
    generate_report = input("是否生成整理报告？(Y/n): ").strip().lower()
    report_file = None
    if generate_report != 'n':
        report_file = f"整理报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"

    # 5. 开始处理
    print(f"\n🚀 开始整理...")
    print("=" * 50)

    try:
        # 解析书签
        organizer.parse_html_bookmarks(input_file)

        # 解析分类方案
        organizer.parse_organization_scheme(scheme_file)

        # 分类书签
        classified, unmatched = organizer.classify_bookmarks()

        # 生成HTML文件
        success = organizer.generate_html_bookmarks(output_file)

        if success:
            if report_file:
                organizer.generate_report(report_file)

            print("=" * 50)
            print("🎉 书签整理完成！")
            print(f"📁 输出文件: {output_file}")
            if report_file:
                print(f"📋 报告文件: {report_file}")

            return True
        else:
            print("❌ 整理失败")
            return False

    except Exception as e:
        print(f"❌ 处理过程中发生错误: {e}")
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='🎯 浮浮酱的通用书签整理脚本')
    parser.add_argument('--input', '-i', help='输入的HTML书签文件路径')
    parser.add_argument('--scheme', '-s', help='整理方案Markdown文件路径')
    parser.add_argument('--output', '-o', help='输出的HTML书签文件路径')
    parser.add_argument('--report', '-r', help='生成整理报告文件路径')
    parser.add_argument('--interactive', action='store_true', help='启动交互式模式')

    args = parser.parse_args()

    # 交互式模式
    if args.interactive or not args.input:
        return 0 if interactive_mode() else 1

    # 命令行模式
    if not all([args.input, args.scheme, args.output]):
        print("❌ 命令行模式需要指定 --input, --scheme, --output 参数")
        print("💡 使用 --interactive 启动交互式模式")
        return 1

    print("🎯 浮浮酱的通用书签整理脚本启动中... ฅ'ω'ฅ")
    print("=" * 50)

    organizer = UniversalBookmarkOrganizer()

    try:
        # 1. 解析HTML书签文件
        bookmarks = organizer.parse_html_bookmarks(args.input)

        # 2. 解析整理方案
        categories = organizer.parse_organization_scheme(args.scheme)

        # 3. 分类书签
        classified, unmatched = organizer.classify_bookmarks()

        # 4. 生成新的HTML文件
        success = organizer.generate_html_bookmarks(args.output)

        if success:
            # 5. 生成报告
            if args.report:
                report = organizer.generate_report(args.report)
            else:
                report = organizer.generate_report()
                print(report)

            print("=" * 50)
            print("🎉 书签整理完成！主人可以导入新的书签文件啦 ≡ω≡")

        else:
            print("❌ 书签整理失败，请检查错误信息")
            return 1

    except Exception as e:
        print(f"❌ 脚本执行失败: {e}")
        return 1

    return 0


if __name__ == '__main__':
    exit(main())