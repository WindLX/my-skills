---
name: pi-deepseek-book-translation
description: Translate Markdown books into same-directory Chinese `.zh-CN.md` files with the local `pi` CLI and DeepSeek Flash, preserving formulas, images, code, numbering, and structure. Use when the user asks to translate a Markdown book or a collection of textbook sections with checkpointed batching, independent model review, title-hierarchy repair, or Obsidian-compatible math delimiters.
---

# Pi DeepSeek Book Translation

Use the bundled `scripts/translate_book.py` for repeatable Markdown book translation. The workflow is deliberately conservative: source files are read only, translations are written atomically beside them, and intermediate requests, drafts, review reports, hashes, and failure state stay outside the book directory.

## Quick start

1. Inspect the source tree and identify the root containing the original `.md` files. Do not translate existing `.zh-CN.md` files.
2. Check that the local executable exists:

   ```bash
   test -x /home/windlx/.local/bin/pi
   ```

3. Run a pilot on explicitly chosen files. `--files` paths are relative to `--root`:

   ```bash
   python /home/windlx/.codex/skills/pi-deepseek-book-translation/scripts/translate_book.py \
     --root "/path/to/book" \
     --files "A Brief Introduction/A Brief Introduction.md" "Chapter 1/Chapter 1.md" \
     --cache-dir "/home/USER/.cache/pi-book-translation" \
     --workers 4
   ```

4. Inspect the pilot manually. Then process the remaining files with the same cache directory. Re-run without `--force` after failures; valid batches are reused. Use `--force` only when the source, prompts, model, or desired output has materially changed.

The default model is `deepseek-v4-flash`, invoked through `pi --no-session --no-extensions --tools read,grep,find,ls --provider deepseek --model deepseek-v4-flash --thinking ... --print`. Override `--pi`, `--provider`, or `--model` only when the user explicitly chooses another local setup.

If the source book already contains a meaningful mixed Markdown heading hierarchy, the script preserves those levels. If OCR flattened the entire book to H1, it applies the semantic convention below.

## Workflow and invariants

The script performs the following sequence for each source file:

1. Build a structural index and SHA-256 hash from the source.
2. Split at source H1 section boundaries and paragraph boundaries, targeting 9,000 characters per batch.
3. Protect fenced code, display math (`$$...$$` and `\[...\]`), image references, and headings with placeholders. Inline math is left visible so Chinese prose can be translated naturally; it is checked structurally rather than mechanically rewritten.
4. Ask DeepSeek Flash for a Chinese Markdown translation only. Require complete prose, stable terminology, unchanged equations and attachments, and bilingual terms on first use.
5. Check protected placeholders and heading count. If the model directly renders a heading instead of retaining its heading token, accept it only when count and order are exact, then rebuild levels deterministically.
6. Ask a second DeepSeek Flash pass for a JSON review report. A `fix` report triggers a separate full-output repair pass; reviewer prose must never enter the final file.
7. Restore protected content, normalize headings, convert legacy delimiters outside code fences (`\(...\)` → `$...$`, `\[...\]` → `$$...$$`), validate Markdown, and atomically replace the target.

Never overwrite the English source. Never place cache, prompts, reviewer JSON, or temporary files in the book tree. The target naming convention is `source.md` → `source.zh-CN.md`; change it with `--suffix` only when necessary.

## Required checks after a run

Run a final audit before claiming completion:

- source count equals translation count;
- every source heading has one translated heading;
- no unclosed code fence or `$$` block;
- no `\(`, `\)`, `\[`, or `\]` remain outside code fences;
- image and relative attachment references have the same count as the source;
- no control characters, placeholder tokens, reviewer text, or model explanations remain;
- the first heading is a file title and section/problem levels are plausible.

If a heading is flattened or duplicated, fix the hierarchy in the script's normalization logic or rerun the affected file; do not hand-edit dozens of generated headings without recording the rule. If a batch loses a token, do not accept it—retry or lower `--max-batch-chars`.

## Loading detailed guidance

Read [references/workflow.md](references/workflow.md) when deciding batch size, resuming failures, handling OCR, reviewing math, or adapting the workflow to a new Markdown corpus. Read the script only when changing behavior or diagnosing a structural failure; normal use should execute it directly.
