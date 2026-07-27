#!/usr/bin/env python3
"""Lint Markdown technical reviews for common prose and math defects."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEPRECATED = (
    "语义契约",
    "误差账本",
    "选择一个可控制的世界",
    "思想汇流",
    "范式断裂",
    "知识版图",
    "深层语法",
    "证书生态",
    "方法论谱系",
)
WARNING_PHRASES = ("不等于", "不能推出", "并不意味着", "仍需注意")
SUSPICIOUS_LATEX = ("qquad", "ldots", "Delta_", "omega)")


def cjk_count(text: str) -> int:
    return len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]", text))


def strip_fenced_code(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.S)


def lint(path: Path, max_paragraph_cjk: int) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    text = path.read_text(encoding="utf-8")
    prose = strip_fenced_code(text)

    for delimiter in (r"\(", r"\)", r"\[", r"\]"):
        if delimiter in prose:
            errors.append(f"{path}: contains forbidden math delimiter {delimiter!r}")

    in_display = False
    for line_number, line in enumerate(prose.splitlines(), start=1):
        if line.strip() == "$$":
            in_display = not in_display
            continue
        if not in_display:
            inline = re.findall(r"(?<!\\)\$(?!\$)", line)
            if len(inline) % 2:
                errors.append(f"{path}:{line_number}: unpaired inline dollar delimiter")
    if in_display:
        errors.append(f"{path}: unclosed $$ display block")

    for token in SUSPICIOUS_LATEX:
        if re.search(rf"(?<!\\){re.escape(token)}", prose):
            errors.append(f"{path}: suspicious LaTeX token {token!r}")

    for term in DEPRECATED:
        count = prose.count(term)
        if count:
            warnings.append(f"{path}: slogan or deprecated term {term!r} appears {count} time(s)")

    warning_count = sum(prose.count(term) for term in WARNING_PHRASES)
    if warning_count > 20:
        warnings.append(f"{path}: repetitive warning phrases appear {warning_count} times")

    blocks = re.split(r"\n\s*\n", prose)
    for index, block in enumerate(blocks, start=1):
        compact = re.sub(r"\s+", "", block)
        if not compact or block.lstrip().startswith(("#", "|", "!", "$$", "-", ">")):
            continue
        length = cjk_count(compact)
        if length > max_paragraph_cjk:
            warnings.append(
                f"{path}: paragraph {index} has {length} CJK characters "
                f"(limit {max_paragraph_cjk})"
            )

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--max-paragraph-cjk", type=int, default=420)
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []
    for path in args.paths:
        if not path.is_file():
            errors.append(f"{path}: file not found")
            continue
        current_errors, current_warnings = lint(path, args.max_paragraph_cjk)
        errors.extend(current_errors)
        warnings.extend(current_warnings)

    for item in errors:
        print(f"ERROR: {item}")
    for item in warnings:
        print(f"WARNING: {item}")
    print(f"checked={len(args.paths)} errors={len(errors)} warnings={len(warnings)}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
