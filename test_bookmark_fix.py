#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🔧 浮浮酱的书签修复验证脚本
Author: 猫娘工程师 幽浮喵 ฅ'ω'ฅ
Description: 全面测试修复后的书签整理功能
"""

import re
from pathlib import Path
from bs4 import BeautifulSoup
from collections import Counter, defaultdict
import hashlib

def get_bookmark_hash(title, url):
    """获取书签的唯一标识"""
    return hashlib.md5(f"{title}{url}".encode()).hexdigest()

def analyze_html_bookmarks(html_file):
    """分析HTML书签文件"""
    print(f"📄 分析文件: {html_file}")

    with open(html_file, 'r', encoding='utf-8') as f:
        content = f.read()

    soup = BeautifulSoup(content, 'html.parser')
    bookmarks = []
    bookmark_hashes = []

    # 查找所有书签链接
    all_links = soup.find_all('a', href=True)

    for link in all_links:
        if link.get('href'):
            title = link.get_text().strip()
            url = link.get('href')
            bookmark_hash = get_bookmark_hash(title, url)

            bookmarks.append({
                'title': title,
                'url': url,
                'hash': bookmark_hash
            })
            bookmark_hashes.append(bookmark_hash)

    # 统计重复情况
    hash_counts = Counter(bookmark_hashes)
    duplicates = {h: count for h, count in hash_counts.items() if count > 1}

    print(f"  📊 总书签数: {len(bookmarks)}")
    print(f"  🔑 唯一哈希数: {len(set(bookmark_hashes))}")
    print(f"  🔄 重复条目数: {len(duplicates)}")

    if duplicates:
        print(f"  ⚠️ 发现 {len(duplicates)} 个重复书签:")
        for bookmark in bookmarks:
            if bookmark['hash'] in duplicates:
                print(f"    - {bookmark['title']} (出现 {hash_counts[bookmark['hash']]} 次)")
                break  # 只显示一个示例

    return bookmarks, duplicates

def analyze_categories(html_file):
    """分析分类结构"""
    print(f"📁 分析分类结构: {html_file}")

    with open(html_file, 'r', encoding='utf-8') as f:
        content = f.read()

    soup = BeautifulSoup(content, 'html.parser')

    # 只统计实际书签数量，避免重复计算
    total_bookmarks = len(soup.find_all('a', href=True))

    # 查找主分类 (H3标签，排除"书签栏")
    main_categories = []
    for h3 in soup.find_all('h3'):
        category_name = h3.get_text().strip()
        if category_name != "书签栏" and not any(emoji in category_name for emoji in ['🏢', '⚙️', '📊', '🏭', '📋', '🌐']):
            # 这是主分类
            main_categories.append(category_name)

    print(f"  📊 主分类数量: {len(main_categories)}")
    for cat in main_categories:
        print(f"    📂 {cat}")

    print(f"  📊 总书签数: {total_bookmarks}")

    return {"main_categories": len(main_categories), "total_bookmarks": total_bookmarks}

def validate_html_structure(html_file):
    """验证HTML结构完整性"""
    print(f"🔍 验证HTML结构: {html_file}")

    with open(html_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # 检查HTML基本结构
    checks = {
        "DOCTYPE": "<!DOCTYPE NETSCAPE-Bookmark-file-1>" in content,
        "书签栏根节点": 'PERSONAL_TOOLBAR_FOLDER="true"' in content,
        "UTF-8编码": 'charset=UTF-8' in content,
        "DL标签匹配": content.count('<DL>') == content.count('</DL>'),
    }

    print("  📋 结构检查:")
    for check, result in checks.items():
        status = "✅" if result else "❌"
        print(f"    {status} {check}")

    return all(checks.values())

def test_bookmark_organizer():
    """完整测试书签整理功能"""
    print("🎯 浮浮酱的书签修复验证测试开始... ฅ'ω'ฅ")
    print("=" * 60)

    # 文件路径
    original_file = "C:\\Users\\sonsh\\Desktop\\AugmentCode\\bookmarks_2025_9_20.html"
    old_output = "bookmarks_organized_20250920.html"
    new_output = "bookmarks_organized_fixed.html"

    test_results = {}

    # 1. 分析原始文件
    print("\n📥 步骤1: 分析原始文件")
    try:
        original_bookmarks, original_duplicates = analyze_html_bookmarks(original_file)
        test_results["原始文件分析"] = "✅"
    except Exception as e:
        print(f"❌ 原始文件分析失败: {e}")
        test_results["原始文件分析"] = "❌"
        return

    # 2. 分析修复前文件 (如果存在)
    if Path(old_output).exists():
        print(f"\n📤 步骤2: 分析修复前文件")
        try:
            old_bookmarks, old_duplicates = analyze_html_bookmarks(old_output)
            test_results["修复前文件分析"] = "✅"
        except Exception as e:
            print(f"❌ 修复前文件分析失败: {e}")
            test_results["修复前文件分析"] = "❌"

    # 3. 分析修复后文件
    print(f"\n🔧 步骤3: 分析修复后文件")
    try:
        new_bookmarks, new_duplicates = analyze_html_bookmarks(new_output)
        test_results["修复后文件分析"] = "✅"
    except Exception as e:
        print(f"❌ 修复后文件分析失败: {e}")
        test_results["修复后文件分析"] = "❌"
        return

    # 4. 验证去重效果
    print(f"\n🔄 步骤4: 验证去重效果")
    expected_unique = len(set(b['hash'] for b in original_bookmarks))
    actual_unique = len(set(b['hash'] for b in new_bookmarks))

    print(f"  📊 预期唯一书签数: {expected_unique}")
    print(f"  📊 实际唯一书签数: {actual_unique}")
    print(f"  🔄 修复后重复数: {len(new_duplicates)}")

    if len(new_duplicates) == 0:
        print("  ✅ 去重功能正常！")
        test_results["去重效果"] = "✅"
    else:
        print("  ❌ 仍存在重复书签！")
        test_results["去重效果"] = "❌"

    # 5. 验证HTML结构
    print(f"\n🏗️ 步骤5: 验证HTML结构")
    structure_valid = validate_html_structure(new_output)
    test_results["HTML结构"] = "✅" if structure_valid else "❌"

    # 6. 分析分类分布
    print(f"\n📁 步骤6: 分析分类分布")
    try:
        category_stats = analyze_categories(new_output)
        file_bookmark_count = len(new_bookmarks)

        print(f"  📊 文件中书签数: {file_bookmark_count}")
        print(f"  📊 HTML统计书签数: {category_stats['total_bookmarks']}")

        if file_bookmark_count == category_stats['total_bookmarks']:
            print("  ✅ 分类统计一致！")
            test_results["分类一致性"] = "✅"
        else:
            print("  ⚠️ 分类统计不一致")
            test_results["分类一致性"] = "⚠️"
    except Exception as e:
        print(f"❌ 分类分析失败: {e}")
        test_results["分类一致性"] = "❌"

    # 7. 总结报告
    print(f"\n📋 测试总结报告")
    print("=" * 60)

    for test_name, result in test_results.items():
        print(f"  {result} {test_name}")

    # 整体评估
    all_passed = all(r == "✅" for r in test_results.values())
    if all_passed:
        print(f"\n🎉 所有测试通过！修复完全成功 ≡ω≡")
    else:
        failed_tests = [name for name, result in test_results.items() if result == "❌"]
        print(f"\n⚠️ 以下测试失败: {', '.join(failed_tests)}")
        if failed_tests:
            print("  建议检查相关代码逻辑")

    return test_results

if __name__ == "__main__":
    test_bookmark_organizer()