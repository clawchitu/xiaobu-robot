"""把 src/ 里的 Markdown 排成 A4 的 PDF。

用法（在 docs/装配教程/ 下）：
  PY=~/.tomo/workspace/.venvs/cad/bin/python
  $PY build_pdf.py                 两册都出
  $PY build_pdf.py 第一册          只出名字里带“第一册”的
  $PY build_pdf.py --pages DIR     另外把每一页存成 PNG 到 DIR（检查排版用，要装 poppler 的 pdftoppm）

要求：Python 包 markdown；Google Chrome（无头模式打印 PDF），路径可以用环境变量 CHROME 指定。

Markdown 里用到的两样扩展写法：
  !!! warn "标题"        提示框。类型：warn 容易装错或者压坏、unsure 要试了才知道、check 装完检查、tip 小窍门
      框里的字（缩进 4 格）
  {{include 文件名.md}}  把另一个文件原样接进来（通用页用）
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
BOOKS = ["第一册-履带小样", "第二册-右手臂"]
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
ICON = {"warn": "注意", "unsure": "要试了才知道", "check": "装完检查", "tip": "小窍门"}


def load(name):
    text = open(os.path.join(SRC, name), encoding="utf-8").read()
    return re.sub(r"\{\{include (.+?)\}\}", lambda m: load(m.group(1).strip()), text)


def to_html(book):
    text = load(book + ".md")
    body = markdown.markdown(text, extensions=["tables", "admonition", "attr_list", "md_in_html", "sane_lists"])
    # 每个二级标题连同后面的内容包成一块，方便控制分页
    parts = re.split(r"(?=<h2)", body)
    body = parts[0] + "".join('<section class="step">%s</section>' % p for p in parts[1:])
    css = open(os.path.join(SRC, "style.css"), encoding="utf-8").read()
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>%s</title><style>%s</style></head>'
            '<body>%s</body></html>') % (book, css, body)


def build(book, pages_dir=None):
    html = to_html(book)
    html_path = os.path.join(SRC, "." + book + ".html")          # 放在 src/ 里，图片的相对路径 ../img/ 才对得上
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    pdf = os.path.join(HERE, book + ".pdf")
    prof = tempfile.mkdtemp(prefix="chrome-pdf-")
    try:
        r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--user-data-dir=" + prof,
                            "--print-to-pdf=" + pdf, "file://" + html_path], capture_output=True, text=True, timeout=300)
        if not os.path.exists(pdf):
            raise SystemExit("Chrome 没出 PDF：\n" + r.stderr[-2000:])
    finally:
        shutil.rmtree(prof, ignore_errors=True)
        os.remove(html_path)
    print("->", pdf)
    if pages_dir:
        d = os.path.join(pages_dir, book)
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        subprocess.run(["pdftoppm", "-r", "70", "-png", pdf, os.path.join(d, "p")], check=True)
        print("   每页的图：", d, len(os.listdir(d)), "页")


if __name__ == "__main__":
    args = sys.argv[1:]
    pages = None
    if "--pages" in args:
        pages = args[args.index("--pages") + 1]
        del args[args.index("--pages"):args.index("--pages") + 2]
    for b in BOOKS:
        if (not args or any(a in b for a in args)) and os.path.exists(os.path.join(SRC, b + ".md")):
            build(b, pages)
