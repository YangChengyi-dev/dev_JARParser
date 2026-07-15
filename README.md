# JARParser - 小说 JAR 文件解析器

## 需求来源

同学买了一台鸿蒙电脑，想看以前下载的 JAR 格式小说，发现：
- 去鸿蒙应用商店下载了功能机 Java 模拟器，只能打开欢迎页，JAR 内容不可读（因为缺少 JAD 描述文件）
- 为了看一本小说去装几百 MB 的 JRE 实在太荒唐

**JAR 小说文件本质就是 ZIP 压缩包**，里面包含了一个 Java ME 阅读器程序和小说正文。我们的思路很简单：不跑 Java 代码，直接从 ZIP 包里把文本和图片抠出来，转成通用的 TXT 格式。

## 功能特性

- **零依赖 Java**：纯 Python 实现，无需 JRE/JDK 环境
- **自动编码识别**：支持 UTF-16LE、GBK、UTF-8 等多种文本编码
- **章节目录解析**：自动识别章节结构，支持章节导航
- **图片提取**：提取 JAR 内的封面和插图（PNG/JPG/GIF/BMP）
- **文本清洗**：自动去除 JIEQI CMS 生成的 HTML 标签
- **双层界面**：命令行（批量处理）+ 桌面 GUI（预览浏览）
- **独立打包**：PyInstaller 一键生成 .exe，完全不依赖运行环境

---

## 项目结构

```
dev_JARParser/
├── main.py                 # 入口：无参数启动 GUI，有参数启动 CLI
├── core/
│   ├── jar_parser.py       # 核心引擎
│   └── __init__.py
├── cli/
│   ├── main.py             # 命令行工具
│   └── __init__.py
├── gui/
│   ├── app.py              # Tkinter 桌面应用
│   └── __init__.py
├── build.bat               # 一键打包 EXE
├── JARParser.spec          # PyInstaller 配置
├── requirements.txt        # 依赖列表
└── .gitignore
```

---

## 技术细节

### 支持的 JAR 格式

当前针对 **JIEQI CMS**（www.jieqi.com）生成的 JAR 电子书格式，特征：
- 文件 `0` 为二进制章节目录索引（文件号+字节大小+UTF-8 章节标题）
- 文件 `1` ~ `N` 为 UTF-16LE 编码的小说正文
- 包含 `JavaBook.class` 及配套 Java ME 阅读器程序
- 图片为 `icon.png` 等资源文件

### TOC 二进制结构

```
00 01           # 版本标记
30              # 自身文件编号 ('0')
00 0C           # 书名长度 (12 字节)
E6 81 8B ...    # UTF-8 书名
00              # 分隔符
02              # 标记
31 33           # 章节数 ("13")
00 1A           # 第一条目长度 (2 字节大端)
31 2C 31 34 ... # 条目数据: "文件号,字节大小,UTF-8标题"
...
```

### 编码检测策略

1. 检测每字节是否低位为 `0x00` → UTF-16LE
2. 尝试 Python 默认 UTF-16 解码
3. 回退 GBK
4. 最终回退 UTF-8（replace 容错）

---

## 快速开始

### 环境要求

- **Python 3.11+**
- **Pillow**（图片预览，仅 GUI 需要）

```bash
pip install -r requirements.txt
```

### 运行

```bash
# GUI 模式（双击启动或直接运行）
python main.py

# CLI 单文件
python main.py 小说.jar -o ./output

# CLI 批量转换
python main.py *.jar -o ./books

# CLI 仅查看书籍信息
python main.py 小说.jar --info

# CLI 仅导出文本（不提取图片）
python main.py 小说.jar --text-only
```

### 打包为独立 EXE

```bash
# Windows 下双击运行
build.bat

# 生成文件位于 dist/JARParser.exe
```

---

## GUI 使用说明

| 区域 | 功能 |
|------|------|
| 顶部工具栏 | 浏览选择 JAR 文件，或直接输入路径回车打开 |
| 左侧信息面板 | 显示书名、来源、版本、章节目录 |
| 右侧文本预览 | 查看各章节内容，下拉框切换章节 |
| 底部图片区 | 浏览封面和插图，支持前后翻页 |
| 导出按钮 | 导出 TXT + 图片，或仅导出 TXT |

---

## 依赖

| 库 | 用途 | 必需 |
|---|---|---|
| zipfile | JAR/ZIP 解包 | 是（内置） |
| struct | 二进制 TOC 解析 | 是（内置） |
| Tkinter | GUI 界面 | GUI 需要（内置） |
| Pillow | 图片预览 | GUI 需要 |
| PyInstaller | 打包 EXE | 仅打包需要 |
