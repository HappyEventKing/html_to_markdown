# HTML到Markdown批量转换工具

这是一个用于将HTML文件批量转换为Markdown文件的Python工具，支持保持目录结构和处理资源文件。

## 功能特点

1. **批量转换**：支持转换目录下所有HTML文件以及递归所有子目录中的HTML文件
2. **保持目录结构**：转换后的Markdown文件的目录结构与原始HTML文件保持一致
3. **资源文件处理**：自动处理HTML中的图片和其他资源文件（PDF、ZIP、EXE等）
4. **资源文件复制**：将资源文件复制到转换后的Markdown文件同目录下的assets目录中

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本用法

```bash
python html_to_md.py <input_dir>
```

- `<input_dir>`：包含HTML文件的输入目录
- 转换后的文件将默认输出到`out`目录

### 指定输出目录

```bash
python html_to_md.py <input_dir> --output <output_dir>
```

或者使用短选项：

```bash
python html_to_md.py <input_dir> -o <output_dir>
```

### 剔除_index.html文件

```bash
python html_to_md.py <input_dir> --exclude-index
```

这个选项会剔除所有后缀为`_index.html`的文件，不进行转换。

## 示例

### 示例1：基本转换

```bash
python html_to_md.py ./html_files
```

这将转换`./html_files`目录下的所有HTML文件，并将结果输出到`out`目录。

### 示例2：指定输出目录

```bash
python html_to_md.py ./html_files --output ./markdown_files
```

这将转换`./html_files`目录下的所有HTML文件，并将结果输出到`./markdown_files`目录。

### 示例3：剔除_index.html文件

```bash
python html_to_md.py ./html_files --exclude-index
```

这将转换`./html_files`目录下的所有HTML文件，但剔除所有后缀为`_index.html`的文件。

### 示例4：组合使用

```bash
python html_to_md.py ./html_files --output ./markdown_files --exclude-index
```

这将转换`./html_files`目录下的所有HTML文件（剔除`_index.html`文件），并将结果输出到`./markdown_files`目录。

## 资源文件处理

对于HTML文件中引用的资源文件（如图片、PDF等），程序会：

1. 在Markdown文件同目录下创建`assets`目录
2. 将资源文件从原始的`{html文件名}_files`目录复制到`assets`目录
3. 更新Markdown文件中的资源路径，指向`assets`目录
4. 为同名资源文件生成唯一文件名，避免覆盖

## 转换报告

转换完成后，程序会在输出目录中生成`conversion_report.md`文件，包含：

1. 转换文件对照表
2. 已剔除文件列表（如果使用了--exclude-index选项）
3. 原始资源文件汇总
4. 转换后资源文件汇总
5. 统计结果
6. 资源文件完整性检查

例如，原始HTML中的：
```html
<a href="PDF - file.ncnynl.com_files/CMake Practice.pdf"><img src="PDF - file.ncnynl.com_files/95fdf9da35d698ad55c0364657155d63.png" alt="CMake Practice.pdf"></a>
```

转换后Markdown中的：
```markdown
![CMake Practice.pdf](assets/95fdf9da35d698ad55c0364657155d63.png)
[CMake Practice.pdf](assets/CMake Practice.pdf)
```

## 注意事项

1. 确保原始HTML文件及其对应的`{html文件名}_files`目录在同一目录下
2. 程序会自动忽略不存在的资源文件
3. 转换过程中会保持原始的目录结构
4. 使用`--exclude-index`选项时，所有后缀为`_index.html`的文件都会被剔除，不进行转换

## 系统要求

- Python 3.6或更高版本
- 安装了所需的依赖包（beautifulsoup4和html2text）

## 命令行参数

| 参数 | 说明 |
|------|------|
| `<input_dir>` | 包含HTML文件的输入目录（必填） |
| `--output, -o` | 输出目录路径，默认是out |
| `--exclude-index` | 剔除后缀为_index.html的文件 |