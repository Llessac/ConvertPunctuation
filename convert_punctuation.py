#!/usr/bin/env python3
"""
将文本文件中的中文标点符号替换为英文标点。
用法:
    python convert_punctuation.py <输入文件> [-o 输出文件] [-i] [-c]

默认行为:
    生成一个新文件，文件名在原文件后添加 "_converted" 后缀。
    例如: example.py -> example_converted.py

选项:
    -o, --output     指定输出文件路径
    -i, --in-place       直接覆盖原文件（请确保已备份）
    -c, --comment-only   仅转换 Python 文件注释中的中文标点（仅适用于 .py 文件）
"""

import sys
import argparse
import re
import io
import tokenize

# 中文标点到英文标点的映射表
PUNCTUATION_MAP = {
    '（': '(',
    '）': ')',
    '，': ',',
    '；': ';',
    '：': ':',
    '。': '.',
    '？': '?',
    '！': '!',
    '“': '"',
    '”': '"',
    '‘': "'",
    '’': "'",
    '【': '[',
    '】': ']',
    '《': '<',
    '》': '>',
    '、': ',',   # 顿号替换为逗号（可按需修改）
    '～': '~',
    '％': '%',
    '＃': '#',
    '＆': '&',
    '＊': '*',
    '＋': '+',
    '－': '-',
    '／': '/',
    '＝': '=',
    '＜': '<',
    '＞': '>',
    '＠': '@',
    '＾': '^',
    '｜': '|',
    '｀': '`',
    '　': ' ',   # 全角空格替换为半角空格
}

# 构建正则表达式，匹配任意一个中文标点
CHINESE_PUNCT_RE = re.compile(
    '[' + re.escape(''.join(PUNCTUATION_MAP.keys())) + ']'
)


def convert_text(text: str) -> str:
    """将文本中的所有中文标点替换为英文标点"""
    return CHINESE_PUNCT_RE.sub(lambda m: PUNCTUATION_MAP[m.group()], text)


def _build_line_start_indices(text: str):
    """返回每行起始字符的全局索引列表（行号从1开始，索引为0-based）"""
    indices = [0]  # 第1行起始索引为0
    for i, ch in enumerate(text):
        if ch == '\n':
            indices.append(i + 1)
    return indices


def convert_comments_only(source: str) -> str:
    """
    仅替换 Python 源码中注释部分的中文标点，保持代码和字符串不变。
    如果解析失败（如语法错误），则回退为整个文本替换。
    """
    try:
        tokens = tokenize.generate_tokens(io.StringIO(source).readline)
    except (IndentationError, SyntaxError, tokenize.TokenError):
        # 解析失败时全文本替换
        return convert_text(source)

    line_indices = _build_line_start_indices(source)

    def get_global_index(row, col):
        """将 tokenize 的 (row, col) 转换为全局字符索引"""
        if row - 1 < len(line_indices):
            return line_indices[row - 1] + col
        # 如果行号超出范围（极少情况），返回字符串末尾
        return len(source)

    comment_ranges = []
    for tok in tokens:
        if tok.type == tokenize.COMMENT:
            start_idx = get_global_index(tok.start[0], tok.start[1])
            end_idx = get_global_index(tok.end[0], tok.end[1])
            comment_ranges.append((start_idx, end_idx))

    if not comment_ranges:
        return source

    # 按起始索引倒序排序，便于从后向前替换，避免偏移
    comment_ranges.sort(key=lambda x: x[0], reverse=True)
    result = source
    for start, end in comment_ranges:
        converted = convert_text(source[start:end])
        result = result[:start] + converted + result[end:]

    return result


def main():
    parser = argparse.ArgumentParser(
        description='将文件中的中文标点替换为英文标点'
    )
    parser.add_argument('input', help='输入文件路径')
    parser.add_argument('-o', '--output', help='输出文件路径（默认在原文件名后加_converted）')
    parser.add_argument('-i', '--in-place', action='store_true',
                        help='直接覆盖原文件（请先备份）')
    parser.add_argument('-c', '--comment-only', action='store_true',
                        help='仅转换 Python 文件注释中的中文标点（仅适用于 .py 文件）')
    args = parser.parse_args()

    # 如果指定 --comment-only 且文件不是 .py，报错退出
    if args.comment_only and not args.input.lower().endswith('.py'):
        print('错误：--comment-only 仅支持 .py 文件。', file=sys.stderr)
        sys.exit(1)

    # 读取输入文件
    try:
        with open(args.input, 'r', encoding='utf-8') as f:
            original_text = f.read()
    except FileNotFoundError:
        print(f'错误：文件不存在 - {args.input}', file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f'读取文件失败: {e}', file=sys.stderr)
        sys.exit(1)

    # 执行转换
    if args.comment_only:
        converted_text = convert_comments_only(original_text)
    else:
        converted_text = convert_text(original_text)

    # 确定输出路径
    if args.in_place:
        output_path = args.input
    elif args.output:
        output_path = args.output
    else:
        import os
        base, ext = os.path.splitext(args.input)
        output_path = f'{base}_converted{ext}'

    # 写入结果
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(converted_text)
        print(f'转换完成，结果已保存到: {output_path}')
    except Exception as e:
        print(f'写入文件失败: {e}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()