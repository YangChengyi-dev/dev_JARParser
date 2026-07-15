"""
JARParser CLI — 命令行小说 JAR 解析工具
用法:
    python -m cli.main 小说.jar                 # 解析单个文件
    python -m cli.main 小说.jar -o ./output      # 指定输出目录
    python -m cli.main *.jar -o ./output         # 批量转换
    python -m cli.main 小说.jar --info           # 仅显示书籍信息
    python -m cli.main 小说.jar --text-only      # 仅提取文本，不提取图片
"""

import argparse
import sys
import os
from pathlib import Path

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import JARParser


def main():
    parser = argparse.ArgumentParser(
        prog="jarparser",
        description="解析 JIEQI CMS 生成的 JAR 格式电子书，提取为 TXT + 图片，无需 Java 环境。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python -m cli.main book.jar                    直接解析，输出到 ./output/
  python -m cli.main book.jar -o ./novel          指定输出目录
  python -m cli.main *.jar -o ./books             批量转换
  python -m cli.main book.jar --info              只查看书籍信息
  python -m cli.main book.jar --text-only         只导出文本
        """,
    )
    parser.add_argument(
        "files", nargs="+",
        help="要解析的 JAR 文件路径（支持通配符，如 *.jar）"
    )
    parser.add_argument(
        "-o", "--output", default="./output",
        help="输出目录 (默认: ./output)"
    )
    parser.add_argument(
        "--info", action="store_true",
        help="仅显示书籍信息，不提取内容"
    )
    parser.add_argument(
        "--text-only", action="store_true",
        help="仅提取文本，不提取图片"
    )

    args = parser.parse_args()

    total = len(args.files)
    success = 0
    skipped = 0

    for i, jar_file in enumerate(args.files, 1):
        jar_path = Path(jar_file)
        print(f"\n[{i}/{total}] {jar_path.name}")
        print("-" * 50)

        if not jar_path.exists():
            print(f"  [跳过] 文件不存在")
            skipped += 1
            continue

        if not JARParser.is_valid(str(jar_path)):
            print(f"  [跳过] 不是有效的 JIEQI 小说 JAR 文件")
            skipped += 1
            continue

        try:
            with JARParser(str(jar_path)) as jp:
                info = jp.parse_book_info()

                print(f"  书名: {info.title}")
                print(f"  来源: {info.vendor} v{info.version}")
                print(f"  章节: {info.chapter_count} 章")

                for ch in info.chapters:
                    print(f"    [{ch.file_name}] {ch.title}")

                imgs = jp.list_images()
                if imgs:
                    print(f"  图片: {len(imgs)} 张 ({', '.join(imgs)})")

                if args.info:
                    success += 1
                    continue

                # 创建输出子目录
                safe_name = info.title or jar_path.stem
                safe_name = "".join(c for c in safe_name if c not in r'\/:*?"<>|')
                book_out = os.path.join(args.output, safe_name)
                os.makedirs(book_out, exist_ok=True)

                # 导出 TXT
                txt_path = os.path.join(book_out, f"{safe_name}.txt")
                jp.export_txt(txt_path)
                print(f"  [TXT] {txt_path}")

                # 提取图片
                if not args.text_only and imgs:
                    img_dir = os.path.join(book_out, 'images')
                    saved = jp.extract_images(img_dir)
                    for s in saved:
                        print(f"  [IMG] {s}")

                success += 1

        except Exception as e:
            print(f"  [错误] {e}")
            skipped += 1

    print(f"\n{'=' * 50}")
    print(f"完成: {success} 成功, {skipped} 跳过/失败, 共 {total} 个文件")


if __name__ == "__main__":
    main()
