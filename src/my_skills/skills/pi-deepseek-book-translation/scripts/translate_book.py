from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path


BOOK_ROOT = Path.cwd()
CACHE_ROOT = Path.home() / ".cache" / "pi-deepseek-book-translation"
REQUEST_ROOT = CACHE_ROOT / "requests"
BATCH_ROOT = CACHE_ROOT / "batches"
MAX_BATCH_CHARS = 9000
PI = os.environ.get("PI_BIN", "/home/windlx/.local/bin/pi")
PROVIDER = "deepseek"
MODEL = "deepseek-v4-flash"
OUTPUT_SUFFIX = ".zh-CN.md"
PRESERVE_SOURCE_LEVELS = False


TRANSLATION_PROMPT = r"""你是数学教材的专业译者。请把输入的英文 Markdown 翻译为准确、正式、自然的简体中文。

严格要求：
1. 只输出翻译后的 Markdown，不要解释翻译过程，不要添加摘要、学习笔记或评论。
2. 完整翻译所有自然语言，包括标题、定义、定理、证明、例子、注释、习题和图注。
3. 保持原有标题层级、编号、段落顺序、列表、引用块、代码块和图片引用。
   原始 OCR 可能把所有标题错误地解析为一级标题。请根据标题编号和正文语义重建层级：文件标题为 `#`，章节标题（如 `1 ...`）为 `##`，小节标题（如 `1.1 ...`）为 `###`，例子、定理、命题、证明和习题条目通常为 `####`；`Problems/Exercises` 作为所在小节下的 `###`。不要机械保留原始的 `#` 层级。
4. `__MATH_*__`、`__CODE_*__`、`__IMAGE_*__` 以及 `__HEADING_*__` / `__END_HEADING_*__` 是受保护占位符，必须原样保留，不能翻译、删除或重新编号。
   对于标题占位符，请翻译两个占位符之间的标题文字；占位符本身保持不变。
5. 不改写数学公式、变量、上下标、积分范围、量词或定理编号。
6. 术语第一次出现时采用“中文（English）”形式；随后使用统一中文术语。
7. 若原文有明显 OCR 错误且能够由上下文确定，做最小修复；无法确定时保留原文并标注 `[OCR待核]`。
8. 不把向量坐标变换称为 pullback；pullback 译为“拉回”，pushforward 译为“推前”。

推荐术语：manifold=流形，chart=坐标图，tangent vector=切向量，tangent space=切空间，cotangent vector=余切向量，differential=微分/切映射（按上下文），pushforward=推前，pullback=拉回，Lie group=李群，Lie algebra=李代数，differential form=微分形式，de Rham cohomology=德拉姆上同调。

输出必须从输入的第一个 Markdown 元素开始，禁止使用包裹整篇输出的代码围栏。
"""


RE_H1 = re.compile(r"^#\s+", re.MULTILINE)
RE_FENCE = re.compile(r"(?ms)^```[^\n]*\n.*?^```\s*$")
RE_DISPLAY = re.compile(r"(?ms)\$\$.*?\$\$|\\\[.*?\\\]")
RE_INLINE = re.compile(r"(?<!\$)\$(?!\$)(?:\\.|[^$\n])+(?<!\$)\$(?!\$)|\\\(.*?\\\)")
RE_IMAGE = re.compile(r"(?m)^\s*!\[(?:[^\]]*)\]\([^\n]+\)\s*$|^\s*!\[\[[^\n]+\]\]\s*$")


@dataclass(frozen=True)
class Batch:
    index: int
    start_line: int
    end_line: int
    text: str


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def protect(text: str, first_batch: bool) -> tuple[str, dict[str, str], dict[str, int]]:
    replacements: dict[str, str] = {}
    heading_levels: dict[str, int] = {}
    counters = {"MATH": 0, "CODE": 0, "IMAGE": 0}

    def replace(kind: str, value: str) -> str:
        n = counters[kind]
        counters[kind] += 1
        token = f"__{kind}_{n:04d}__"
        replacements[token] = value
        return token

    protected = RE_FENCE.sub(lambda m: replace("CODE", m.group(0)), text)

    heading_counter = 0

    def protect_heading(match: re.Match[str]) -> str:
        nonlocal heading_counter
        token = f"__HEADING_{heading_counter:04d}__"
        end_token = f"__END_HEADING_{heading_counter:04d}__"
        title = match.group(2)
        level = (
            len(match.group(1))
            if PRESERVE_SOURCE_LEVELS
            else classify_heading(title, first_batch and heading_counter == 0)
        )
        heading_levels[token] = level
        heading_counter += 1
        return f"{token} {title} {end_token}"

    protected = re.sub(r"^(#{1,6})\s+(.*)$", protect_heading, protected, flags=re.MULTILINE)
    protected = RE_DISPLAY.sub(lambda m: replace("MATH", m.group(0)), protected)
    protected = RE_IMAGE.sub(lambda m: replace("IMAGE", m.group(0)), protected)
    return protected, replacements, heading_levels


def restore(text: str, replacements: dict[str, str]) -> str:
    missing = [token for token in replacements if token not in text]
    if missing:
        raise ValueError(f"protected placeholders missing: {missing[:8]}")
    for token, original in replacements.items():
        text = text.replace(token, original)
    return text


def restore_headings(text: str, heading_levels: dict[str, int]) -> str:
    for token, level in heading_levels.items():
        index = token.removeprefix("__HEADING_").removesuffix("__")
        end_token = f"__END_HEADING_{index}__"
        pattern = re.compile(re.escape(token) + r"\s*(.*?)\s*" + re.escape(end_token))
        matches = list(pattern.finditer(text))
        if len(matches) != 1:
            raise ValueError(f"heading placeholder {token} count={len(matches)}")
        content = matches[0].group(1).strip()
        # Models occasionally retain an extra Markdown prefix inside the protected span.
        content = re.sub(r"^#{1,6}\s+", "", content)
        if not PRESERVE_SOURCE_LEVELS:
            level = infer_rendered_heading_level(content, level, level == 1)
        text = text[: matches[0].start()] + ("#" * level) + " " + content + text[matches[0].end() :]
    return text


def mask_translated_headings(text: str, heading_levels: dict[str, int]) -> str:
    lines = text.splitlines(keepends=True)
    in_fence = False
    heading_indices: list[int] = []
    for index, line in enumerate(lines):
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence and re.match(r"^#{1,6}\s+", line):
            heading_indices.append(index)
    tokens = list(heading_levels)
    if len(heading_indices) != len(tokens):
        raise ValueError("cannot mask translated headings: heading count changed")
    for index, token in zip(heading_indices, tokens):
        content = re.sub(r"^#{1,6}\s+", "", lines[index]).rstrip("\n")
        n = token.removeprefix("__HEADING_").removesuffix("__")
        lines[index] = f"{token} {content} __END_HEADING_{n}__\n"
    return "".join(lines)


def hide_source_headings(text: str, heading_levels: dict[str, int]) -> str:
    """Keep source prose available without duplicating English heading text."""
    for order, token in enumerate(heading_levels):
        n = token.removeprefix("__HEADING_").removesuffix("__")
        end_token = f"__END_HEADING_{n}__"
        pattern = re.compile(
            r"^\s*" + re.escape(token) + r".*?" + re.escape(end_token) + r"\s*$",
            re.MULTILINE,
        )
        text = pattern.sub(f"__SOURCE_HEADING_{order:04d}__", text, count=1)
    return text


def clean_model_output(output: str) -> str:
    output = output.strip()
    if output.startswith("```markdown") and output.endswith("```"):
        output = output[len("```markdown") : -3].strip("\n")
    elif output.startswith("```") and output.endswith("```"):
        output = output[3:-3].strip("\n")
    return output


def classify_heading(raw: str, is_file_title: bool) -> int:
    """Infer a stable hierarchy from OCR heading text and numbering."""
    if is_file_title:
        return 1
    h = raw.strip()
    if re.match(r"^(?:Chapter|Appendix)\b", h, re.IGNORECASE):
        return 1
    # A numbered book section (for example ``§24``) is a chapter-level
    # heading beneath the file title.  The file-title case is handled above.
    if re.match(r"^§", h):
        return 2
    if re.match(r"^\d+\s+", h) and not re.match(r"^\d+\.\d+", h):
        return 2
    if re.match(r"^[A-E]\.\d+\s+", h):
        return 3
    if re.match(r"^\d+\.\d+\s+", h):
        return 3
    if re.match(r"^(?:Problems?|Exercises?|习题|练习)$", h, re.IGNORECASE):
        return 3
    if re.match(
        r"^(?:Example|Examples|Theorem|Proposition|Lemma|Corollary|Remark|Definition|Proof|例|定理|命题|引理|推论|注|定义|证明)\b",
        h,
        re.IGNORECASE,
    ):
        return 4
    if re.match(r"^(?:\d+\.\d+\.|[A-E]\.\d+\.)", h):
        return 4
    return 3


def infer_rendered_heading_level(content: str, fallback: int, is_file_title: bool = False) -> int:
    """Use repaired numbering in the translated title while retaining fallback for OCR labels."""
    h = content.strip()
    if is_file_title:
        return 1
    recognizable = (
        re.match(r"^§", h) is not None
        or re.match(r"^\d+\s+", h) is not None
        or re.match(r"^[A-E]\.\d+(?:\.|\s+)", h) is not None
        or re.match(r"^\d+\.\d+(?:\.|\s)", h) is not None
        or re.match(r"^(?:Problems?|Exercises?|习题|练习|例|示例|定理|命题|引理|推论|注|定义|证明|Example|Examples|Theorem|Proposition|Lemma|Corollary|Remark|Definition|Proof)\b", h, re.IGNORECASE) is not None
    )
    if re.match(r"^[A-E]\.\d+\s+", h) and fallback >= 4:
        # Exercise labels such as ``A.1.`` are sometimes rendered without
        # their final period by the translator; retain the source-level
        # distinction between a subsection (###) and a problem (####).
        return fallback
    return classify_heading(h, False) if recognizable else fallback


def normalize_heading_levels(source: str, translated: str, first_batch: bool) -> str:
    source_headings = [
        (len(m.group(1)), m.group(2))
        for m in re.finditer(r"^(#{1,6})\s+(.*)$", source, re.MULTILINE)
    ]
    translated_lines = translated.splitlines()
    translated_headings: list[int] = []
    in_fence = False
    for index, line in enumerate(translated_lines):
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence and re.match(r"^#{1,6}\s+", line):
            translated_headings.append(index)
    if len(source_headings) != len(translated_headings):
        raise ValueError(
            f"heading count changed: source={len(source_headings)} translated={len(translated_headings)}"
        )
    for order, line_index in enumerate(translated_headings):
        source_level, source_title = source_headings[order]
        level = (
            source_level
            if PRESERVE_SOURCE_LEVELS
            else classify_heading(source_title, first_batch and order == 0)
        )
        translated_lines[line_index] = re.sub(r"^#{1,6}", "#" * level, translated_lines[line_index], count=1)
    return "\n".join(translated_lines) + ("\n" if translated.endswith("\n") else "")


def heading_manifest(source: str) -> str:
    tokens = re.findall(r"(__HEADING_\d{4}__)\s+.*?\s+(__END_HEADING_\d{4}__)", source)
    lines = ["\n标题占位符清单（必须全部保留，顺序不得改变）："]
    lines.extend(f"{i}. {start} ... {end}" for i, (start, end) in enumerate(tokens, 1))
    lines.append(f"必须输出恰好 {len(tokens)} 个标题占位符对。请把每对占位符之间的英文标题翻译成中文。")
    return "\n".join(lines)


def heading_count(text: str) -> int:
    in_fence = False
    count = 0
    for line in text.splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
        elif not in_fence and re.match(r"^#{1,6}\s+", line):
            count += 1
    return count


def normalize_rendered_headings(text: str, source: str | None = None) -> str:
    lines = text.splitlines(keepends=True)
    in_fence = False
    first_heading = True
    source_headings = (
        [
            (len(m.group(1)), m.group(2))
            for m in re.finditer(r"^(#{1,6})\s+(.*)$", source, re.MULTILINE)
        ]
        if source is not None
        else []
    )
    output_heading_order = 0
    problem_mode = False
    for index, line in enumerate(lines):
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        match = re.match(r"^(#{1,6})\s+(.*?)(\n)?$", line)
        if not in_fence and match:
            # Some model responses retain a second Markdown prefix inside the
            # protected title span (for example ``## ### 15.1 ...``). Remove
            # that redundant prefix before inferring the semantic level.
            content = re.sub(r"^#{1,6}\s+", "", match.group(2))
            if output_heading_order < len(source_headings):
                source_level, source_heading = source_headings[output_heading_order]
                level = (
                    source_level
                    if PRESERVE_SOURCE_LEVELS
                    else classify_heading(source_heading, first_heading)
                )
                if PRESERVE_SOURCE_LEVELS:
                    problem_mode = False
                if problem_mode and re.match(r"^(?:\d+\.\d+|[A-E]\.\d+)", content):
                    level = 4
                if re.match(r"^(?:Problems?|Exercises?|问题|习题|练习)\b", content, re.IGNORECASE):
                    level = 3
                if problem_mode and (
                    content.startswith("§")
                    or (level <= 2 and not re.match(r"^(?:\d+\.\d+|[A-E]\.\d+)", content))
                ):
                    problem_mode = False
                if re.match(r"^(?:Problems?|Exercises?|问题|习题|练习)\b", content, re.IGNORECASE):
                    problem_mode = True
            else:
                level = infer_rendered_heading_level(content, len(match.group(1)), first_heading)
            suffix = match.group(3) or ""
            lines[index] = "#" * level + " " + content + suffix
            first_heading = False
            output_heading_order += 1
    return "".join(lines)


def assert_heading_count(text: str, expected: int) -> None:
    actual = heading_count(text)
    if actual != expected:
        raise ValueError(f"heading count changed: expected={expected} actual={actual}")


def assert_inline_math_count(text: str, expected: int) -> None:
    actual = len(RE_INLINE.findall(text))
    if actual != expected:
        raise ValueError(f"inline math count changed: expected={expected} actual={actual}")


def make_batches(text: str) -> list[Batch]:
    lines = text.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.startswith("# ")]
    if not starts:
        starts = [0]
    starts = sorted(set([0, *starts]))
    sections: list[tuple[int, int, str]] = []
    for pos, start in enumerate(starts):
        end = starts[pos + 1] if pos + 1 < len(starts) else len(lines)
        sections.append((start, end, "".join(lines[start:end])))

    batches: list[Batch] = []
    current: list[str] = []
    current_start = 0
    current_len = 0
    for start, end, section in sections:
        if current and current_len + len(section) > MAX_BATCH_CHARS:
            batches.append(Batch(len(batches), current_start + 1, start, "".join(current)))
            current = []
            current_len = 0
        if not current:
            current_start = start
        if len(section) <= MAX_BATCH_CHARS:
            current.append(section)
            current_len += len(section)
            continue
        # A single very large section is split only at paragraph boundaries.
        paragraphs = re.split(r"(?=\n\n)", section)
        part: list[str] = []
        part_len = 0
        part_start = current_start if not current else start
        for paragraph in paragraphs:
            if part and part_len + len(paragraph) > MAX_BATCH_CHARS:
                batches.append(Batch(len(batches), part_start + 1, start, "".join(part)))
                part = []
                part_len = 0
                part_start = start
            part.append(paragraph)
            part_len += len(paragraph)
        if part:
            current = part
            current_len = part_len
            current_start = part_start
    if current:
        batches.append(Batch(len(batches), current_start + 1, len(lines), "".join(current)))
    return batches


def run_pi(prompt: str, source_path: Path, thinking: str) -> str:
    command = [
        PI,
        "--no-session",
        "--no-extensions",
        "--tools",
        "read,grep,find,ls",
        "--provider",
        PROVIDER,
        "--model",
        MODEL,
        "--thinking",
        thinking,
        "--print",
        f"@{source_path}",
        prompt,
    ]
    completed = subprocess.run(command, check=False, capture_output=True, text=True, timeout=600)
    if completed.returncode != 0:
        raise RuntimeError(f"pi failed ({completed.returncode}): {completed.stderr[-1000:]}")
    output = completed.stdout.strip()
    if not output:
        raise RuntimeError("pi returned empty output")
    return clean_model_output(output)


def parse_review_report(output: str) -> dict[str, object]:
    cleaned = output.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("reviewer did not return a JSON object")
    report = json.loads(cleaned[start : end + 1])
    if not isinstance(report, dict) or str(report.get("status", "")).lower() not in {"pass", "fix"}:
        raise ValueError("reviewer JSON status must be pass or fix")
    report["status"] = str(report["status"]).lower()
    return report


def validate_markdown(text: str, reject_legacy_delimiters: bool = False) -> None:
    if any(ord(c) < 32 and c not in "\n\r\t" for c in text):
        raise ValueError("control character in generated markdown")
    if text.count("```") % 2:
        raise ValueError("unbalanced fenced code blocks")
    if text.count("$$") % 2:
        raise ValueError("unbalanced display math delimiters")
    if text.count("\\[") != text.count("\\]"):
        raise ValueError("unbalanced \\[...\\] delimiters")
    if reject_legacy_delimiters:
        chunks = re.split(r"(```.*?```)", text, flags=re.DOTALL)
        body = "".join(chunks[0::2])
        if any(delimiter in body for delimiter in ("\\(", "\\)", "\\[", "\\]")):
            raise ValueError("legacy LaTeX delimiters remain outside fenced code")


def normalize_math_delimiters(text: str) -> str:
    """Use Obsidian-friendly `$...$` and `$$...$$` outside code fences."""
    chunks = re.split(r"(```.*?```)", text, flags=re.DOTALL)
    for index in range(0, len(chunks), 2):
        chunk = chunks[index]
        chunk = re.sub(
            r"\\\[(.*?)\\\]",
            lambda match: "$$\n" + match.group(1).strip("\n") + "\n$$",
            chunk,
            flags=re.DOTALL,
        )
        chunk = re.sub(r"\\\((.*?)\\\)", lambda match: "$" + match.group(1) + "$", chunk, flags=re.DOTALL)
        chunks[index] = chunk
    return "".join(chunks)


def process_batch(source_rel: str, batch: Batch, force: bool) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", source_rel)
    batch_dir = BATCH_ROOT / safe
    batch_dir.mkdir(parents=True, exist_ok=True)
    protected, replacements, heading_levels = protect(batch.text, batch.index == 0)
    inline_math_count = len(RE_INLINE.findall(batch.text))
    batch_hash = sha256(batch.text)
    draft_path = batch_dir / f"{batch.index:04d}-{batch_hash[:12]}.draft.md"
    final_path = batch_dir / f"{batch.index:04d}-{batch_hash[:12]}.final.md"
    meta_path = batch_dir / f"{batch.index:04d}-{batch_hash[:12]}.json"
    if final_path.exists() and meta_path.exists() and not force:
        return final_path

    source_for_model = REQUEST_ROOT / f"{safe}-{batch.index:04d}.source.md"
    source_for_model.parent.mkdir(parents=True, exist_ok=True)
    source_for_model.write_text(protected, encoding="utf-8")
    heading_rules = heading_manifest(protected)
    heading_tokens = set(heading_levels)
    non_heading_replacements = {
        token: original for token, original in replacements.items() if token not in heading_tokens
    }
    draft = ""
    draft_error: Exception | None = None
    for attempt in range(3):
        try:
            retry_note = "" if attempt == 0 else "\n上一次输出标题数量不正确。请重新完整输出，严格按标题清单保留所有标题。\n"
            draft = run_pi(TRANSLATION_PROMPT + heading_rules + retry_note, source_for_model, "low")
            if any(token not in draft for token in non_heading_replacements):
                raise ValueError("translator lost protected placeholder")
            if all(token in draft for token in heading_tokens):
                draft = restore_headings(draft, heading_levels)
            elif heading_count(draft) == len(heading_levels):
                # DeepSeek may occasionally render the protected headings directly.
                # Their count and order are still checked against the source before
                # accepting them, and the levels are reconstructed deterministically.
                draft = normalize_heading_levels(batch.text, draft, batch.index == 0)
            else:
                raise ValueError(
                    f"heading placeholders missing and rendered heading count={heading_count(draft)}"
                )
            assert_heading_count(draft, len(heading_levels))
            validate_markdown(draft)
            break
        except (ValueError, RuntimeError) as exc:
            draft_error = exc
            draft = ""
    if not draft:
        # A previous resumable run may already contain a structurally valid Chinese draft.
        # Reusing it is safer than accepting a new model response that lost equations.
        if draft_path.exists():
            cached = draft_path.read_text(encoding="utf-8")
            if all(token in cached for token in non_heading_replacements) and heading_count(cached) == len(heading_levels):
                assert_heading_count(cached, len(heading_levels))
                validate_markdown(cached)
                draft = cached
        if not draft:
            raise ValueError(f"{source_rel} batch {batch.index}: translation heading check failed: {draft_error}")
    draft_path.write_text(draft, encoding="utf-8")
    reviewed_prompt = r"""你是数学教材的精校审校员。输入中包含中文译文草稿和对应英文原文。逐段核对，不要重写正文，只返回一个 JSON 对象：

{"status":"pass","issues":[]}

或：

{"status":"fix","issues":[{"location":"...","problem":"...","suggestion":"..."}]}

检查漏译、误译、定理假设与结论、公式含义、编号、术语、OCR 修复和标题层级。`pass` 只在没有实质性问题时使用。JSON 之外不要输出任何文字。标题层级和中文标题以草稿为准，英文原文中的标题已隐藏。
"""
    review_source = REQUEST_ROOT / f"{safe}-{batch.index:04d}.review.md"
    draft_for_review = mask_translated_headings(draft, heading_levels)
    source_for_review = hide_source_headings(protected, heading_levels)
    review_source.write_text(
        "# 待校对中文草稿\n\n" + draft_for_review + "\n\n# 英文原文（仅供核对）\n\n" + source_for_review,
        encoding="utf-8",
    )
    review_report: dict[str, object] | None = None
    review_error: Exception | None = None
    for attempt in range(3):
        try:
            retry_note = "" if attempt == 0 else "\n上一次没有返回可解析的 JSON。请只返回合法 JSON。\n"
            review_report = parse_review_report(
                run_pi(
                    reviewed_prompt + heading_rules + retry_note,
                    review_source,
                    "medium" if attempt == 0 else "low",
                )
            )
            break
        except (ValueError, RuntimeError, json.JSONDecodeError) as exc:
            review_error = exc
    if review_report is None:
        raise ValueError(f"{source_rel} batch {batch.index}: reviewer report failed: {review_error}")

    reviewed = draft
    if review_report["status"] == "fix":
        repair_prompt = TRANSLATION_PROMPT + r"""

根据附带的精校报告修正中文译文。输出完整的修订版 Markdown，不要输出报告或解释。保留所有受保护占位符、标题占位符和原有段落。
"""
        repair_source = REQUEST_ROOT / f"{safe}-{batch.index:04d}.repair.md"
        repair_source.write_text(
            review_source.read_text(encoding="utf-8")
            + "\n\n# 精校报告\n\n"
            + json.dumps(review_report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        repair_error: Exception | None = None
        for attempt in range(3):
            try:
                retry_note = "" if attempt == 0 else "\n上一次修订破坏了结构或占位符，请重新完整输出。\n"
                reviewed = run_pi(
                    repair_prompt + heading_rules + retry_note,
                    repair_source,
                    "medium" if attempt == 0 else "low",
                )
                if any(token not in reviewed for token in non_heading_replacements):
                    raise ValueError("repair worker lost protected placeholder")
                if all(token in reviewed for token in heading_tokens):
                    reviewed = restore_headings(reviewed, heading_levels)
                elif heading_count(reviewed) == len(heading_levels):
                    reviewed = normalize_heading_levels(batch.text, reviewed, batch.index == 0)
                else:
                    raise ValueError(
                        f"repair heading placeholders missing and rendered heading count={heading_count(reviewed)}"
                    )
                assert_heading_count(reviewed, len(heading_levels))
                validate_markdown(reviewed)
                break
            except (ValueError, RuntimeError) as exc:
                repair_error = exc
        else:
            raise ValueError(f"{source_rel} batch {batch.index}: repair failed: {repair_error}")
    reviewed = restore(reviewed, non_heading_replacements)
    validate_markdown(reviewed)
    final_path.write_text(reviewed, encoding="utf-8")
    meta_path.write_text(
        json.dumps(
            {
                "source": source_rel,
                "batch": batch.index,
                "source_lines": [batch.start_line, batch.end_line],
                "source_hash": batch_hash,
                "status": "reviewed",
                "review_report": review_report,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return final_path


def translate_file(source: Path, force: bool, workers: int) -> Path:
    source_text = source.read_text(encoding="utf-8", errors="replace")
    rel = str(source.relative_to(BOOK_ROOT))
    batches = make_batches(source_text)
    output_parts: list[str] = []
    results: dict[int, Path] = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(process_batch, rel, batch, force) for batch in batches]
        for future in as_completed(futures):
            path = future.result()
            index = int(path.name.split("-", 1)[0])
            results[index] = path
            print(f"[{rel}] batch {index + 1}/{len(batches)} done", flush=True)
    for index in range(len(batches)):
        output_parts.append(results[index].read_text(encoding="utf-8").rstrip() + "\n")
    output = normalize_rendered_headings("\n".join(output_parts).rstrip() + "\n", source_text)
    output = normalize_math_delimiters(output)
    # Remove a known reviewer-style preamble if a cached repair batch included
    # it at the very beginning; it is not part of the source text.
    output = re.sub(r"^以下是应用精校报告后的完整修订版译文：\s*\n+", "", output)
    validate_markdown(output, reject_legacy_delimiters=True)
    target = source.with_name(source.stem + OUTPUT_SUFFIX)
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(output, encoding="utf-8")
    os.replace(tmp, target)
    print(f"WROTE {target}", flush=True)
    return target


def main() -> int:
    global BOOK_ROOT, CACHE_ROOT, REQUEST_ROOT, BATCH_ROOT, MAX_BATCH_CHARS, PI, PROVIDER, MODEL, OUTPUT_SUFFIX, PRESERVE_SOURCE_LEVELS
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True, help="book root containing source Markdown files")
    parser.add_argument("--cache-dir", type=Path, help="checkpoint directory outside the book root")
    parser.add_argument("--files", nargs="*", help="relative source files to process")
    parser.add_argument("--pilot", action="store_true", help="process the first two sorted source files")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--max-batch-chars", type=int, default=9000)
    parser.add_argument("--suffix", default=".zh-CN.md", help="suffix for generated translations")
    parser.add_argument("--pi", type=Path, default=Path(PI), help="pi executable")
    parser.add_argument("--provider", default="deepseek")
    parser.add_argument("--model", default="deepseek-v4-flash")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    BOOK_ROOT = args.root.expanduser().resolve()
    CACHE_ROOT = (args.cache_dir or (Path.home() / ".cache" / "pi-deepseek-book-translation")).expanduser().resolve()
    REQUEST_ROOT = CACHE_ROOT / "requests"
    BATCH_ROOT = CACHE_ROOT / "batches"
    MAX_BATCH_CHARS = args.max_batch_chars
    PI = str(args.pi.expanduser().resolve())
    PROVIDER = args.provider
    MODEL = args.model
    OUTPUT_SUFFIX = args.suffix
    if not BOOK_ROOT.is_dir():
        print(f"book root does not exist: {BOOK_ROOT}", file=sys.stderr)
        return 1
    if args.workers < 1 or args.max_batch_chars < 1000:
        print("workers must be >= 1 and max-batch-chars must be >= 1000", file=sys.stderr)
        return 1
    CACHE_ROOT.mkdir(parents=True, exist_ok=True)
    REQUEST_ROOT.mkdir(parents=True, exist_ok=True)
    BATCH_ROOT.mkdir(parents=True, exist_ok=True)
    sources = sorted(BOOK_ROOT.glob("**/*.md"))
    sources = [p for p in sources if not p.name.endswith(OUTPUT_SUFFIX)]
    if args.files:
        wanted = {str(Path(item)) for item in args.files}
        sources = [p for p in sources if str(p.relative_to(BOOK_ROOT)) in wanted]
    elif args.pilot:
        sources = sources[:2]
    if not sources:
        print("no source markdown files found", file=sys.stderr)
        return 1
    source_heading_levels = [
        len(match.group(1))
        for source in sources
        for match in re.finditer(
            r"^(#{1,6})\s+.*$", source.read_text(encoding="utf-8", errors="replace"), re.MULTILINE
        )
    ]
    # Preserve a meaningful mixed Markdown hierarchy. If OCR flattened the
    # entire book to H1, use the semantic reconstruction rules instead.
    PRESERVE_SOURCE_LEVELS = any(level != 1 for level in source_heading_levels)
    for source in sources:
        translate_file(source, args.force, args.workers)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
