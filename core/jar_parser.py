"""
JAR Parser 核心模块
解析 JIEQI CMS 生成的 JAR 格式电子书，提取文本和图片。
JAR 本质是 ZIP 格式，无需 Java 环境。
"""

import zipfile
import struct
import re
import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional, Tuple


@dataclass
class Chapter:
    """章节信息"""
    index: int          # 章节序号 (1-based)
    file_name: str      # JAR 内文件名
    file_size: int      # 原始字节数
    title: str          # 章节标题

@dataclass
class BookInfo:
    """书籍元信息"""
    title: str = ""
    vendor: str = ""
    version: str = ""
    chapter_count: int = 0
    chapters: List[Chapter] = field(default_factory=list)


class JARParser:
    """JAR 格式电子书解析器"""

    # 常见的小说 JAR 图片后缀
    IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.bmp'}

    def __init__(self, jar_path: str):
        self.jar_path = Path(jar_path)
        if not self.jar_path.exists():
            raise FileNotFoundError(f"文件不存在: {jar_path}")
        self._zip: Optional[zipfile.ZipFile] = None

    def __enter__(self):
        self._zip = zipfile.ZipFile(self.jar_path, 'r')
        return self

    def __exit__(self, *args):
        if self._zip:
            self._zip.close()

    # ---------- 检测 ----------

    @staticmethod
    def is_valid(jar_path: str) -> bool:
        """检测是否为有效的 JIEQI 小说 JAR 文件"""
        try:
            with zipfile.ZipFile(jar_path, 'r') as z:
                names = set(z.namelist())
                # JIEQI CMS 特征：有 "0" 作为目录索引 + 有 JavaBook.class
                return '0' in names and 'JavaBook.class' in names
        except (zipfile.BadZipFile, OSError):
            return False

    # ---------- TOC 解析 ----------

    def parse_book_info(self) -> BookInfo:
        """解析书籍元信息和章节目录"""
        if not self._zip:
            raise RuntimeError("请使用 with 语句或手动 open/close")

        info = BookInfo()

        # 1. 从 MANIFEST 获取基本信息
        try:
            mf = self._zip.read('META-INF/MANIFEST.MF').decode('utf-8')
            for line in mf.split('\n'):
                line = line.strip()
                if line.startswith('MIDlet-Name:'):
                    info.title = line.split(':', 1)[1].strip()
                elif line.startswith('MIDlet-Vendor:'):
                    info.vendor = line.split(':', 1)[1].strip()
                elif line.startswith('MIDlet-Version:'):
                    info.version = line.split(':', 1)[1].strip()
        except KeyError:
            pass

        # 2. 解析文件 "0" 的章节目录索引
        try:
            toc_raw = self._zip.read('0')
            chapters, toc_title = self._parse_toc(toc_raw)
            info.chapters = chapters
            info.chapter_count = len(chapters)
            # 如果 MANIFEST 里没有书名，从 TOC 中取
            if not info.title and toc_title:
                info.title = toc_title
        except KeyError:
            pass

        return info

    def _parse_toc(self, data: bytes) -> List[Chapter]:
        """解析二进制章节目录索引"""
        chapters = []
        pos = 0

        # 跳过文件自身编号标记 (00 01 3X 00)
        pos += 4

        # 书名长度 (1 字节) + 书名字符串 (UTF-8)
        title_len = data[pos]
        pos += 1
        toc_title = ""
        try:
            toc_title = data[pos:pos + title_len].decode('utf-8')
        except UnicodeDecodeError:
            pass
        pos += title_len

        # 分隔符 00
        pos += 1

        # 标记字节 02
        pos += 1

        # 章节数 (ASCII 数字，两位)
        chapter_count_str = data[pos:pos+2].decode('ascii')
        chapter_count = int(chapter_count_str)
        pos += 2

        # 逐条解析章节信息
        for _ in range(chapter_count):
            # 条目长度 (2 字节，大端)
            entry_len = struct.unpack('>H', data[pos:pos+2])[0]
            pos += 2

            entry_data = data[pos:pos + entry_len]
            pos += entry_len

            # 解析 "文件号,字节大小,章节标题"
            # 格式: ASCII 前缀 (文件号,大小,) + UTF-8 后缀 (标题)
            entry_str = entry_data.decode('ascii', errors='ignore')
            match = re.match(r'^(\d+),(\d+),', entry_str)
            if not match:
                try:
                    title = entry_data.decode('utf-8')
                except UnicodeDecodeError:
                    title = entry_str
                chapters.append(Chapter(
                    index=len(chapters) + 1,
                    file_name="",
                    file_size=0,
                    title=title.strip()
                ))
                continue

            file_num = match.group(1)
            file_size = int(match.group(2))
            prefix_len = match.end()

            title_bytes = entry_data[prefix_len:]
            try:
                title = title_bytes.decode('utf-8')
            except UnicodeDecodeError:
                title = entry_str[prefix_len:]

            chapters.append(Chapter(
                index=len(chapters) + 1,
                file_name=file_num,
                file_size=file_size,
                title=title.strip()
            ))

        return chapters, toc_title

    # ---------- 文本提取 ----------

    def extract_chapter_text(self, chapter: Chapter) -> str:
        """提取单个章节的文本内容"""
        if not self._zip:
            raise RuntimeError("请使用 with 语句或手动 open/close")

        raw = self._zip.read(chapter.file_name)
        return self._decode_text(raw)

    def extract_all_text(self) -> str:
        """提取全部章节，拼接为完整文本"""
        info = self.parse_book_info()
        parts = [f"{info.title}\n{'=' * 40}\n"]

        for ch in info.chapters:
            text = self.extract_chapter_text(ch)
            parts.append(f"\n{ch.title}\n{'-' * 30}\n")
            parts.append(text)
            parts.append("\n")

        return ''.join(parts)

    def _decode_text(self, raw: bytes) -> str:
        """自动检测编码并解码文本"""
        # UTF-16LE (无 BOM) — JIEQI CMS 最常用的编码
        if len(raw) >= 2 and raw[1] == 0x00:
            try:
                text = raw.decode('utf-16-le')
                return self._clean_text(text)
            except UnicodeDecodeError:
                pass

        # 尝试 UTF-16LE (Python 默认)
        try:
            text = raw.decode('utf-16')
            return self._clean_text(text)
        except UnicodeDecodeError:
            pass

        # 回退到 GBK
        try:
            text = raw.decode('gbk')
            return self._clean_text(text)
        except UnicodeDecodeError:
            pass

        # 最后尝试 UTF-8
        text = raw.decode('utf-8', errors='replace')
        return self._clean_text(text)

    @staticmethod
    def _clean_text(text: str) -> str:
        """清洗文本：去掉 JIEQI CMS 的 HTML 标签头"""
        # 去掉开头的 <...> 标签行（如 <第一卷 ■序幕>）
        text = re.sub(r'^<[^>]*>\s*[\r\n]+', '', text)
        return text

    # ---------- 图片提取 ----------

    def list_images(self) -> List[str]:
        """列出 JAR 内所有图片文件名"""
        if not self._zip:
            raise RuntimeError("请使用 with 语句或手动 open/close")
        return [
            name for name in self._zip.namelist()
            if Path(name).suffix.lower() in self.IMAGE_EXTENSIONS
        ]

    def extract_images(self, output_dir: str) -> List[str]:
        """提取所有图片到指定目录，返回已保存的文件路径列表"""
        if not self._zip:
            raise RuntimeError("请使用 with 语句或手动 open/close")

        os.makedirs(output_dir, exist_ok=True)
        saved = []

        for name in self._zip.namelist():
            if Path(name).suffix.lower() in self.IMAGE_EXTENSIONS:
                # 保持原始文件名，冲突时加前缀
                dest = Path(output_dir) / Path(name).name
                if dest.exists():
                    stem, ext = dest.stem, dest.suffix
                    dest = Path(output_dir) / f"{stem}_img{ext}"
                with open(dest, 'wb') as f:
                    f.write(self._zip.read(name))
                saved.append(str(dest))

        return saved

    # ---------- 导出 ----------

    def export_txt(self, output_path: str) -> str:
        """导出完整小说为单个 TXT 文件"""
        text = self.extract_all_text()
        os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(text)
        return output_path


# ---------- 便捷函数 ----------

def parse_jar(jar_path: str, output_dir: str = None) -> BookInfo:
    """一键解析 JAR 文件：提取文本 + 图片到指定目录"""
    with JARParser(jar_path) as parser:
        info = parser.parse_book_info()

        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

            # 导出 TXT
            txt_name = f"{info.title or 'output'}.txt"
            txt_path = os.path.join(output_dir, txt_name)
            parser.export_txt(txt_path)

            # 提取图片
            img_dir = os.path.join(output_dir, 'images')
            parser.extract_images(img_dir)

        return info
