# Workflow reference

## Source inventory

Treat the directory passed to `--root` as a book, not as a single file. Before translation, enumerate original Markdown files, exclude the configured output suffix, and record:

- relative path and UTF-8 readability;
- source SHA-256;
- heading text and line numbers;
- display-math, image, and fenced-code counts;
- suspicious OCR/control characters.

The script derives a batch hash from the exact batch text. A changed source batch therefore receives a new cache key instead of silently reusing an old translation.

## Batching

Use H1 boundaries as section boundaries because OCR-to-Markdown conversions often flatten every heading to `#`. Split oversized sections only at paragraph boundaries. Keep batches around 6,000–12,000 characters; 9,000 is the bundled default. Reduce the size when the model loses placeholders, skips a proof, or returns incomplete Markdown. Increase workers only after a small pilot succeeds; concurrency increases throughput but can make provider rate limits and transient failures more likely.

Do not split inside a display formula, fenced code block, image block, theorem statement, or proof paragraph. If the source contains an exceptionally large single paragraph, report it for manual handling rather than cutting through its mathematics.

## Protected content

Protect content that must be byte-for-byte restored:

- fenced code blocks;
- `$$...$$` and legacy `\[...\]` display blocks;
- Markdown/Obsidian image references;
- Markdown headings.

Inline `$...$` is intentionally visible to the translator because protecting every inline expression can cause a language model to drop many short tokens. The reviewer must still check variables, subscripts, superscripts, quantifiers, signs, and ranges. If inline formulas are especially fragile, extend `protect()` with an inline-math mode and test it on a pilot before processing the book.

Use distinct placeholder namespaces and verify every non-heading placeholder before accepting a draft. A missing placeholder is a failed batch, not an invitation to guess the formula. Preserve uncertain OCR as `[OCR待核]`; only repair an OCR error when surrounding mathematics makes the intended text unambiguous.

## Heading repair

The model is asked to translate headings, but the final hierarchy is deterministic. When the source already has mixed heading levels, preserve those source levels. When OCR flattened the entire source to H1, use the normal convention:

```text
# file title
## chapter or §-section
### numbered subsection or Problems/Exercises
#### theorem/example/lemma/proof/problem item
```

Use source numbering and context to distinguish `A.1 Topological Spaces` (a subsection) from `A.1. Set theory` under `Problems` (a problem item). Treat `§24` as a chapter-level section. Remove duplicated prefixes such as `## ### title`. OCR can corrupt a section number; use the translated number only as a narrowly scoped repair signal, never as permission to invent a missing heading.

After reassembly, compare heading counts and inspect the first 20 headings of each long file. A model-generated heading count that differs from the source must be retried or rejected.

## Translation and review prompts

The translation pass must return only the translated Markdown, with no outer code fence, summary, or process commentary. Require:

- complete prose, theorem hypotheses, proof steps, examples, exercises, and captions;
- unchanged math and code placeholders;
- stable terminology, with `中文（English）` on first occurrence;
- explicit distinctions such as pushforward/推前 and pullback/拉回.

The review pass should return only JSON with `status: pass|fix` and an issue list. Feed a `fix` report to a repair pass that returns a complete Markdown file, never a patch or review narrative. Validate placeholders again after repair. If a reviewer emits prose or malformed JSON, retry at lower thinking; do not append its output to the translation.

## Cache and resumption

Use a cache directory outside the book, for example:

```text
<cache>/requests/   model inputs and review/repair inputs
<cache>/batches/    hash-keyed drafts, final batches, and review JSON
```

The script writes a batch final only after translation, review, restoration, and validation succeed. A failed batch does not replace a previous valid final. Re-run with the same arguments and cache to resume. Use `--force` to invalidate valid batches after changing prompts, delimiter policy, heading rules, or model.

## Delimiter and Markdown audit

Normalize old LaTeX delimiters only outside fenced code. The final file must use `$...$` for inline math and `$$...$$` for display math. Check paired fences and display delimiters, legacy delimiter absence, image-reference counts, control characters, and placeholder absence. Keep code fences untouched even if they contain literal `\(` or `\[` examples.

## Common failure modes

| Symptom | Action |
| --- | --- |
| Missing heading token | Retry the batch; if repeated, lower `--max-batch-chars` or inspect the source boundary. |
| Extra Markdown headings | Reject unless the number and order match the source; let deterministic normalization repair only levels. |
| Review report copied into output | Remove the contaminated batch from cache or force that file; add a preamble/process-text scan. |
| Legacy `\(` or `\[` remains | Run the final normalizer; if it is inside code, leave it unchanged and document that exception. |
| Formula appears altered | Compare the source and protected display blocks; never reconstruct an uncertain expression from memory. |
| Provider timeout/rate limit | Resume with fewer workers, keep the cache, and retry. |
| Output overwrites source | Stop immediately; the target must be `stem + suffix` and writes must be atomic. |

Do not claim a complete translation until every source file has a target and the final audit is clean.
