"""JARParser 入口脚本 — 无 Java 环境的小说 JAR 文件解析器"""
import sys
import os

# 确保项目根目录在 path 中
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)


def main():
    if len(sys.argv) > 1:
        # 有命令行参数 → CLI 模式
        from cli.main import main as cli_main
        cli_main()
    else:
        # 无参数 → GUI 模式
        from gui.app import main as gui_main
        gui_main()


if __name__ == "__main__":
    main()
