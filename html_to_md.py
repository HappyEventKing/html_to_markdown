#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HTML to Markdown批量转换工具
功能：
1. 批量转换目录下所有HTML文件（包括子目录）
2. 保持原有的目录结构
3. 处理资源文件（图片、PDF等）
4. 将资源文件复制到assets目录
5. 生成转换文件对照表
6. 修复资源文件路径转义字符问题
7. 优化资源文件名处理，避免特殊字符
8. 提供详细的资源文件比较和缺失检查
9. 支持排除_index.html文件
"""

import os
import shutil
import re
import hashlib
from bs4 import BeautifulSoup
import html2text
import datetime


def calculate_file_hash(file_path):
    """
    计算文件的MD5哈希值
    :param file_path: 文件路径
    :return: 文件的MD5哈希值
    """
    try:
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b''):
                hasher.update(chunk)
        return hasher.hexdigest()
    except Exception as e:
        print(f"计算文件哈希值错误: {file_path} - {e}")
        return None


def get_file_info(file_path):
    """
    获取文件的基本信息
    :param file_path: 文件路径
    :return: 包含文件名、大小、哈希值的字典
    """
    try:
        filename = os.path.basename(file_path)
        size = os.path.getsize(file_path)
        file_hash = calculate_file_hash(file_path)
        return {
            'filename': filename,
            'size': size,
            'hash': file_hash
        }
    except Exception as e:
        print(f"获取文件信息错误: {file_path} - {e}")
        return None


def convert_html_to_md(input_dir, output_dir, exclude_index=False):
    """
    批量转换HTML文件到Markdown
    :param input_dir: 输入目录
    :param output_dir: 输出目录
    :param exclude_index: 是否剔除后缀为_index.html的文件
    """
    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)
    
    # 用于存储转换信息的列表
    conversion_info = []
    
    # 用于存储已剔除文件的列表
    excluded_files = []
    
    # 遍历输入目录中的所有文件和子目录
    for root, dirs, files in os.walk(input_dir):
        # 处理当前目录下的文件
        for file in files:
            if file.endswith('.html') or file.endswith('.htm'):
                # 检查是否需要剔除_index.html文件
                if exclude_index and file.endswith('_index.html'):
                    input_file_path = os.path.join(root, file)
                    excluded_files.append(input_file_path)
                    print(f"已剔除: {input_file_path}")
                    continue
                
                # 构建输入文件路径
                input_file_path = os.path.join(root, file)
                
                # 构建相对于输入目录的路径
                relative_path = os.path.relpath(root, input_dir)
                
                # 构建输出目录路径
                output_subdir = os.path.join(output_dir, relative_path)
                os.makedirs(output_subdir, exist_ok=True)
                
                # 构建输出文件路径
                md_filename = os.path.splitext(file)[0] + '.md'
                output_file_path = os.path.join(output_subdir, md_filename)
                
                # 构建assets目录路径
                assets_dir = os.path.join(output_subdir, 'assets')
                os.makedirs(assets_dir, exist_ok=True)
                
                # 转换HTML到Markdown并处理资源文件
                file_info = convert_single_file(input_file_path, output_file_path, assets_dir)
                
                if file_info:
                    conversion_info.append(file_info)
                    print(f"已转换: {input_file_path} -> {output_file_path}")
    
    # 生成转换对照表
    generate_conversion_report(conversion_info, output_dir, excluded_files)
    
    return conversion_info, excluded_files


def convert_single_file(input_file, output_file, assets_dir):
    """
    转换单个HTML文件到Markdown并处理资源文件
    :param input_file: 输入HTML文件路径
    :param output_file: 输出Markdown文件路径
    :param assets_dir: 资源文件保存目录
    :return: 包含转换信息的字典
    """
    # 收集原始资源文件信息
    original_resources = []
    
    # 读取HTML文件
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            html_content = f.read()
    except Exception as e:
        print(f"读取文件时出错: {input_file} - {e}")
        return None
    
    # 解析HTML内容
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # 先处理图片和链接的组合，将它们分开
    # 这样可以确保在收集资源时，所有图片都能被正确识别
    try:
        # 使用列表复制避免修改时出现问题
        for a_tag in list(soup.find_all('a'))[:]:  # 限制处理数量，避免性能问题
            img_tags = a_tag.find_all('img')
            if img_tags:
                # 提取链接信息
                link_href = a_tag.get('href', '')
                
                # 如果链接没有href属性，将所有图片从链接中移出
                if not link_href:
                    # 将链接标签替换为其所有子元素
                    # 这样可以保留所有图片和其他内容
                    for child in list(a_tag.children):
                        a_tag.insert_before(child)
                    # 移除空的链接标签
                    a_tag.decompose()
                else:
                    # 如果链接有href属性，处理第一个图片
                    img_tag = img_tags[0]
                    img_src = img_tag.get('src', '')
                    img_alt = img_tag.get('alt', '')
                    
                    # 创建新的内容
                    new_content = soup.new_tag('div')
                    
                    # 添加图片
                    new_img_tag = soup.new_tag('img')
                    new_img_tag['src'] = img_src
                    new_img_tag['alt'] = img_alt
                    new_content.append(new_img_tag)
                    
                    # 添加换行
                    new_content.append(soup.new_tag('br'))
                    
                    # 添加链接
                    new_a_tag = soup.new_tag('a')
                    new_a_tag['href'] = link_href
                    new_a_tag.string = img_alt
                    new_content.append(new_a_tag)
                    
                    # 用新的内容替换原来的链接标签
                    a_tag.replace_with(new_content)
    except Exception as e:
        print(f"处理图片链接组合时出错: {e}")
    
    # 找到对应的_files目录
    html_filename = os.path.basename(input_file)
    html_name_without_ext = os.path.splitext(html_filename)[0]
    files_dir_name = f"{html_name_without_ext}_files"
    files_dir_path = os.path.join(os.path.dirname(input_file), files_dir_name)
    
    # 收集HTML标签中实际引用的资源文件信息
    if os.path.exists(files_dir_path):
        # 收集所有HTML标签中引用的资源
        referenced_in_html = set()
        
        # 收集图片标签引用的资源
        for img_tag in soup.find_all('img'):
            src = img_tag.get('src', '')
            if files_dir_name in src:
                original_filename = os.path.basename(src)
                src_file = os.path.join(files_dir_path, original_filename)
                if os.path.exists(src_file):
                    referenced_in_html.add(src_file)
        
        # 收集链接标签引用的资源
        for a_tag in soup.find_all('a'):
            href = a_tag.get('href', '')
            if files_dir_name in href:
                original_filename = os.path.basename(href)
                src_file = os.path.join(files_dir_path, original_filename)
                if os.path.exists(src_file):
                    referenced_in_html.add(src_file)
        
        # 为每个引用的资源文件收集信息
        for file_path in referenced_in_html:
            file_info = get_file_info(file_path)
            if file_info:
                original_resources.append(file_info)
    
    # 如果_files目录存在，处理其中的资源文件
    processed_resources = []
    if os.path.exists(files_dir_path):
        # 处理所有链接和图片，并记录处理过的资源文件
        processed_resources = process_resources(soup, files_dir_path, assets_dir)
    
    # 将处理后的HTML转换为Markdown
    html_content_processed = str(soup)
    h = html2text.HTML2Text()
    h.ignore_links = False
    h.ignore_images = False
    h.images_to_alt = False
    h.body_width = 0  # 不自动换行
    
    md_content = h.handle(html_content_processed)
    
    # 去除文件末尾的Null字符和多余的空白字符
    md_content = md_content.rstrip('\x00 \t\r\n')
    
    # 修复资源文件路径中的转义符问题，特别是方括号
    # 将 \[ 替换为 [，将 \] 替换为 ]
    md_content = md_content.replace('\\[', '[').replace('\\]', ']')
    
    # 保存Markdown文件
    with open(output_file, 'w', encoding='utf-8') as f:
        # 去除所有可能的0字符和其他二进制字符
        import re
        clean_md_content = re.sub(r'[^\x0A\x0D\x09\x20-\x7E\u4E00-\u9FFF]', '', md_content)
        f.write(clean_md_content)
    
    # 收集转换后资源文件信息（只统计当前HTML文件处理过的资源文件）
    converted_resources = []
    if processed_resources and os.path.exists(assets_dir):
        for resource_name in processed_resources:
            resource_path = os.path.join(assets_dir, resource_name)
            if os.path.exists(resource_path):
                file_info = get_file_info(resource_path)
                if file_info:
                    converted_resources.append(file_info)
    
    # 返回文件转换信息
    return {
        'input_file': input_file,
        'output_file': output_file,
        'original_resources': original_resources,
        'converted_resources': converted_resources
    }


def normalize_filename(filename):
    """
    规范化文件名，使用固定字符映射表替换特殊字符
    :param filename: 原始文件名
    :return: 规范化后的文件名
    """

    try:
        # 获取文件名和扩展名
        name, ext = os.path.splitext(filename)
        
        # 将空格替换为下划线
        name = name.replace(' ', '_')
        # 定义固定的特殊字符映射表（只替换会导致Markdown或文件系统问题的字符）
        char_map = {
            '[': 'a',  # 左方括号
            ']': 'b',  # 右方括号
            '{': 'c',  # 左花括号
            '}': 'd',  # 右花括号
            ':': 'e',  # 冒号
            ';': 'f',  # 分号
            '!': 'g',  # 感叹号
            '\"': 'h',  # 双引号
            '#': 'i',  # 井号
            '$': 'j',  # 美元符号
            '%': 'k',  # 百分号
            '^': 'l',  # 插入符号
            '&': 'm',  # 和号
            '*': 'n',  # 星号
            '(': 'o',  # 左圆括号
            ')': 'p',  # 右圆括号
            '+': 'q',  # 加号
            '=': 'r',  # 等号
            '|': 's',  # 竖线
            '<': 't',  # 小于号
            '>': 'u',  # 大于号
            '?': 'v',  # 问号
            '/': 'w',  # 正斜杠
            '\\': 'x',  # 反斜杠
            '`': 'y',  # 反引号
            '~': 'z',  # 波浪号
            '@': 'A',  # 符号@
            "'": 'B',  # 单引号
            '、': 'C',  # 中文顿号
            '，': 'D',  # 中文逗号
            '。': 'E',  # 中文句号
            '；': 'F',  # 中文分号
            '：': 'G',  # 中文冒号
            '？': 'H',  # 中文问号
            '！': 'I',  # 中文感叹号
            '（': 'J',  # 中文左圆括号
            '）': 'K',  # 中文右圆括号
            '【': 'L',  # 中文左方括号
            '】': 'M',  # 中文右方括号
            '《': 'N',  # 中文左书名号
            '》': 'O',  # 中文右书名号
            "—": "-",  # 中文短横线
            # 不替换英文逗号和点号，它们在文件名中是合法的
        }
        
        # 使用映射表替换特殊字符
        result = []
        for char in name:
            if char in char_map:
                result.append(char_map[char])
            else:
                result.append(char)
        
        # 合并结果
        normalized_name = ''.join(result)
        
        # 合并文件名和扩展名
        return f"{normalized_name}{ext}"
    except Exception as e:
        print(f"文件名规范化错误: {filename} - {e}")
        # 发生错误时返回原始文件名
        return filename


def get_unique_filename(directory, filename):
    """
    生成唯一的文件名
    :param directory: 目录路径
    :param filename: 原始文件名
    :return: 唯一的文件名
    """
    base, ext = os.path.splitext(filename)
    counter = 1
    unique_filename = filename
    while os.path.exists(os.path.join(directory, unique_filename)):
        unique_filename = f"{base}_{counter}{ext}"
        counter += 1
    return unique_filename


def process_resources(soup, files_dir, assets_dir):
    """
    处理HTML中的资源文件（图片、链接等）
    :param soup: BeautifulSoup对象
    :param files_dir: HTML对应的_files目录
    :param assets_dir: 输出的assets目录
    :return: 处理过的资源文件列表
    """
    # 获取_files目录的名称
    files_dir_name = os.path.basename(files_dir)
    # 用于跟踪已复制的文件，避免重复复制（使用哈希值作为键，避免文件名冲突）
    copied_files_by_hash = {}
    copied_files_by_name = {}
    # 记录当前HTML文件处理过的资源文件
    processed_resources = []
    
    # 处理图片标签
    try:
        for img_tag in soup.find_all('img'):
            src = img_tag.get('src', '')
            if files_dir_name in src:
                # 提取文件名
                original_filename = os.path.basename(src)
                # 规范化文件名
                normalized_filename = normalize_filename(original_filename)
                
                # 获取源文件路径
                src_file = os.path.join(files_dir, original_filename)
                
                # 检查文件是否存在
                if os.path.exists(src_file):
                    # 计算文件哈希值
                    file_hash = calculate_file_hash(src_file)
                    
                    # 检查是否已复制（通过哈希值）
                    if file_hash in copied_files_by_hash:
                        # 使用已存在的唯一文件名
                        unique_filename = copied_files_by_hash[file_hash]
                    elif normalized_filename in copied_files_by_name:
                        # 使用已存在的唯一文件名
                        unique_filename = copied_files_by_name[normalized_filename]
                    else:
                        # 获取唯一的文件名
                        unique_filename = get_unique_filename(assets_dir, normalized_filename)
                        # 复制资源文件
                        dest_file = os.path.join(assets_dir, unique_filename)
                        shutil.copy2(src_file, dest_file)
                        # 记录映射关系
                        copied_files_by_hash[file_hash] = unique_filename
                        copied_files_by_name[normalized_filename] = unique_filename
                    
                    # 记录处理过的资源文件（无论是否新复制）
                    if unique_filename not in processed_resources:
                        processed_resources.append(unique_filename)
                    
                    # 构建新的路径
                    new_path = f"assets/{unique_filename}"
                    # 更新HTML中的路径
                    img_tag['src'] = new_path
        
        # 处理图片alt属性中的方括号，避免Markdown转换错误
        for img_tag in soup.find_all('img'):
            alt_text = img_tag.get('alt', '')
            if '[' in alt_text or ']' in alt_text:
                # 对方括号进行转义处理
                escaped_alt = alt_text.replace('[', '').replace(']', '')
                img_tag['alt'] = escaped_alt
    except Exception as e:
        print(f"处理图片标签时出错: {e}")
    
    # 处理链接标签
    try:
        for a_tag in soup.find_all('a'):
            href = a_tag.get('href', '')
            if files_dir_name in href:
                # 提取文件名
                original_filename = os.path.basename(href)
                # 规范化文件名
                normalized_filename = normalize_filename(original_filename)
                
                # 获取源文件路径
                src_file = os.path.join(files_dir, original_filename)
                
                # 检查文件是否存在
                if os.path.exists(src_file):
                    # 计算文件哈希值
                    file_hash = calculate_file_hash(src_file)
                    
                    # 检查是否已复制（通过哈希值）
                    if file_hash in copied_files_by_hash:
                        # 使用已存在的唯一文件名
                        unique_filename = copied_files_by_hash[file_hash]
                    elif normalized_filename in copied_files_by_name:
                        # 使用已存在的唯一文件名
                        unique_filename = copied_files_by_name[normalized_filename]
                    else:
                        # 获取唯一的文件名
                        unique_filename = get_unique_filename(assets_dir, normalized_filename)
                        # 复制资源文件
                        dest_file = os.path.join(assets_dir, unique_filename)
                        shutil.copy2(src_file, dest_file)
                        # 记录映射关系
                        copied_files_by_hash[file_hash] = unique_filename
                        copied_files_by_name[normalized_filename] = unique_filename
                    
                    # 记录处理过的资源文件（无论是否新复制）
                    if unique_filename not in processed_resources:
                        processed_resources.append(unique_filename)
                    
                    # 构建新的路径
                    new_path = f"assets/{unique_filename}"
                    # 更新HTML中的路径
                    a_tag['href'] = new_path
    except Exception as e:
        print(f"处理链接标签时出错: {e}")
    
    # 如果链接包含图片，更新alt文本中的文件名
    try:
        for a_tag in soup.find_all('a'):
            img_tag = a_tag.find('img')
            if img_tag:
                # 获取原始alt文本
                alt_text = img_tag.get('alt', '')
                # 如果alt文本是文件名，也进行规范化
                if os.path.splitext(alt_text)[1]:  # 检查是否有扩展名
                    normalized_alt = normalize_filename(alt_text)
                    img_tag['alt'] = normalized_alt
    except Exception as e:
        print(f"处理图片alt文本时出错: {e}")
    
    return processed_resources


def generate_conversion_report(conversion_info, output_dir, excluded_files=None):
    """
    生成转换文件对照表报告（HTML格式）
    :param conversion_info: 包含转换信息的列表
    :param output_dir: 输出目录
    :param excluded_files: 已剔除的文件列表
    """
    if excluded_files is None:
        excluded_files = []
    report_file = os.path.join(output_dir, 'conversion_report.html')
    
    # 收集所有原始资源文件信息和转换后资源文件信息
    all_original_resources = []
    all_converted_resources = []
    missing_resources_by_html = []  # 记录每个HTML文件缺失的资源
    
    # 生成报告内容（HTML格式）
    report_content = []
    report_content.append('<html>\n')
    report_content.append('<head>\n')
    report_content.append('<meta charset="UTF-8">\n')
    report_content.append('<title>HTML到Markdown转换报告</title>\n')
    report_content.append('<style>\n')
    report_content.append('body { font-family: Arial, sans-serif; margin: 20px; }\n')
    report_content.append('h1 { color: #2c3e50; }\n')
    report_content.append('h2 { color: #34495e; margin-top: 30px; }\n')
    report_content.append('table { border-collapse: collapse; width: 100%; margin-top: 15px; }\n')
    report_content.append('th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }\n')
    report_content.append('th { background-color: #f2f2f2; font-weight: bold; }\n')
    report_content.append('tr:nth-child(even) { background-color: #f9f9f9; }\n')
    report_content.append('.warning { background-color: #fff3cd; color: #856404; }\n')
    report_content.append('.success { background-color: #d4edda; color: #155724; }\n')
    report_content.append('.danger { background-color: #f8d7da; color: #721c24; }\n')
    report_content.append('.info { background-color: #d1ecf1; color: #0c5460; }\n')
    report_content.append('.highlight { background-color: #fff3cd; }\n')
    report_content.append('.resource-list { font-size: 12px; line-height: 1.4; }\n')
    report_content.append('.resource-item { margin-bottom: 5px; }\n')
    report_content.append('.missing { color: #dc3545; font-weight: bold; }\n')
    report_content.append('.duplicate { color: #ffc107; }\n')
    report_content.append('.file-path { max-width: 300px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }\n')
    report_content.append('.table-container { overflow-x: auto; }\n')
    report_content.append('</style>\n')
    report_content.append('</head>\n')
    report_content.append('<body>\n')
    
    # 报告标题和时间
    report_content.append(f'<h1>HTML到Markdown转换报告</h1>\n')
    report_content.append(f'<p>转换时间: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>\n')
    
    # 生成已剔除文件列表
    if excluded_files:
        report_content.append('<h2>已剔除文件列表</h2>\n')
        report_content.append('<div class="table-container">\n')
        report_content.append('<table>\n')
        report_content.append('<tr><th>文件名</th></tr>\n')
        for file_path in excluded_files:
            report_content.append(f'<tr><td>{file_path}</td></tr>\n')
        report_content.append('</table>\n')
        report_content.append('</div>\n')
    
    # 生成转换文件对照表
    report_content.append('<h2>转换文件对照表</h2>\n')
    report_content.append('<div class="table-container">\n')
    report_content.append('<table>\n')
    report_content.append('<tr>\n')
    report_content.append('<th>原始HTML文件</th>\n')
    report_content.append('<th>转换后MD文件</th>\n')
    report_content.append('<th>HTML标签识别的资源数</th>\n')
    report_content.append('<th>_files目录实际资源数</th>\n')
    report_content.append('<th>转换后资源数</th>\n')
    report_content.append('<th>HTML标签识别的资源</th>\n')
    report_content.append('<th>_files目录实际资源</th>\n')
    report_content.append('<th>转换后资源</th>\n')
    report_content.append('<th>状态</th>\n')
    report_content.append('</tr>\n')
    
    total_original_files = 0
    total_converted_files = 0
    total_original_resources = 0
    total_converted_resources = 0
    
    # 从Markdown文件中提取实际引用的资源文件
    def extract_referenced_resources(md_file_path):
        """
        从Markdown文件中提取实际引用的资源文件
        :param md_file_path: Markdown文件路径
        :return: 引用的资源文件名列表
        """
        if not os.path.exists(md_file_path):
            return []
        
        try:
            with open(md_file_path, 'r', encoding='utf-8') as f:
                md_content = f.read()
            
            # 匹配Markdown中的资源引用：图片 ![alt](path) 和链接 [text](path)
            resource_pattern = r'\!\[[^\]]*\]\([^\)]*assets/([^\)]+)\)|\[[^\]]*\]\([^\)]*assets/([^\)]+)\)'
            matches = re.findall(resource_pattern, md_content)
            
            # 提取资源文件名
            resources = []
            for match in matches:
                # match是一个元组，包含图片引用和链接引用的资源文件名
                for resource in match:
                    if resource:
                        resources.append(os.path.basename(resource))
            
            # 去重
            return list(set(resources))
        except Exception as e:
            print(f"提取资源引用时出错: {md_file_path} - {e}")
            return []
    
    # 为每个HTML文件生成详细信息
    for info in conversion_info:
        if not info:
            continue
            
        total_original_files += 1
        total_converted_files += 1
        
        original_resources = info['original_resources']
        original_resource_count = len(original_resources)
        total_original_resources += original_resource_count
        
        # 获取该HTML文件对应的assets目录
        html_assets_dir = os.path.join(os.path.dirname(info['output_file']), 'assets')
        
        # 从Markdown文件中提取实际引用的资源文件
        referenced_resources = extract_referenced_resources(info['output_file'])
        
        # 收集实际引用的转换后资源文件信息
        converted_resources = []
        if os.path.exists(html_assets_dir):
            # 收集assets目录中的所有文件及其哈希值
            assets_files = {}
            for file in os.listdir(html_assets_dir):
                file_path = os.path.join(html_assets_dir, file)
                if os.path.isfile(file_path):
                    try:
                        file_info = get_file_info(file_path)
                        if file_info:
                            # 使用哈希值作为键
                            assets_files[file_info['hash']] = file_info
                    except:
                        pass
            
            # 如果有引用的资源，优先使用引用的资源
            if referenced_resources:
                # 使用字典去重，确保每个哈希值只记录一次
                converted_resources_dict = {}
                for resource_name in referenced_resources:
                    resource_path = os.path.join(html_assets_dir, resource_name)
                    if os.path.exists(resource_path):
                        try:
                            file_info = get_file_info(resource_path)
                            if file_info and file_info['hash'] not in converted_resources_dict:
                                converted_resources_dict[file_info['hash']] = file_info
                        except:
                            pass
                # 将字典转换为列表
                converted_resources = list(converted_resources_dict.values())
            else:
                # 如果没有引用的资源，使用info['converted_resources']（从processed_resources收集的资源）
                # 这样可以确保converted_resources只包含当前HTML文件转换时产生的资源
                for resource_info in info['converted_resources']:
                    if resource_info['hash'] in assets_files:
                        converted_resources.append(resource_info)
        
        converted_resource_count = len(converted_resources)
        total_converted_resources += converted_resource_count
        
        # 输出处理进度信息
        print(f"正在生成报告: 处理 {total_original_files}/{len(conversion_info)} 个文件")
        
        # 获取_files目录中的实际资源数
        html_filename = os.path.basename(info['input_file'])
        html_name_without_ext = os.path.splitext(html_filename)[0]
        files_dir_name = f"{html_name_without_ext}_files"
        files_dir_path = os.path.join(os.path.dirname(info['input_file']), files_dir_name)
        
        actual_original_resources = []
        actual_original_resource_count = 0
        if os.path.exists(files_dir_path):
            for root, dirs, files in os.walk(files_dir_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    file_info = get_file_info(file_path)
                    if file_info:
                        actual_original_resources.append(file_info)
            actual_original_resource_count = len(actual_original_resources)
        
        # 构建HTML标签识别的资源信息
        original_resources_info = '<div class="resource-list">'
        for res in original_resources:
            original_resources_info += f'<div class="resource-item">{res["filename"]}({res["size"]} bytes, {res["hash"][:8]})</div>'
        if not original_resources_info:
            original_resources_info = "无"
        original_resources_info += '</div>'
        
        # 构建_files目录实际资源信息
        actual_resources_info = '<div class="resource-list">'
        for res in actual_original_resources:
            actual_resources_info += f'<div class="resource-item">{res["filename"]}({res["size"]} bytes, {res["hash"][:8]})</div>'
        if not actual_resources_info:
            actual_resources_info = "无"
        actual_resources_info += '</div>'
        
        # 构建转换后资源信息字符串
        converted_resources_info = '<div class="resource-list">'
        for res in converted_resources:
            converted_resources_info += f'<div class="resource-item">{res["filename"]}({res["size"]} bytes, {res["hash"][:8]})</div>'
        if not converted_resources_info:
            converted_resources_info = "无"
        converted_resources_info += '</div>'
        
        # 检查该HTML文件是否有缺失的资源
        # 构建原始资源哈希集合（HTML标签识别）
        original_hashes = {res['hash'] for res in original_resources}
        # 构建转换后资源哈希集合
        converted_hashes = {res['hash'] for res in converted_resources}
        
        # 找出缺失的哈希值
        missing_hashes = original_hashes - converted_hashes
        
        if missing_hashes:
            for h in missing_hashes:
                # 找出对应的资源文件
                for res in original_resources:
                    if res['hash'] == h:
                        missing_resources_by_html.append({
                            'html_file': os.path.basename(info['input_file']),
                            'html_path': info['input_file'],
                            'resource_name': res['filename'],
                            'resource_size': res['size'],
                            'resource_hash': res['hash']
                        })
                        break
        
        # 确定行的状态和颜色
        status_class = ""
        status_text = ""
        if len(missing_hashes) > 0:
            status_class = "danger"
            status_text = f"缺失 {len(missing_hashes)} 个资源"
        elif original_resource_count != converted_resource_count:
            status_class = "warning"
            status_text = "资源数不匹配"
        else:
            status_class = "success"
            status_text = "转换正常"
        
        # 写入对照表行（HTML格式）
        report_content.append('<tr>\n')
        report_content.append(f'<td class="file-path">{info["input_file"]}</td>\n')
        report_content.append(f'<td class="file-path">{info["output_file"]}</td>\n')
        report_content.append(f'<td>{original_resource_count}</td>\n')
        report_content.append(f'<td>{actual_original_resource_count}</td>\n')
        report_content.append(f'<td>{converted_resource_count}</td>\n')
        report_content.append(f'<td>{original_resources_info}</td>\n')
        report_content.append(f'<td>{actual_resources_info}</td>\n')
        report_content.append(f'<td>{converted_resources_info}</td>\n')
        report_content.append(f'<td class="{status_class}">{status_text}</td>\n')
        report_content.append('</tr>\n')
    
    # 关闭转换文件对照表
    report_content.append('</table>\n')
    report_content.append('</div>\n')
    
    # 生成统计结果（HTML格式）
    report_content.append('<h2>统计结果</h2>\n')
    report_content.append('<div class="table-container">\n')
    report_content.append('<table>\n')
    report_content.append(f'<tr><th>原始HTML文件总数</th><td>{total_original_files + len(excluded_files)}</td></tr>\n')
    report_content.append(f'<tr><th>已剔除的_index.html文件数</th><td>{len(excluded_files)}</td></tr>\n')
    report_content.append(f'<tr><th>成功转换的MD文件总数</th><td>{total_converted_files}</td></tr>\n')
    report_content.append(f'<tr><th>原始资源文件总数</th><td>{total_original_resources}</td></tr>\n')
    report_content.append(f'<tr><th>转换后资源文件总数</th><td>{total_converted_resources}</td></tr>\n')
    
    # 检查是否有资源文件丢失
    if total_original_resources != total_converted_resources:
        report_content.append(f'<tr class="warning"><th>资源匹配状态</th><td>资源文件数量不匹配！可能有资源文件丢失或重复。</td></tr>\n')
        report_content.append(f'<tr class="warning"><th>详细信息</th><td>原始资源数: {total_original_resources}, 转换后资源数: {total_converted_resources}</td></tr>\n')
    else:
        report_content.append(f'<tr class="success"><th>资源匹配状态</th><td>资源文件数量匹配，所有资源文件都已成功转换。</td></tr>\n')
    report_content.append('</table>\n')
    report_content.append('</div>\n')
    
    # 生成缺失资源文件报告（HTML格式）
    if missing_resources_by_html:
        report_content.append('<h2>缺失资源文件报告</h2>\n')
        report_content.append('<div class="table-container">\n')
        report_content.append('<table>\n')
        report_content.append('<tr>\n')
        report_content.append('<th>HTML文件</th>\n')
        report_content.append('<th>HTML文件路径</th>\n')
        report_content.append('<th>缺失资源文件名</th>\n')
        report_content.append('<th>资源文件大小</th>\n')
        report_content.append('<th>资源文件哈希</th>\n')
        report_content.append('</tr>\n')
        
        for missing in missing_resources_by_html:
            report_content.append('<tr class="danger">\n')
            report_content.append(f'<td>{missing["html_file"]}</td>\n')
            report_content.append(f'<td class="file-path">{missing["html_path"]}</td>\n')
            report_content.append(f'<td>{missing["resource_name"]}</td>\n')
            report_content.append(f'<td>{missing["resource_size"]} bytes</td>\n')
            report_content.append(f'<td>{missing["resource_hash"]}</td>\n')
            report_content.append('</tr>\n')
        
        report_content.append('</table>\n')
        report_content.append('</div>\n')
        report_content.append(f'<p class="danger">共发现 {len(missing_resources_by_html)} 个缺失的资源文件。</p>\n')
    else:
        report_content.append('<h2>缺失资源文件报告</h2>\n')
        report_content.append('<p class="success">✅ 未发现缺失的资源文件。</p>\n')
    
    # 检查哈希值是否匹配（HTML格式）
    report_content.append('<h2>资源文件完整性检查</h2>\n')
    
    # 收集所有转换后资源文件
    all_converted_resources = []
    for root, dirs, files in os.walk(output_dir):
        for dir_name in dirs:
            if dir_name == 'assets':
                assets_dir = os.path.join(root, dir_name)
                for a_root, a_dirs, a_files in os.walk(assets_dir):
                    for file in a_files:
                        file_path = os.path.join(a_root, file)
                        file_info = get_file_info(file_path)
                        if file_info:
                            all_converted_resources.append(file_info)
    
    # 构建原始资源哈希映射（包含所属HTML文件）
    original_hash_map = {}
    for info in conversion_info:
        if not info:
            continue
            
        for res in info['original_resources']:
            if res['hash'] in original_hash_map:
                original_hash_map[res['hash']].append({
                    'filename': res['filename'],
                    'html_file': os.path.basename(info['input_file']),
                    'html_path': info['input_file']
                })
            else:
                original_hash_map[res['hash']] = [{
                    'filename': res['filename'],
                    'html_file': os.path.basename(info['input_file']),
                    'html_path': info['input_file']
                }]
    
    # 构建转换后资源哈希映射
    converted_hash_map = {}
    for res in all_converted_resources:
        if res['hash'] in converted_hash_map:
            converted_hash_map[res['hash']].append(res['filename'])
        else:
            converted_hash_map[res['hash']] = [res['filename']]
    
    # 检查是否有哈希值不匹配的资源
    missing_hashes = [h for h in original_hash_map if h not in converted_hash_map]
    extra_hashes = [h for h in converted_hash_map if h not in original_hash_map]
    
    if missing_hashes:
        report_content.append('<div class="table-container">\n')
        report_content.append('<table>\n')
        report_content.append('<tr><th>缺失资源文件（哈希值不匹配）</th></tr>\n')
        for h in missing_hashes:
            for res_info in original_hash_map[h]:
                report_content.append(f'<tr class="warning"><td>所属HTML: {res_info["html_file"]}, 文件名: {res_info["filename"]}, 哈希值: {h}</td></tr>\n')
        report_content.append('</table>\n')
        report_content.append('</div>\n')
    
    if extra_hashes:
        report_content.append('<div class="table-container">\n')
        report_content.append('<table>\n')
        report_content.append('<tr><th>多余资源文件（哈希值不匹配）</th></tr>\n')
        for h in extra_hashes:
            report_content.append(f'<tr class="warning"><td>哈希值: {h}, 文件名: {"<br>".join(converted_hash_map[h])}</td></tr>\n')
        report_content.append('</table>\n')
        report_content.append('</div>\n')
    
    if not missing_hashes and not extra_hashes:
        report_content.append('<p class="success">✅ 所有资源文件的哈希值匹配，文件内容完整。</p>\n')
    
    # 添加Markdown中引用但实际文件不存在的资源检查（HTML格式）
    report_content.append('<h2>Markdown资源引用检查</h2>\n')
    
    md_missing_resources = []
    
    for info in conversion_info:
        if not info:
            continue
        
        # 提取Markdown中引用的资源文件
        referenced_resources = extract_referenced_resources(info['output_file'])
        
        if referenced_resources:
            # 获取对应的assets目录
            html_assets_dir = os.path.join(os.path.dirname(info['output_file']), 'assets')
            
            for resource_name in referenced_resources:
                resource_path = os.path.join(html_assets_dir, resource_name)
                if not os.path.exists(resource_path):
                    md_missing_resources.append({
                        'html_file': os.path.basename(info['input_file']),
                        'md_file': info['output_file'],
                        'resource_name': resource_name
                    })
    
    if md_missing_resources:
        report_content.append('<div class="table-container">\n')
        report_content.append('<table>\n')
        report_content.append('<tr>\n')
        report_content.append('<th>HTML文件</th>\n')
        report_content.append('<th>MD文件</th>\n')
        report_content.append('<th>缺失资源文件</th>\n')
        report_content.append('</tr>\n')
        for missing in md_missing_resources:
            report_content.append('<tr class="danger">\n')
            report_content.append(f'<td>{missing["html_file"]}</td>\n')
            report_content.append(f'<td class="file-path">{missing["md_file"]}</td>\n')
            report_content.append(f'<td>{missing["resource_name"]}</td>\n')
            report_content.append('</tr>\n')
        report_content.append('</table>\n')
        report_content.append('</div>\n')
    else:
        report_content.append('<p class="success">✅ 所有Markdown文件中引用的资源文件都存在。</p>\n')
    
    # 关闭HTML标签
    report_content.append('</body>\n')
    report_content.append('</html>\n')
    
    # 合并报告内容
    full_report = ''.join(report_content)
    
    # 去除所有可能的0字符和其他二进制字符
    clean_report = re.sub(r'[^\x0A\x0D\x09\x20-\x7E\u4E00-\u9FFF]', '', full_report)
    
    # 写入清理后的报告
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(clean_report)
    
    print(f"转换报告已生成: {report_file}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='批量将HTML文件转换为Markdown文件')
    parser.add_argument('input_dir', help='输入目录路径')
    parser.add_argument('--output', '-o', default='out', help='输出目录路径，默认是out')
    parser.add_argument('--exclude-index', action='store_true', help='剔除后缀为_index.html的文件')
    
    args = parser.parse_args()
    
    input_dir = os.path.abspath(args.input_dir)
    output_dir = os.path.abspath(args.output)
    
    print(f"输入目录: {input_dir}")
    print(f"输出目录: {output_dir}")
    if args.exclude_index:
        print("将剔除后缀为_index.html的文件")
    print("开始转换...")
    
    convert_html_to_md(input_dir, output_dir, args.exclude_index)
    
    print("转换完成！")
    print("转换报告已生成在输出目录中。")