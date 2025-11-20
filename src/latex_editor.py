#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LaTeX论文自动编辑器 - v7.1版本
规则7简化：只检测 i.e. 和 e.g. 后面是否缺逗号
- 假设拼写正确（学术论文中通常如此）
- 只处理漏掉的逗号，保持简单安全
"""

import re
import argparse


class FinalLaTeXEditor:
    """最终优化的LaTeX编辑器"""
    
    def __init__(self, verbose=True):
        self.changes = []
        self.verbose = verbose
        
    def log_change(self, rule_num: int, description: str, before: str, after: str):
        """记录修改"""
        self.changes.append({
            'rule': rule_num,
            'description': description,
            'before': before[:150],
            'after': after[:150]
        })
    
    def rule1_author_formatting(self, text: str) -> str:
        """规则1: 作者名称格式化 - 完全重写版"""
        
        def format_author_names(names: str) -> str:
            """格式化作者名称列表 - 保护LaTeX命令"""
            
            # 先保护所有可能干扰的LaTeX结构
            protected = []
            
            def save_protected(match):
                idx = len(protected)
                protected.append(match.group(0))
                return f"<<<PROTECTED{idx}>>>"
            
            # 保护 $...$ 和 {...} 中的内容
            names_protected = re.sub(r'\$[^$]+\$', save_protected, names)
            names_protected = re.sub(r'\\[a-zA-Z]+(?:\{[^}]*\})?', save_protected, names_protected)
            
            # 清理多余空格
            names_protected = re.sub(r'\s+', ' ', names_protected).strip()
            
            # 分割作者：先按 "and" 分，再按逗号分
            parts = re.split(r'\s+and\s+', names_protected, flags=re.IGNORECASE)
            all_authors = []
            
            for part in parts:
                # 按逗号分割
                sub_parts = [p.strip() for p in part.split(',') if p.strip()]
                all_authors.extend(sub_parts)
            
            # 格式化输出
            if len(all_authors) <= 1:
                result = names_protected
            elif len(all_authors) == 2:
                result = f"{all_authors[0]} and {all_authors[1]}"
            else:
                # 三个或更多：A, B and C
                result = ', '.join(all_authors[:-1]) + ' and ' + all_authors[-1]
            
            # 恢复保护的内容
            for idx, content in enumerate(protected):
                result = result.replace(f"<<<PROTECTED{idx}>>>", content)
            
            return result
        
        # 处理 \author[short]{full}
        pattern = r'\\author\[([^\]]+)\]'
        matches = list(re.finditer(pattern, text))
        
        # 从后往前处理，避免位置变化
        for match in reversed(matches):
            short = match.group(1)
            start_pos = match.end()
            
            # **关键修复：跳过空白字符（包括换行）**
            while start_pos < len(text) and text[start_pos] in ' \n\t\r':
                start_pos += 1
            
            # 查找紧跟的 {full}
            if start_pos < len(text) and text[start_pos] == '{':
                # 手动匹配平衡的花括号
                level = 0
                end_pos = start_pos
                for i in range(start_pos, len(text)):
                    if text[i] == '{':
                        level += 1
                    elif text[i] == '}':
                        level -= 1
                        if level == 0:
                            end_pos = i + 1
                            break
                
                if end_pos > start_pos:
                    full = text[start_pos+1:end_pos-1]
                    original = text[match.start():end_pos]
                    
                    new_short = format_author_names(short)
                    new_full = format_author_names(full)
                    
                    # 保持原有的空白格式
                    whitespace = text[match.end():start_pos]
                    result = f"\\author[{new_short}]{whitespace}{{{new_full}}}"
                    
                    if original != result:
                        self.log_change(1, "Author formatting", original[:100], result[:100])
                        text = text[:match.start()] + result + text[end_pos:]
        
        # 处理 \markboth{first}{second}
        pattern = r'\\markboth\{'
        matches = list(re.finditer(pattern, text))
        
        for match in reversed(matches):
            start = match.end() - 1  # 从 { 开始
            
            # 提取第一个花括号内容
            level = 0
            end1 = start
            for i in range(start, len(text)):
                if text[i] == '{':
                    level += 1
                elif text[i] == '}':
                    level -= 1
                    if level == 0:
                        end1 = i + 1
                        break
            
            if end1 > start and end1 < len(text) and text[end1] == '{':
                # 提取第二个花括号内容
                level = 0
                end2 = end1
                for i in range(end1, len(text)):
                    if text[i] == '{':
                        level += 1
                    elif text[i] == '}':
                        level -= 1
                        if level == 0:
                            end2 = i + 1
                            break
                
                if end2 > end1:
                    first = text[start+1:end1-1]
                    second = text[end1+1:end2-1]
                    original = text[match.start():end2]
                    
                    new_first = format_author_names(first)
                    new_second = format_author_names(second)
                    result = f"\\markboth{{{new_first}}}{{{new_second}}}"
                    
                    if original != result:
                        self.log_change(1, "Markboth formatting", original, result)
                        text = text[:match.start()] + result + text[end2:]
        
        return text
    
    def rule2_title_capitalization(self, text: str) -> str:
        """规则2: 标题大小写 - 完全修复版（含断行保护）"""
        
        small_words = {
            'a', 'an', 'and', 'as', 'at', 'but', 'by', 'for', 'from',
            'in', 'into', 'nor', 'of', 'on', 'or', 'so', 'the', 'to',
            'up', 'yet', 'with'
        }
        
        def suggest_line_breaks(title: str, max_line_length: int = 65) -> str:
            """智能建议换行位置（可选功能）"""
            # 如果title已经有手动换行，保持不变
            if '\\\\' in title:
                return title
            
            # 如果title不长，不需要换行
            if len(title) <= max_line_length:
                return title
            
            # 寻找合适的换行点：标点后、连词后
            words = title.split()
            lines = []
            current_line = []
            current_length = 0
            
            for i, word in enumerate(words):
                word_length = len(word)
                
                # 检查是否需要换行
                if current_length + word_length + 1 > max_line_length and current_line:
                    # 在合适的位置换行
                    lines.append(' '.join(current_line))
                    current_line = [word]
                    current_length = word_length
                else:
                    current_line.append(word)
                    current_length += word_length + 1
            
            if current_line:
                lines.append(' '.join(current_line))
            
            # 只在建议换行时添加注释
            if len(lines) > 1:
                return '\\\\n'.join(lines)
            return title
        
        def capitalize_title(title: str, add_hyphen_protection: bool = True) -> str:
            """智能标题大小写（含断行保护）"""
            
            # 保护LaTeX命令和数学环境
            latex_commands = []
            
            def save_latex(match):
                idx = len(latex_commands)
                latex_commands.append(match.group(0))
                return f"<<<LATEX{idx}>>>"
            
            title_protected = title
            
            # 保护数学环境 $...$
            title_protected = re.sub(r'\$[^$]+\$', save_latex, title_protected)
            
            # 保护其他LaTeX命令
            title_protected = re.sub(r'\\[a-zA-Z]+\{[^}]*\}', save_latex, title_protected)
            title_protected = re.sub(r'\\"[{]?[a-zA-Z][}]?', save_latex, title_protected)
            title_protected = re.sub(r'\\[^a-zA-Z\s]', save_latex, title_protected)
            
            # 按空格分词
            words = title_protected.split()
            result_words = []
            
            for i, word in enumerate(words):
                if '<<<LATEX' in word:
                    parts = re.split(r'(<<<LATEX\d+>>>)', word)
                    processed_parts = []
                    
                    for part in parts:
                        if part.startswith('<<<LATEX'):
                            processed_parts.append(part)
                        elif part:
                            if '-' in part:
                                hyphen_parts = part.split('-')
                                capitalized = []
                                for hp in hyphen_parts:
                                    if hp and hp[0].islower():
                                        capitalized.append(hp[0].upper() + hp[1:])
                                    else:
                                        capitalized.append(hp)
                                processed_parts.append('-'.join(capitalized))
                            elif i == 0 or part.lower() not in small_words:
                                if part and part[0].islower():
                                    processed_parts.append(part[0].upper() + part[1:])
                                else:
                                    processed_parts.append(part)
                            else:
                                processed_parts.append(part.lower())
                    
                    result_words.append(''.join(processed_parts))
                else:
                    if '-' in word:
                        hyphen_parts = word.split('-')
                        capitalized = []
                        for hp in hyphen_parts:
                            if hp and hp[0].islower():
                                capitalized.append(hp[0].upper() + hp[1:])
                            else:
                                capitalized.append(hp)
                        result_words.append('-'.join(capitalized))
                    elif i == 0 or word.lower() not in small_words:
                        if word and word[0].islower():
                            result_words.append(word[0].upper() + word[1:])
                        else:
                            result_words.append(word)
                    else:
                        result_words.append(word.lower())
            
            result = ' '.join(result_words)
            
            # 恢复LaTeX命令
            for idx, cmd in enumerate(latex_commands):
                result = result.replace(f"<<<LATEX{idx}>>>", cmd)
            
            # **新增：添加防断行保护**
            if add_hyphen_protection and '\\\\' not in result:
                # 添加全局防断行设置（针对长标题）
                # 阈值：40字符
                if len(result) > 40:
                    # 直接在前面添加设置，不需要额外的花括号
                    result = '\\hyphenpenalty=10000 \\exhyphenpenalty=10000 ' + result
            
            return result
        
        def extract_balanced_content(text, start_pos):
            """提取平衡的花括号内容"""
            if start_pos >= len(text) or text[start_pos] != '{':
                return None, start_pos
            
            level = 0
            for i in range(start_pos, len(text)):
                if text[i] == '{':
                    level += 1
                elif text[i] == '}':
                    level -= 1
                    if level == 0:
                        return text[start_pos+1:i], i+1
            return None, start_pos
        
        # 处理 \title{...}
        pattern = r'\\title\{'
        matches = list(re.finditer(pattern, text))
        
        for match in reversed(matches):
            start_brace = match.end() - 1
            content, end_pos = extract_balanced_content(text, start_brace)
            
            if content is not None:
                original = text[match.start():end_pos]
                new_content = capitalize_title(content, add_hyphen_protection=True)
                result = f"\\title{{{new_content}}}"
                
                if original != result:
                    self.log_change(2, "Title capitalization (with hyphen protection)", 
                                  original[:100], result[:100])
                    text = text[:match.start()] + result + text[end_pos:]
        
        # 处理 \renewcommand\stitle{...}
        pattern = r'\\renewcommand\\stitle\{'
        matches = list(re.finditer(pattern, text))
        
        for match in reversed(matches):
            start_brace = match.end() - 1
            content, end_pos = extract_balanced_content(text, start_brace)
            
            if content is not None:
                original = text[match.start():end_pos]
                new_content = capitalize_title(content, add_hyphen_protection=True)
                result = f"\\renewcommand\\stitle{{{new_content}}}"
                
                if original != result:
                    self.log_change(2, "Short title capitalization (with hyphen protection)", 
                                  original[:100], result[:100])
                    text = text[:match.start()] + result + text[end_pos:]
        
        # 处理 \renewcommand{\stitle}{...}
        pattern = r'\\renewcommand\{\\stitle\}\{'
        matches = list(re.finditer(pattern, text))
        
        for match in reversed(matches):
            start_brace = match.end() - 1
            content, end_pos = extract_balanced_content(text, start_brace)
            
            if content is not None:
                original = text[match.start():end_pos]
                new_content = capitalize_title(content, add_hyphen_protection=True)
                result = f"\\renewcommand{{\\stitle}}{{{new_content}}}"
                
                if original != result:
                    self.log_change(2, "Short title capitalization (alt, with hyphen protection)", 
                                  original[:100], result[:100])
                    text = text[:match.start()] + result + text[end_pos:]
        
        return text
    
    def rule3_address_capitalization(self, text: str) -> str:
        """规则3: 地址大小写和标点格式化"""
        
        small_words = {
            'a', 'an', 'and', 'as', 'at', 'but', 'by', 'for', 'from',
            'in', 'into', 'nor', 'of', 'on', 'or', 'so', 'the', 'to',
            'up', 'yet', 'with'
        }
        
        # 常见国家名（用于备用识别）
        countries = [
            'China', 'USA', 'UK', 'France', 'Germany', 'Japan', 'India', 
            'Canada', 'Australia', 'Brazil', 'Russia', 'Italy', 'Spain',
            'Korea', 'Singapore', 'Malaysia', 'Thailand', 'Vietnam',
            'Mexico', 'Argentina', 'Netherlands', 'Belgium', 'Switzerland',
            'Poland', 'Turkey', 'South Africa', 'Israel', 'Portugal', 'Greece',
            'Ireland', 'Scotland', 'Wales', 'England', 'New Zealand',
            'Austria', 'Sweden', 'Norway', 'Denmark', 'Finland',
            'Czech Republic', 'Hungary', 'Romania', 'Bulgaria', 'Croatia',
            'Pakistan', 'Bangladesh', 'Indonesia', 'Philippines', 'Iran',
            'Iraq', 'Egypt', 'Saudi Arabia', 'UAE', 'Kuwait', 'Qatar'
        ]
        
        def is_all_caps_word(word: str) -> bool:
            r"""
            判断是否为全大写缩写词（方案一）
            
            规则：
            1. 至少2个字符
            2. 全部是大写字母、数字、连字符的组合
            3. 至少包含一个大写字母
            
            示例：
            - USA, UK, UMR, CNRS, SP2MI, IEEE → True
            - 7348-SP2MI → True (数字+连字符+大写)
            - USA. 或 USA, 或 USA\ → True (去掉标点/反斜杠后判断)
            - Department, University → False (首字母大写，但不是全大写)
            """
            # 去掉末尾的标点符号、反斜杠等特殊字符
            clean_word = word.rstrip('.,;:!?\\ ')
            
            # 至少2个字符
            if len(clean_word) < 2:
                return False
            
            # 检查是否只包含：大写字母、数字、连字符
            if not re.match(r'^[A-Z0-9-]+$', clean_word):
                return False
            
            # 必须至少包含一个大写字母
            if not re.search(r'[A-Z]', clean_word):
                return False
            
            return True
        
        def capitalize_address_segment(segment: str) -> str:
            """大小写处理（保留原有功能 + 全大写词保护）"""
            # 保护LaTeX命令
            latex_commands = {}
            counter = [0]
            
            def save_latex(match):
                placeholder = f"__LATEX_{counter[0]}__"
                latex_commands[placeholder] = match.group(0)
                counter[0] += 1
                return placeholder
            
            # 保存LaTeX命令 (如 $^{1}$)
            segment_protected = re.sub(r'\$[^$]+\$', save_latex, segment)
            segment_protected = re.sub(r'\\[a-zA-Z]+(?:\{[^}]*\})?', save_latex, segment_protected)
            
            # 处理单词
            words = segment_protected.strip().split()
            capitalized = []
            
            for i, word in enumerate(words):
                if '__LATEX_' in word:
                    # LaTeX命令，保持原样
                    capitalized.append(word)
                elif word.isdigit() or re.match(r'^\d+[A-Za-z]*$', word):
                    # 纯数字或数字+字母（如453007），保持原样
                    capitalized.append(word)
                elif is_all_caps_word(word):
                    # 【新增】全大写词（如USA, UMR, CNRS, 7348-SP2MI），保持原样
                    capitalized.append(word)
                elif i == 0 or word.lower() not in small_words:
                    # 首单词或非小词，首字母大写
                    capitalized.append(word.capitalize())
                else:
                    # 小词，全小写
                    capitalized.append(word.lower())
            
            result = ' '.join(capitalized)
            
            # 恢复LaTeX命令
            for placeholder, original in latex_commands.items():
                result = result.replace(placeholder, original)
            
            return result
        
        def format_address_punctuation(content: str) -> str:
            """
            标点格式化：
            - 优先级：编号 -> 换行符 -> 国家名
            - 非最后机构：分号;
            - 最后机构：句号.
            """
            
            # === 步骤1: 分离 Received 部分 ===
            # Received 格式: \n + \\\ + \n + \\\{\rm Received...}
            # 在文件中的实际字符：换行符 + 两个反斜杠 + 换行符 + 两个反斜杠 + {
            tail_pattern = r'(\n\\\\+\s*\n\\\\+\{\\rm.*)'
            tail_match = re.search(tail_pattern, content, re.DOTALL | re.IGNORECASE)
            
            if tail_match:
                address_only = content[:tail_match.start()].strip()
                tail_part = content[tail_match.start():]
            else:
                address_only = content.strip()
                tail_part = ''
            
            # === 步骤2: 按优先级识别机构 ===
            institutions = []
            
            # 优先级1: 检查是否有编号 ($^{1}$, $^{2}$ 等)
            number_pattern = r'\$\^[{]?(\d+)[}]?\$'
            number_matches = list(re.finditer(number_pattern, address_only))
            
            if number_matches:
                # 有编号，按编号分割
                for i in range(len(number_matches)):
                    start_pos = number_matches[i].start()
                    end_pos = number_matches[i+1].start() if i+1 < len(number_matches) else len(address_only)
                    inst_text = address_only[start_pos:end_pos].strip()
                    institutions.append(inst_text)
            else:
                # 优先级2: 没有编号，检查换行符 \\
                if '\\\\' in address_only:
                    # 按 \\ 分割
                    parts = address_only.split('\\\\')
                    for part in parts:
                        part = part.strip()
                        if part and not part.startswith('{'):  # 排除 {\rm ...}
                            institutions.append(part)
                else:
                    # 优先级3: 没有换行符，尝试按国家名分割
                    # 但只有当国家名后紧跟机构关键词时才分割
                    institution_keywords = r'(?:School|Department|Institute|College|Faculty|Center|Centre|Division|Laboratory|Lab|University)\b'
                    
                    # 构建国家名正则（按长度降序）
                    sorted_countries = sorted(countries, key=len, reverse=True)
                    country_pattern = '|'.join(re.escape(c) for c in sorted_countries)
                    
                    # 匹配：国家名 + 标点 + 可选空白 + 机构关键词
                    split_pattern = f'({country_pattern})(?:[.,;])?\\s+(?={institution_keywords})'
                    parts = re.split(split_pattern, address_only, flags=re.IGNORECASE)
                    
                    if len(parts) > 1:
                        # 重组：国家名和前面的内容配对
                        current = ''
                        for part in parts:
                            if part in sorted_countries:
                                current += part
                                if current.strip():
                                    institutions.append(current.strip())
                                current = ''
                            else:
                                current += part
                        if current.strip():
                            institutions.append(current.strip())
                    
                    # 如果没有成功分割，整个作为一个机构
                    if not institutions or len(institutions) == len(parts):
                        institutions = [address_only]
            
            # === 步骤3: 清理每个机构的末尾 ===
            cleaned = []
            for inst in institutions:
                # 去掉末尾的反斜杠
                inst = re.sub(r'\\+\s*$', '', inst.strip())
                # 去掉末尾的标点（句号、逗号、分号）
                inst = re.sub(r'[.,;]+\s*$', '', inst.strip())
                # 去掉末尾多余的空白
                inst = inst.strip()
                if inst:
                    cleaned.append(inst)
            
            # === 步骤4: 大小写处理每个机构 ===
            formatted_institutions = []
            for inst in cleaned:
                # 按逗号分段处理大小写
                segments = inst.split(',')
                capitalized_segments = []
                for seg in segments:
                    capitalized_segments.append(capitalize_address_segment(seg))
                formatted_inst = ', '.join(capitalized_segments)
                formatted_institutions.append(formatted_inst)
            
            # === 步骤5: 添加正确的标点 ===
            result_institutions = []
            for i, inst in enumerate(formatted_institutions):
                if i == len(formatted_institutions) - 1:  # 最后一个
                    result_institutions.append(inst + '.')
                else:
                    result_institutions.append(inst + ';')
            
            # === 步骤6: 重新组合 ===
            # 用 \\ 连接（保持换行格式）
            result = '\\\\\n'.join(result_institutions)
            
            # === 步骤7: 加回 tail 部分 ===
            if tail_part:
                result += tail_part
            
            return result
        
        # 使用更灵活的匹配，处理多行地址
        # 需要匹配平衡的花括号
        def find_address_blocks(text):
            """查找所有 \address{...} 块"""
            pattern = r'\\address\{'
            matches = []
            
            for match in re.finditer(pattern, text):
                start = match.end() - 1  # 从 { 开始
                level = 0
                end = start
                
                for i in range(start, len(text)):
                    if text[i] == '{':
                        level += 1
                    elif text[i] == '}':
                        level -= 1
                        if level == 0:
                            end = i + 1
                            break
                
                if end > start:
                    matches.append((match.start(), end))
            
            return matches
        
        # 查找所有address块
        address_blocks = find_address_blocks(text)
        
        # 从后往前替换（避免位置变化）
        for start, end in reversed(address_blocks):
            original = text[start:end]
            # 提取内容（去掉 \address{ 和 }）
            content = text[start+9:end-1]  # 9 = len('\\address{')
            
            # 格式化标点和大小写
            new_content = format_address_punctuation(content)
            result = f"\\address{{{new_content}}}"
            
            if original != result:
                self.log_change(3, "Address formatting (capitalization + punctuation)", 
                              original[:100], result[:100])
                text = text[:start] + result + text[end:]
        
        return text
    
    def rule4_limits_in_inline(self, text: str) -> str:
        """规则4: 内联方程中移除\\limits"""
        
        # 定义显示数学环境的开始和结束
        display_envs = [
            (r'\\begin\{equation\*?\}', r'\\end\{equation\*?\}'),
            (r'\\begin\{align\*?\}', r'\\end\{align\*?\}'),
            (r'\\begin\{gather\*?\}', r'\\end\{gather\*?\}'),
            (r'\\begin\{multline\*?\}', r'\\end\{multline\*?\}'),
            (r'\\\[', r'\\\]'),
            (r'\$\$', r'\$\$'),
        ]
        
        # 找出所有显示环境的范围
        display_ranges = []
        for start_pat, end_pat in display_envs:
            pos = 0
            while pos < len(text):
                start_match = re.search(start_pat, text[pos:])
                if not start_match:
                    break
                start_pos = pos + start_match.start()
                
                end_match = re.search(end_pat, text[pos + start_match.end():])
                if not end_match:
                    break
                end_pos = pos + start_match.end() + end_match.end()
                
                display_ranges.append((start_pos, end_pos))
                pos = end_pos
        
        def is_in_display(pos):
            for start, end in display_ranges:
                if start <= pos < end:
                    return True
            return False
        
        # 在内联数学中移除\limits
        new_text = []
        last_pos = 0
        
        for match in re.finditer(r'\\limits(?=\s*[_^]|\b)', text):
            pos = match.start()
            
            if not is_in_display(pos):
                # 检查是否在内联数学环境中
                before = text[:pos]
                
                # 检查 $...$ 环境
                dollars_before = before.count('$') - before.count('\\$')
                in_dollar = (dollars_before % 2 == 1)
                
                # 检查 \(...\) 环境
                lparen_count = len(re.findall(r'\\\(', before))
                rparen_count = len(re.findall(r'\\\)', before))
                in_paren = (lparen_count > rparen_count)
                
                # 如果在任何内联环境中，移除\limits
                if in_dollar or in_paren:
                    new_text.append(text[last_pos:pos])
                    self.log_change(4, "Remove \\\\limits from inline",
                                  text[max(0, pos-15):pos+15],
                                  text[max(0, pos-15):pos] + text[match.end():min(len(text), pos+15)])
                    last_pos = match.end()
                    continue
            
            new_text.append(text[last_pos:match.end()])
            last_pos = match.end()
        
        new_text.append(text[last_pos:])
        return ''.join(new_text)
    
    def rule5_equation_references(self, text: str) -> str:
        """规则5: 方程引用格式化 - 完善版
        
        转换规则：
        ✅ equation (1.2) → Eq. (1.2)
        ✅ equations (1.2) and (1.3) → Eqs. (1.2) and (1.3)
        ✅ equation \eqref{eq:main} → Eq. \eqref{eq:main}
        ✅ Equation (1.2) shows → Eq. (1.2) shows (句首也缩写)
        
        不转换：
        ❌ equation in (1.2) → 保持不变 (系统中的方程)
        ❌ differential equations → 保持不变 (学科名词)
        ❌ this equation → 保持不变 (泛指)
        """
        
        # ========== 步骤1: 处理 equation (编号) ==========
        # 匹配：equation + 空格 + (数字.数字编号)
        # 要求：至少包含一个点号（如 1.2, 3.5.1）排除 (2) 这种
        # 排除：equation in/of/from/for/with (编号) 通过负向前瞻
        
        pattern_eq_num = r'\bequation\s+(?!(?:in|of|from|for|with|to)\s+)(\(\d+\.\d+(?:\.\d+)*\))'
        
        def replace_eq_num(match):
            original = match.group(0)
            ref = match.group(1)
            result = f"Eq. {ref}"
            
            if original.lower() != result.lower():
                self.log_change(5, "equation (num) → Eq. (num)", original, result)
            return result
        
        text = re.sub(pattern_eq_num, replace_eq_num, text, flags=re.IGNORECASE)
        
        
        # ========== 步骤2: 处理 equation \eqref{...} 或 \ref{...} ==========
        
        pattern_eq_ref = r'\bequation\s+(\\(?:eq)?ref\{[^}]+\})'
        
        def replace_eq_ref(match):
            original = match.group(0)
            ref = match.group(1)
            result = f"Eq. {ref}"
            
            if original.lower() != result.lower():
                self.log_change(5, "equation \\ref{} → Eq. \\ref{}", original, result)
            return result
        
        text = re.sub(pattern_eq_ref, replace_eq_ref, text, flags=re.IGNORECASE)
        
        
        # ========== 步骤3: 处理 equations (多个编号) ==========
        # 需要更精确的匹配，只转换后面确实跟编号的情况
        
        # 模式3a: equations (编号) and (编号)
        pattern_eqs_and = r'\bequations\s+(\(\d+\.\d+(?:\.\d+)*\)\s+and\s+\(\d+\.\d+(?:\.\d+)*\))'
        
        def replace_eqs_and(match):
            original = match.group(0)
            refs = match.group(1)
            result = f"Eqs. {refs}"
            
            if original.lower() != result.lower():
                self.log_change(5, "equations (x) and (y) → Eqs.", original, result)
            return result
        
        text = re.sub(pattern_eqs_and, replace_eqs_and, text, flags=re.IGNORECASE)
        
        
        # 模式3b: equations (编号)-(编号) 或 (编号)–(编号)
        pattern_eqs_range = r'\bequations\s+(\(\d+\.\d+(?:\.\d+)*\)\s*[-–]\s*\(\d+\.\d+(?:\.\d+)*\))'
        
        def replace_eqs_range(match):
            original = match.group(0)
            refs = match.group(1)
            result = f"Eqs. {refs}"
            
            if original.lower() != result.lower():
                self.log_change(5, "equations (x)-(y) → Eqs.", original, result)
            return result
        
        text = re.sub(pattern_eqs_range, replace_eqs_range, text, flags=re.IGNORECASE)
        
        
        # 模式3c: equations (编号), (编号), ... (逗号分隔)
        # 这个比较复杂，需要匹配多个编号用逗号分隔的情况
        pattern_eqs_comma = r'\bequations\s+(\(\d+\.\d+(?:\.\d+)*\)(?:\s*,\s*\(\d+\.\d+(?:\.\d+)*\))+)'        
        
        def replace_eqs_comma(match):
            original = match.group(0)
            refs = match.group(1)
            result = f"Eqs. {refs}"
            
            if original.lower() != result.lower():
                self.log_change(5, "equations (x), (y) → Eqs.", original, result)
            return result
        
        text = re.sub(pattern_eqs_comma, replace_eqs_comma, text, flags=re.IGNORECASE)
        
        
        # 模式3d: equations 后面跟单个编号（较少见，但可能出现）
        # 但要排除已经被上面模式处理过的
        # 这个放在最后，确保不会重复处理
        pattern_eqs_single = r'\bequations\s+(\(\d+\.\d+(?:\.\d+)*\))(?!\s*[-–,]|\s+and)'
        
        def replace_eqs_single(match):
            original = match.group(0)
            refs = match.group(1)
            result = f"Eqs. {refs}"
            
            if original.lower() != result.lower():
                self.log_change(5, "equations (x) → Eqs. (x)", original, result)
            return result
        
        text = re.sub(pattern_eqs_single, replace_eqs_single, text, flags=re.IGNORECASE)
        
        
        # 注意：不处理泛指的 "equations"，因为它们后面不跟编号
        # 例如："differential equations", "solving equations" 等会自动保持不变
        
        return text
    
    def rule6_upright_references_in_italic(self, text: str) -> str:
        """规则6: 斜体环境中的直立标签和序号"""
        
        # 罗马数字白名单
        ROMAN_NUMERALS = {
            # 小写 1-20（括号内常用）
            'i', 'ii', 'iii', 'iv', 'v', 'vi', 'vii', 'viii', 'ix', 'x',
            'xi', 'xii', 'xiii', 'xiv', 'xv', 'xvi', 'xvii', 'xviii', 'xix', 'xx',
            # 大写 1-30（包含括号内和关键词后）
            'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X',
            'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX',
            'XXI', 'XXII', 'XXIII', 'XXIV', 'XXV', 'XXVI', 'XXVII', 'XXVIII', 'XXIX', 'XXX',
        }
        
        def is_roman(s):
            return s in ROMAN_NUMERALS
        
        italic_envs = [
            'theorem', 'lemma', 'proposition', 'corollary',
            'definition', 'remark', 'example', 'proof'
        ]
        
        for env in italic_envs:
            pattern = rf'(\\begin\{{{env}\}})((?:\[[^\]]*\])?)(.*?)(\\end\{{{env}\}})'
            
            def fix_labels(match):
                begin_tag = match.group(1)  # \begin{env}
                optional_arg = match.group(2)  # 可选参数 [...]
                content = match.group(3)  # 主要内容
                end_part = match.group(4)  # \end{env}
                original_content = content
                original_optional = optional_arg
                
                # 定义处理函数（用于处理content和optional_arg）
                def process_text(text):
                    """处理文本中的标签"""
                    # 步骤1: 保护数学模式
                    math_blocks = []
                    def save_math(m):
                        idx = len(math_blocks)
                        math_blocks.append(m.group(0))
                        return f'<<<MATH{idx}>>>'
                    
                    text = re.sub(r'\$[^$]+\$', save_math, text)
                    text = re.sub(r'\\\([^)]+\\\)', save_math, text)
                    
                    # 步骤2: 处理引用数字 (1.2), (3.5)
                    pattern_ref = r'(?<!\\textup\{)(?<!\\textnormal\{)(?<!\\mathrm\{)\((\d+(?:\.\d+)+)\)(?!\})'
                    text = re.sub(pattern_ref, r'\\textup{(\1)}', text)
                    
                    # 步骤3: 处理字母+数字 (H1), (A2)
                    pattern_alphanum = r'(?<!\\textup\{)(?<!\\textnormal\{)\(([A-Z]+\d+)\)(?!\})'
                    text = re.sub(pattern_alphanum, r'\\textup{(\1)}', text)
                    
                    # 步骤4: 处理括号内罗马数字 (i), (III)
                    def wrap_roman_parens(m):
                        inner = m.group(1)
                        if is_roman(inner):
                            return f'\\textup{{({inner})}}'
                        return m.group(0)
                    
                    pattern_roman_parens = r'(?<!\\textup\{)(?<!\\textnormal\{)\(([ivxlcIVXLC]+)\)(?!\})'
                    text = re.sub(pattern_roman_parens, wrap_roman_parens, text)
                    
                    # 步骤5: 处理单个小写字母 (a), (b)
                    pattern_single_letter = r'(?<!\\textup\{)(?<!\\textnormal\{)\(([a-z])\)(?!\})'
                    text = re.sub(pattern_single_letter, r'\\textup{(\1)}', text)
                    
                    # 步骤6: 处理关键词+罗马数字: Case I, Step II
                    def wrap_keyword_roman(m):
                        keyword = m.group(1)
                        roman = m.group(2)
                        if is_roman(roman):
                            return f'{keyword} \\textup{{{roman}}}'
                        return m.group(0)
                    
                    keywords = ['Case', 'Step', 'Part', 'Type', 'Class', 'Stage', 'Phase']
                    keyword_pattern = r'\b(' + '|'.join(keywords) + r')\s+([IVXLC]+)\b'
                    text = re.sub(keyword_pattern, wrap_keyword_roman, text)
                    
                    # 步骤7: 恢复数学模式
                    for idx, block in enumerate(math_blocks):
                        text = text.replace(f'<<<MATH{idx}>>>', block)
                    
                    return text
                
                # 处理可选参数和主要内容
                if optional_arg:
                    optional_arg = process_text(optional_arg)
                content = process_text(content)
                
                # 如果有任何变化，记录并返回
                if content != original_content or optional_arg != original_optional:
                    self.log_change(6, f"Upright labels in {env}",
                                  begin_tag + original_optional + original_content[:50],
                                  begin_tag + optional_arg + content[:50])
                
                return begin_tag + optional_arg + content + end_part
            
            text = re.sub(pattern, fix_labels, text, flags=re.DOTALL | re.IGNORECASE)
        
        return text
    
    def rule7_standardize_ie_eg(self, text: str) -> str:
        """规则7: 标准化 i.e. 和 e.g. - 极简版
        
        原则：
        - 假设论文中的拼写是正确的（i.e. 和 e.g.）
        - 只检查并补充缺失的逗号
        - 简单、安全、高效
        
        处理：
        ✅ "i.e." → "i.e.,"  （补充逗号）
        ✅ "e.g." → "e.g.,"  （补充逗号）
        ✅ "i.e.," → "i.e.," （已有逗号，保持不变）
        ✅ "e.g.," → "e.g.," （已有逗号，保持不变）
        """
        
        # 处理 i.e. - 如果后面不是逗号，就添加逗号
        # 使用负向前瞻确保后面不是逗号
        pattern_ie = r'\bi\.e\.(?!,)'
        
        def replace_ie(match):
            original = match.group(0)
            result = 'i.e.,'
            self.log_change(7, "Add comma after i.e.", original, result)
            return result
        
        text = re.sub(pattern_ie, replace_ie, text, flags=re.IGNORECASE)
        
        
        # 处理 e.g. - 如果后面不是逗号，就添加逗号
        pattern_eg = r'\be\.g\.(?!,)'
        
        def replace_eg(match):
            original = match.group(0)
            result = 'e.g.,'
            self.log_change(7, "Add comma after e.g.", original, result)
            return result
        
        text = re.sub(pattern_eg, replace_eg, text, flags=re.IGNORECASE)
        
        
        return text
    
    def rule8_consecutive_variables(self, text: str) -> str:
        """规则8: 连续变量列表格式化"""
        
        pattern = r'([a-zA-Z])_(\d+),\s*\1_(\d+)(?:,\s*\1_\d+)*,\s*\.\.\.,\s*\1_(\d+)'
        
        def check_and_format(match):
            var = match.group(1)
            first_idx = int(match.group(2))
            second_idx = int(match.group(3))
            last_idx = int(match.group(4))
            
            # 检查是否连续
            if second_idx == first_idx + 1:
                original = match.group(0)
                result = f"{var}_{first_idx},...,{var}_{last_idx}"
                
                if original != result:
                    self.log_change(8, "Consecutive variables", original, result)
                return result
            
            return match.group(0)
        
        text = re.sub(pattern, check_and_format, text)
        return text
    
    def rule9_pluralize_environment_refs(self, text: str) -> str:
        """规则9: 环境引用复数化"""
        
        env_plurals = {
            'Lemma': 'Lemmas',
            'Theorem': 'Theorems',
            'Proposition': 'Propositions',
            'Definition': 'Definitions',
            'Corollary': 'Corollaries',
        }
        
        for singular, plural in env_plurals.items():
            # 模式1: Lemma X.Y and Lemma Z.W (直接数字)
            pattern1 = rf'\b{singular}\s+(\d+(?:\.\d+)+)\s+and\s+{singular}\s+(\d+(?:\.\d+)+)'
            
            def replace_two(match):
                original = match.group(0)
                ref1, ref2 = match.group(1), match.group(2)
                result = f"{plural} {ref1} and {ref2}"
                
                if original != result:
                    self.log_change(9, f"Pluralize {singular}", original, result)
                return result
            
            text = re.sub(pattern1, replace_two, text)
            
            # 模式2: Lemma X.Y, Lemma Z.W, ... (三个或更多，直接数字)
            pattern2 = rf'\b{singular}\s+(\d+(?:\.\d+)+)(?:,\s+{singular}\s+(\d+(?:\.\d+)+))+'
            
            def replace_multi(match):
                original = match.group(0)
                refs = re.findall(r'(\d+(?:\.\d+)+)', original)
                
                if len(refs) == 2:
                    result = f"{plural} {refs[0]} and {refs[1]}"
                else:
                    result = f"{plural} {', '.join(refs[:-1])} and {refs[-1]}"
                
                if original != result:
                    self.log_change(9, f"Pluralize {singular} (multiple)", original, result)
                return result
            
            text = re.sub(pattern2, replace_multi, text)
            
            # 模式3: Lemma \ref{...} and Lemma \ref{...} (使用\ref)
            pattern3 = rf'\b{singular}\s+(\\ref\{{[^}}]+\}})\s+and\s+{singular}\s+(\\ref\{{[^}}]+\}})'
            
            def replace_two_ref(match):
                original = match.group(0)
                ref1, ref2 = match.group(1), match.group(2)
                result = f"{plural} {ref1} and {ref2}"
                
                if original != result:
                    self.log_change(9, f"Pluralize {singular} (with \\ref)", original, result)
                return result
            
            text = re.sub(pattern3, replace_two_ref, text)
            
            # 模式4: Lemma \ref{...}, Lemma \ref{...}, ... (多个\ref)
            pattern4 = rf'\b{singular}\s+(\\ref\{{[^}}]+\}})(?:,\s+{singular}\s+(\\ref\{{[^}}]+\}}))+'
            
            def replace_multi_ref(match):
                original = match.group(0)
                refs = re.findall(r'(\\ref\{[^}]+\})', original)
                
                if len(refs) == 2:
                    result = f"{plural} {refs[0]} and {refs[1]}"
                else:
                    result = f"{plural} {', '.join(refs[:-1])} and {refs[-1]}"
                
                if original != result:
                    self.log_change(9, f"Pluralize {singular} (multiple \\ref)", original, result)
                return result
            
            text = re.sub(pattern4, replace_multi_ref, text)
        
        return text
    
    def rule10_unify_citations(self, text: str) -> str:
        """规则10: 引用统一"""
        
        # 数字引用
        pattern1 = r'\[(\d+)\](?:\s*,?\s*\[(\d+)\])+'
        
        def unify_bracket_refs(match):
            original = match.group(0)
            refs = [int(n) for n in re.findall(r'\[(\d+)\]', original)]
            refs = sorted(set(refs))
            
            if len(refs) < 2:
                return original
            
            is_consecutive = all(refs[i+1] - refs[i] == 1 for i in range(len(refs)-1))
            
            if len(refs) == 2:
                result = f"[{refs[0]}, {refs[1]}]"
            elif is_consecutive and len(refs) >= 3:
                result = f"[{refs[0]}-{refs[-1]}]"
            else:
                result = f"[{', '.join(map(str, refs))}]"
            
            if original != result:
                self.log_change(10, "Unify numeric citations", original, result)
            return result
        
        text = re.sub(pattern1, unify_bracket_refs, text)
        
        # \cite命令
        pattern2 = r'\\cite\{([^}]+)\}(?:\s*,?\s*and\s*\\cite\{([^}]+)\}|(?:\s*,?\s*\\cite\{([^}]+)\})+)'
        
        def unify_cite_refs(match):
            original = match.group(0)
            refs = re.findall(r'\\cite\{([^}]+)\}', original)
            result = f"\\cite{{{','.join(refs)}}}"
            
            if original != result:
                self.log_change(10, "Unify \\cite", original, result)
            return result
        
        text = re.sub(pattern2, unify_cite_refs, text)
        
        return text
    
    def rule11_lhs_rhs(self, text: str) -> str:
        """规则11: 左手边/右手边缩写"""
        
        # 左手边 - 使用更灵活的模式
        lhs_patterns = [
            r'\b[Ll]eft[\s-][Hh]and[\s-][Ss]ide\b',
        ]
        
        for pattern in lhs_patterns:
            def replace_lhs(match):
                original = match.group(0)
                self.log_change(11, "Replace with LHS", original, 'LHS')
                return 'LHS'
            
            text = re.sub(pattern, replace_lhs, text)
        
        # 右手边
        rhs_patterns = [
            r'\b[Rr]ight[\s-][Hh]and[\s-][Ss]ide\b',
        ]
        
        for pattern in rhs_patterns:
            def replace_rhs(match):
                original = match.group(0)
                self.log_change(11, "Replace with RHS", original, 'RHS')
                return 'RHS'
            
            text = re.sub(pattern, replace_rhs, text)
        
        return text
    
    def rule12_theorem_citations(self, text: str) -> str:
        """规则12: 定理环境引用格式"""
        
        envs = ['theorem', 'lemma', 'proposition', 'corollary', 'definition', 'remark', 'example']
        
        for env in envs:
            # 模式1: \begin{env}{...cite...}\label{...} (花括号)
            pattern1 = rf'(\\begin\{{{env}\}})\{{((?:[^{{}}]|\{{[^{{}}]*\}})*)\}}(\s*(?:\\label\{{[^}}]+\}})?)'

            def fix_citation_braces(match):
                begin_tag, citation_block, label_tag = match.groups()
                cite_matches = re.findall(r'\\cite\{([^}]+)\}', citation_block)
                if not cite_matches:
                    return match.group(0)

                cleaned = re.sub(r'\\cite\{[^}]+\}', '', citation_block)
                cleaned = re.sub(r'\\rm\s*', '', cleaned)
                cleaned = re.sub(r'[\\\\\s]+', '', cleaned)
                if cleaned:
                    return match.group(0)

                cite_content = ','.join(cite_matches)
                original = match.group(0)
                result = f"{begin_tag}[\\hspace{{1pt}}\\cite{{{cite_content}}}]{label_tag}"

                if original != result:
                    self.log_change(12, f"Fix {env} citation (braces)", original, result)
                return result

            text = re.sub(pattern1, fix_citation_braces, text, flags=re.DOTALL)

            # 模式2: \begin{env}(...cite...)\label{...} (圆括号)
            pattern2 = rf'(\\begin\{{{env}\}})\((.*?)\)(\s*(?:\\label\{{[^}}]+\}})?)'

            def fix_citation_parens(match):
                begin_tag, citation_block, label_tag = match.groups()
                cite_matches = re.findall(r'\\cite\{([^}]+)\}', citation_block)
                if not cite_matches:
                    return match.group(0)

                cleaned = re.sub(r'\\cite\{[^}]+\}', '', citation_block)
                cleaned = re.sub(r'\\rm\s*', '', cleaned)
                cleaned = re.sub(r'[\\\\\s]+', '', cleaned)
                if cleaned:
                    return match.group(0)

                cite_content = ','.join(cite_matches)
                original = match.group(0)
                result = f"{begin_tag}[\\hspace{{1pt}}\\cite{{{cite_content}}}]{label_tag}"

                if original != result:
                    self.log_change(12, f"Fix {env} citation (parens)", original, result)
                return result

            text = re.sub(pattern2, fix_citation_parens, text, flags=re.DOTALL)

        return text
    
    def process(self, text: str) -> str:
        """处理LaTeX文本"""
        if self.verbose:
            print("正在应用编辑规则...\n")
        
        text = self.rule1_author_formatting(text)
        text = self.rule2_title_capitalization(text)
        text = self.rule3_address_capitalization(text)
        text = self.rule4_limits_in_inline(text)
        text = self.rule5_equation_references(text)
        text = self.rule6_upright_references_in_italic(text)
        text = self.rule7_standardize_ie_eg(text)
        text = self.rule8_consecutive_variables(text)
        text = self.rule9_pluralize_environment_refs(text)
        text = self.rule10_unify_citations(text)
        text = self.rule11_lhs_rhs(text)
        text = self.rule12_theorem_citations(text)
        
        return text
    
    def print_summary(self):
        """打印修改摘要"""
        if not self.changes:
            print("\n" + "="*80)
            print("✓ 未发现需要修改的内容")
            print("="*80)
            return
        
        print("\n" + "="*80)
        print(f"修改摘要: 共 {len(self.changes)} 处修改")
        print("="*80)
        
        by_rule = {}
        for change in self.changes:
            rule_num = change['rule']
            if rule_num not in by_rule:
                by_rule[rule_num] = []
            by_rule[rule_num].append(change)
        
        rule_names = {
            1: "作者名称格式化",
            2: "标题大小写",
            3: "地址大小写",
            4: "移除内联\\limits",
            5: "方程引用格式",
            6: "斜体环境中的直立引用",
            7: "标准化i.e./e.g.",
            8: "连续变量列表",
            9: "环境引用复数化",
            10: "引用统一",
            11: "LHS/RHS缩写",
            12: "定理环境引用格式"
        }
        
        for rule_num in sorted(by_rule.keys()):
            changes = by_rule[rule_num]
            print(f"\n规则 {rule_num}: {rule_names.get(rule_num, '未知规则')} ({len(changes)} 处修改)")
            print("-" * 80)
            
            for i, change in enumerate(changes[:5], 1):
                print(f"  {i}. {change['description']}")
                print(f"     修改前: {change['before'][:60]}...")
                print(f"     修改后: {change['after'][:60]}...")
            
            if len(changes) > 5:
                print(f"  ... 还有 {len(changes) - 5} 处修改")
        
        print("\n" + "="*80)


def main():
    parser = argparse.ArgumentParser(description='LaTeX论文自动编辑器')
    parser.add_argument('-i', '--input', help='输入LaTeX文件路径')
    parser.add_argument('-o', '--output', help='输出LaTeX文件路径')
    parser.add_argument('-v', '--verbose', action='store_true', help='显示详细信息')
    
    args = parser.parse_args()
    
    print("="*80)
    print("LaTeX论文自动编辑器 v3.0 (最终优化版)")
    print("="*80)
    
    # 获取输入
    if args.input:
        try:
            with open(args.input, 'r', encoding='utf-8') as f:
                latex_text = f.read()
            print(f"\n✓ 已读取文件: {args.input}")
        except Exception as e:
            print(f"\n✗ 读取文件出错: {e}")
            return
    else:
        print("\n请选择输入方式:")
        print("1. 从文件读取")
        print("2. 直接粘贴文本")
        
        choice = input("\n请输入选择 (1/2): ").strip()
        
        if choice == '1':
            filename = input("请输入LaTeX文件路径: ").strip()
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    latex_text = f.read()
            except Exception as e:
                print(f"✗ 读取文件出错: {e}")
                return
        elif choice == '2':
            print("\n请粘贴LaTeX文本 (输入'END'单独一行表示结束):")
            lines = []
            while True:
                try:
                    line = input()
                    if line.strip() == 'END':
                        break
                    lines.append(line)
                except EOFError:
                    break
            latex_text = '\n'.join(lines)
        else:
            print("✗ 无效选择")
            return
    
    if not latex_text:
        print("✗ 未获取到任何文本")
        return
    
    # 处理
    editor = FinalLaTeXEditor(verbose=True)
    edited_text = editor.process(latex_text)
    
    # 显示摘要
    editor.print_summary()
    
    # 保存
    output_file = args.output
    if not output_file:
        save = input("\n是否保存修改后的文本? (y/n): ").strip().lower()
        if save == 'y':
            output_file = input("请输入输出文件名 (默认: edited_output.tex): ").strip()
            if not output_file:
                output_file = "edited_output.tex"
    
    if output_file:
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(edited_text)
            print(f"\n✓ 已保存到: {output_file}")
        except Exception as e:
            print(f"\n✗ 保存文件出错: {e}")


if __name__ == "__main__":
    main()
