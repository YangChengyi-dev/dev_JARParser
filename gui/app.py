"""
JARParser GUI — Tkinter 桌面应用
支持：打开 JAR 文件、预览内容、导出 TXT 和图片
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path
from PIL import Image, ImageTk

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import JARParser


class JARParserGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("JARParser - 小说 JAR 文件解析器")
        self.root.geometry("900x680")
        self.root.minsize(700, 500)

        self._parser = None
        self._info = None
        self._current_jar = None
        self._current_image = None
        self._image_files = []
        self._current_img_idx = 0

        self._build_ui()

    def _build_ui(self):
        # ---- 顶部工具栏 ----
        toolbar = ttk.Frame(self.root, padding=(10, 10, 10, 5))
        toolbar.pack(fill=tk.X)

        ttk.Label(toolbar, text="JAR 文件:").pack(side=tk.LEFT)

        self._file_var = tk.StringVar()
        self._file_entry = ttk.Entry(toolbar, textvariable=self._file_var, width=50)
        self._file_entry.pack(side=tk.LEFT, padx=(5, 5), fill=tk.X, expand=True)
        self._file_entry.bind("<Return>", lambda e: self._open_jar())

        ttk.Button(toolbar, text="浏览...", command=self._browse_file).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="打开", command=self._open_jar).pack(side=tk.LEFT)

        # ---- 主内容区 (上下分割) ----
        main_pane = ttk.PanedWindow(self.root, orient=tk.VERTICAL)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # 上半区：书籍信息 + 文本预览 (左右分割)
        top_pane = ttk.PanedWindow(main_pane, orient=tk.HORIZONTAL)
        main_pane.add(top_pane, weight=3)

        # 左侧：书籍信息
        info_frame = ttk.LabelFrame(top_pane, text="书籍信息", padding=(8, 5))
        top_pane.add(info_frame, weight=1)

        self._info_text = tk.Text(info_frame, height=10, width=30, state=tk.DISABLED,
                                   wrap=tk.WORD, font=("Microsoft YaHei", 10))
        self._info_text.pack(fill=tk.BOTH, expand=True)

        # 右侧：文本预览
        text_frame = ttk.LabelFrame(top_pane, text="内容预览", padding=(8, 5))
        top_pane.add(text_frame, weight=2)

        self._text_preview = scrolledtext.ScrolledText(
            text_frame, wrap=tk.WORD,
            font=("Microsoft YaHei", 10)
        )
        self._text_preview.pack(fill=tk.BOTH, expand=True)

        # 章节选择
        ch_frame = ttk.Frame(text_frame)
        ch_frame.pack(fill=tk.X, pady=(5, 0))
        ttk.Label(ch_frame, text="章节:").pack(side=tk.LEFT)
        self._chapter_var = tk.StringVar()
        self._chapter_combo = ttk.Combobox(ch_frame, textvariable=self._chapter_var,
                                            state="readonly", width=30)
        self._chapter_combo.pack(side=tk.LEFT, padx=(5, 0))
        self._chapter_combo.bind("<<ComboboxSelected>>", self._on_chapter_select)

        # 下半区：图片预览 + 操作按钮
        bottom_frame = ttk.Frame(main_pane, height=180)
        main_pane.add(bottom_frame, weight=1)

        # 图片预览
        img_frame = ttk.LabelFrame(bottom_frame, text="图片预览", padding=(8, 5))
        img_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self._img_label = ttk.Label(img_frame, text="暂无图片", anchor=tk.CENTER)
        self._img_label.pack(fill=tk.BOTH, expand=True)

        img_nav = ttk.Frame(img_frame)
        img_nav.pack(fill=tk.X, pady=(5, 0))
        ttk.Button(img_nav, text="< 上一张", command=self._prev_image).pack(side=tk.LEFT)
        self._img_counter = ttk.Label(img_nav, text="0/0")
        self._img_counter.pack(side=tk.LEFT, padx=10)
        ttk.Button(img_nav, text="下一张 >", command=self._next_image).pack(side=tk.LEFT)

        # 操作按钮
        btn_frame = ttk.Frame(bottom_frame, padding=(10, 0, 0, 0))
        btn_frame.pack(side=tk.RIGHT, fill=tk.Y)

        self._export_btn = ttk.Button(btn_frame, text="导出 TXT + 图片",
                                       command=self._export, state=tk.DISABLED)
        self._export_btn.pack(pady=(10, 5), fill=tk.X)

        self._export_txt_btn = ttk.Button(btn_frame, text="仅导出 TXT",
                                           command=self._export_txt_only, state=tk.DISABLED)
        self._export_txt_btn.pack(pady=(0, 5), fill=tk.X)

        # 状态栏
        self._status_var = tk.StringVar(value="就绪 - 请打开一个 JAR 文件")
        status_bar = ttk.Label(self.root, textvariable=self._status_var,
                                relief=tk.SUNKEN, anchor=tk.W, padding=(10, 3))
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    # ---- 文件操作 ----

    def _browse_file(self):
        path = filedialog.askopenfilename(
            title="选择 JAR 小说文件",
            filetypes=[("JAR 文件", "*.jar"), ("所有文件", "*.*")]
        )
        if path:
            self._file_var.set(path)
            self._open_jar()

    def _open_jar(self):
        path = self._file_var.get().strip()
        if not path:
            return

        if not JARParser.is_valid(path):
            messagebox.showwarning("无效文件", "该文件不是有效的 JIEQI 小说 JAR 格式。")
            self._status_var.set("无效的 JAR 文件")
            return

        try:
            self._parser = JARParser(path)
            self._parser._zip = __import__('zipfile').ZipFile(path, 'r')
            self._info = self._parser.parse_book_info()
            self._current_jar = path

            self._update_images()
            self._update_info()
            self._update_chapter_list()
            self._update_text_preview()

            self._export_btn.config(state=tk.NORMAL)
            self._export_txt_btn.config(state=tk.NORMAL)
            self._status_var.set(f"已加载: {self._info.title} ({self._info.chapter_count} 章)")

        except Exception as e:
            messagebox.showerror("打开失败", str(e))
            self._status_var.set("打开失败")

    # ---- UI 更新 ----

    def _update_info(self):
        text = f"书名: {self._info.title}\n"
        text += f"来源: {self._info.vendor}\n"
        text += f"版本: {self._info.version}\n"
        text += f"章节: {self._info.chapter_count} 章\n"
        text += f"图片: {len(self._image_files)} 张\n"
        text += f"\n--- 章节目录 ---\n"
        for ch in self._info.chapters:
            text += f"[{ch.file_name}] {ch.title}\n"

        self._info_text.config(state=tk.NORMAL)
        self._info_text.delete("1.0", tk.END)
        self._info_text.insert("1.0", text)
        self._info_text.config(state=tk.DISABLED)

    def _update_chapter_list(self):
        titles = [ch.title for ch in self._info.chapters]
        self._chapter_combo['values'] = titles
        if titles:
            self._chapter_combo.current(0)

    def _update_images(self):
        self._image_files = self._parser.list_images()
        self._current_img_idx = 0
        self._show_image()

    def _show_image(self):
        if not self._image_files:
            self._img_label.config(image="", text="暂无图片")
            self._img_counter.config(text="0/0")
            return

        total = len(self._image_files)
        self._img_counter.config(text=f"{self._current_img_idx + 1}/{total}")

        try:
            img_data = self._parser._zip.read(self._image_files[self._current_img_idx])
            from io import BytesIO
            pil_img = Image.open(BytesIO(img_data))
            # 保持比例缩放
            max_w, max_h = 160, 140
            pil_img.thumbnail((max_w, max_h), Image.LANCZOS)
            self._current_image = ImageTk.PhotoImage(pil_img)
            self._img_label.config(image=self._current_image, text="")
        except Exception:
            self._img_label.config(image="", text="无法预览")

    def _prev_image(self):
        if self._image_files:
            self._current_img_idx = (self._current_img_idx - 1) % len(self._image_files)
            self._show_image()

    def _next_image(self):
        if self._image_files:
            self._current_img_idx = (self._current_img_idx + 1) % len(self._image_files)
            self._show_image()

    def _update_text_preview(self):
        self._text_preview.delete("1.0", tk.END)
        if self._info and self._info.chapters:
            ch = self._info.chapters[0]
            text = self._parser.extract_chapter_text(ch)
            self._text_preview.insert("1.0", text)

    def _on_chapter_select(self, event=None):
        idx = self._chapter_combo.current()
        if idx < 0 or not self._info:
            return
        ch = self._info.chapters[idx]
        text = self._parser.extract_chapter_text(ch)
        self._text_preview.delete("1.0", tk.END)
        self._text_preview.insert("1.0", text)

    # ---- 导出 ----

    def _export(self):
        out_dir = filedialog.askdirectory(title="选择导出目录")
        if not out_dir:
            return
        out_dir = os.path.join(out_dir, self._info.title or "output")
        try:
            # TXT
            txt_path = os.path.join(out_dir, f"{self._info.title}.txt")
            self._parser.export_txt(txt_path)
            # 图片
            img_dir = os.path.join(out_dir, 'images')
            self._parser.extract_images(img_dir)
            messagebox.showinfo("导出成功",
                                f"已导出到:\n{txt_path}\n图片: {img_dir}")
            self._status_var.set(f"导出完成: {txt_path}")
        except Exception as e:
            messagebox.showerror("导出失败", str(e))

    def _export_txt_only(self):
        out_dir = filedialog.askdirectory(title="选择导出目录")
        if not out_dir:
            return
        out_dir = os.path.join(out_dir, self._info.title or "output")
        try:
            txt_path = os.path.join(out_dir, f"{self._info.title}.txt")
            self._parser.export_txt(txt_path)
            messagebox.showinfo("导出成功", f"TXT 已导出到:\n{txt_path}")
            self._status_var.set(f"TXT 导出完成: {txt_path}")
        except Exception as e:
            messagebox.showerror("导出失败", str(e))

    def __del__(self):
        if self._parser and self._parser._zip:
            self._parser._zip.close()


def main():
    root = tk.Tk()
    app = JARParserGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
