#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HTML to Markdown批量转换工具
功能：
1. 批量转换目录下所有HTML文件（包括子目录）
2. 保持原有的目录结构
3. 处理资源文件（图片、PDF等）
4. 将资源文件复制到assets目录
"""

import os
import shutil
import re
from bs4 import BeautifulSoup
import html2text


def convert_html_to_md(input_dir, output_dir):
    """
    批量转换HTML文件到Markdown
    :param input_dir: 输入目录
    :param output_dir: 输出目录
    """
    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)
    
    # 遍历输入目录中的所有文件和子目录
    for root, dirs, files in os.walk(input_dir):
        # 处理当前目录下的文件
        for file in files:
            if file.endswith('.html') or file.endswith('.htm'):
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
                convert_single_file(input_file_path, output_file_path, assets_dir)
                
                print(f"已转换: {input_file_path} -> {output_file_path}")


def convert_single_file(input_file, output_file, assets_dir):
    """
    转换单个HTML文件到Markdown并处理资源文件
    :param input_file: 输入HTML文件路径
    :param output_file: 输出Markdown文件路径
    :param assets_dir: 资源文件保存目录
    """
    # 读取HTML文件
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            html_content = f.read()
    except Exception as e:
        print(f"读取文件时出错: {input_file} - {e}")
        return
    
    # 解析HTML内容
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # 找到对应的_files目录
    html_filename = os.path.basename(input_file)
    html_name_without_ext = os.path.splitext(html_filename)[0]
    files_dir_name = f"{html_name_without_ext}_files"
    files_dir_path = os.path.join(os.path.dirname(input_file), files_dir_name)
    
    # 如果_files目录存在，处理其中的资源文件
    if os.path.exists(files_dir_path):
        # 处理所有链接和图片
        process_resources(soup, files_dir_path, assets_dir)
    
    # 处理图片和链接的组合，将它们分开
    # 查找所有包含图片的链接
    try:
        # 使用列表复制避免修改时出现问题
        for a_tag in list(soup.find_all('a'))[:]:  # 限制处理数量，避免性能问题
            img_tag = a_tag.find('img')
            if img_tag:
                # 提取图片和链接信息
                img_src = img_tag.get('src', '')
                img_alt = img_tag.get('alt', '')
                link_href = a_tag.get('href', '')
                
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
    
    # 保存Markdown文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(md_content)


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
        # 定义固定的特殊字符映射表
        char_map = {
            '[': 'a',  # 左方括号
            ']': 'b',  # 右方括号
            '{': 'c',  # 左花括号
            '}': 'd',  # 右花括号
            ':': 'e',  # 冒号
            ';': 'f',  # 分号
            '!': 'g',  # 感叹号
            '"': 'h',  # 双引号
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
            ',': 'C',  # 逗号
            '.': 'D'   # 点号（可选，仅当需要时启用）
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
    """
    # 获取_files目录的名称
    files_dir_name = os.path.basename(files_dir)
    # 用于跟踪已复制的文件，避免重复复制
    copied_files = {}
    
    # 处理图片标签
    try:
        for img_tag in soup.find_all('img'):
            src = img_tag.get('src', '')
            if files_dir_name in src:
                # 提取文件名
                original_filename = os.path.basename(src)
                # 规范化文件名
                normalized_filename = normalize_filename(original_filename)
                
                # 检查是否已存在相同的文件名
                if normalized_filename in copied_files:
                    # 使用已存在的唯一文件名
                    unique_filename = copied_files[normalized_filename]
                else:
                    # 获取唯一的文件名
                    unique_filename = get_unique_filename(assets_dir, normalized_filename)
                    # 复制资源文件
                    src_file = os.path.join(files_dir, original_filename)
                    dest_file = os.path.join(assets_dir, unique_filename)
                    if os.path.exists(src_file):
                        shutil.copy2(src_file, dest_file)
                    # 记录映射关系
                    copied_files[normalized_filename] = unique_filename
                
                # 构建新的路径
                new_path = f"assets/{unique_filename}"
                # 更新HTML中的路径
                img_tag['src'] = new_path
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
                
                # 检查是否已存在相同的文件名
                if normalized_filename in copied_files:
                    # 使用已存在的唯一文件名
                    unique_filename = copied_files[normalized_filename]
                else:
                    # 获取唯一的文件名
                    unique_filename = get_unique_filename(assets_dir, normalized_filename)
                    # 复制资源文件
                    src_file = os.path.join(files_dir, original_filename)
                    dest_file = os.path.join(assets_dir, unique_filename)
                    if os.path.exists(src_file):
                        shutil.copy2(src_file, dest_file)
                    # 记录映射关系
                    copied_files[normalized_filename] = unique_filename
                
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


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='批量将HTML文件转换为Markdown文件')
    parser.add_argument('input_dir', help='输入目录路径')
    parser.add_argument('--output', '-o', default='out', help='输出目录路径，默认是out')
    
    args = parser.parse_args()
    
    input_dir = os.path.abspath(args.input_dir)
    output_dir = os.path.abspath(args.output)
    
    print(f"输入目录: {input_dir}")
    print(f"输出目录: {output_dir}")
    print("开始转换...")
    
    convert_html_to_md(input_dir, output_dir)
    
    print("转换完成！")