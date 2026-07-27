---
name: write-technical-literature-review
description: Write, restructure, or revise rigorous Chinese technical literature reviews with clear argument flow, natural researcher-like prose, traceable evidence, explicit assumptions, correct formulas, method comparisons, and bounded theoretical or engineering claims. Use for survey manuscripts, related-work chapters, research reports, cluster syntheses, or major rewrites involving control, machine learning, robotics, aerospace, applied mathematics, or similarly technical literature.
---

# Write Technical Literature Review

Produce a technical review that helps a technically trained reader understand what each route represents, how it works, what it simplifies, what it loses, and where its conclusions stop. Preserve mathematical conditions and evidence boundaries while removing catalog-like narration, repeated warnings, slogans, and avoidable jargon.

## Load the relevant guidance

- Read [references/review-architecture.md](references/review-architecture.md) before restructuring a long review or defining its outline.
- Read [references/writing-standard.md](references/writing-standard.md) before drafting or rewriting prose.
- Read [references/evidence-and-formulas.md](references/evidence-and-formulas.md) when the task includes literature claims, theorems, derivations, guarantees, or citations.
- Read [references/quality-checklist.md](references/quality-checklist.md) before delivering a chapter or manuscript.

Read all four references for a full-manuscript rewrite. For a narrow edit, load only the files relevant to that edit.

## Follow the fixed reasoning spine

Organize each route, section, and major comparison around:

> 表征对象 → 数学形式 → 控制或决策接口 → 简化收益 → 误差来源 → 保证边界 → 工程后果

Adapt “表征对象” to the field when representation is not the literal topic. Do not force the labels into prose; use them as an internal completeness check.

## Execute the workflow

### 1. Audit before rewriting

Inspect the source manuscript, evidence tables, references, figures, and build scripts. Establish:

1. the manuscript’s actual central claim;
2. the intended reader and assumed background;
3. the evidence corpus and evidence grades;
4. repeated material, unsupported claims, terminology conflicts, formula defects, and broken transitions;
5. files that are authoritative sources versus generated outputs.

Do not rewrite paragraphs before completing the restructuring blueprint when the task is a major rewrite.

### 2. Produce a restructuring blueprint

Write:

- three sentences stating the central argument;
- a chapter-and-section outline with one explicit claim for every section;
- a disposition table covering merge, move, delete, append, and transition actions;
- a terminology and symbol table;
- a list of formulas, claims, citations, metadata, or figures requiring verification.

Keep this blueprint as a traceable artifact. Treat it as a gate, not as optional planning prose.

### 3. Establish evidence roles

Assign each important paper one principal role: foundation, method transition, theoretical guarantee, representative application, counterexample or boundary, or cross-route bridge. Compare papers through questions rather than narrating authors in sequence.

Separate:

- what a paper states or proves;
- what the review synthesizes across papers;
- what the review proposes as a new judgment or research direction.

Never upgrade an experiment into a theorem, a local statement into a global one, a model-class property into a deployed closed-loop guarantee, or a failed retrieval into inferred evidence.

### 4. Draft from problem to mechanism to boundary

Start each chapter with two or three sentences giving its result and reading value. Start each section with the problem it answers. Use this order for difficult material:

1. concrete problem or example;
2. intuitive meaning;
3. minimum definition;
4. mechanism or derivation;
5. control, planning, or verification interface;
6. assumptions and failure conditions;
7. comparison and transition.

Keep one problem per paragraph. Make the first sentence a usable topic sentence. Place limitations next to the result they qualify.

### 5. Use formulas as explanations

Introduce every important formula with its purpose. After it, define the terms, explain the mechanism, and state the applicable domain.

Use `$...$` for inline mathematics and `$$...$$` for display mathematics. Do not use `\(...\)` or `\[...\]`. Define symbols at first use and keep vector, matrix, operator, function-space, domain, rank, smoothness, positivity, and dimensional assumptions type-consistent.

Move nonessential algebra and proof details to an appendix. Mark uncertain formulas as pending verification instead of guessing.

### 6. Compare with tables and explanatory figures

Use a table when three or more routes must be compared. Prefer columns such as:

| 路线 | 对象 | 保留信息 | 主要简化 | 接口 | 关键假设 | 典型失效 |
|---|---|---|---|---|---|---|

Use diagrams only when they clarify history, mathematical objects, information flow, guarantee transfer, or system architecture. Captions must state the objects, arrow meanings, supported conclusion, and non-inference boundary.

### 7. Validate and rebuild

Run:

```bash
python scripts/lint_review.py <chapter-or-manuscript.md> [...]
```

Treat errors as blockers. Review warnings rather than suppressing them mechanically. Also run project-specific link, citation, figure, corpus, and build checks. Rebuild generated manuscripts from their chapter sources; do not hand-edit generated outputs.

## Preserve user and project conventions

Honor the project’s citation form, wiki-link format, language, terminology, symbol table, corpus boundary, and output layout. Do not add literature, alter databases, download papers, or change external systems unless the user authorizes those actions.

When evidence is incomplete, keep the gap visible in a pending-verification register.
