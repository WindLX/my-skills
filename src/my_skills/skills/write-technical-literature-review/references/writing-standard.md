# Writing Standard

## Contents

1. Reader model and tone
2. Paragraph construction
3. Terminology
4. Literature synthesis
5. Comparisons and figures
6. Examples

## Reader model and tone

Write for a reader who knows the field’s basic mathematics and machine learning but may not know every specialist theory. Make the review understandable without becoming popular science.

Use clear, restrained, direct prose with explicit judgment. Preserve assumptions, error sources, and guarantee boundaries. Prefer active sentences and common Chinese technical terms. Give the English name or abbreviation at first use when needed.

Avoid literary or promotional phrases such as:

- 重构认知
- 思想汇流
- 范式断裂
- 知识版图
- 深层语法
- 控制世界
- 证书生态
- 方法论谱系

Replace self-created metaphors with concrete terms:

- 语义契约 → 表征必须满足的语义条件
- 误差账本 → 逐项列出的误差来源
- 拉回真实系统 → 将结论转换回原系统
- 困难转移 → 简化后仍需解决的问题
- 控制器消费误差 → 将误差界用于控制器设计

Reserve “拉回” for a genuine geometric pullback.

## Paragraph construction

Make one paragraph answer one question. Ensure the first sentence states the paragraph’s point. A reader should recover the argument by reading only paragraph openings.

Use this cognitive order:

1. state the current problem;
2. explain why the natural baseline is insufficient;
3. state which mathematical object the method changes;
4. explain why the change helps;
5. state its assumptions;
6. state where it fails;
7. connect it to adjacent routes.

Keep ordinary Chinese paragraphs near 120–250 characters when practical. Split sentences longer than roughly 80 Chinese characters or containing several nested clauses. Use specific nouns instead of “这一点”“上述对象” or “该接口” when the antecedent is not immediate.

Place a qualification next to its claim. Do not announce a result and reveal its locality, rank condition, or uncertainty several paragraphs later.

Explain a recurring warning fully once. Later, refer to the exact previously defined condition rather than repeating “不等于”“不能推出” or “仍需注意.”

## Terminology

At first use, provide:

1. the Chinese term;
2. the English name or abbreviation if needed;
3. a nonmathematical explanation;
4. a minimal mathematical definition or example.

Afterward, use one stable name. Do not alternate among “潜状态”“latent state”“表示”“编码变量” unless the distinctions matter.

Use direct headings:

- Koopman方法：用observable换取线性演化
- 反馈线性化为什么需要检查零动态
- 潜空间稳定结论为什么不能直接使用

Avoid essay-like headings that conceal the section’s technical content.

Use “本质上” sparingly. If used, immediately state the concrete mathematical meaning. Avoid repetitive “不是……而是……” constructions.

## Literature synthesis

Start with a problem, not an author list. Give each important paper one principal role:

- foundational definition;
- method transition;
- theoretical guarantee;
- representative application;
- counterexample or boundary;
- cross-route bridge.

For a focal paper, explain:

1. the problem it addresses;
2. the object or structure it introduces;
3. the result it obtains;
4. the assumptions required;
5. what the result does not establish.

Use distinct language:

- “作者证明/报告……” for source facts;
- “这些工作共同表明……” for review synthesis;
- “本文建议/主张……” for the review’s proposal.

Keep in-text references short. Put full titles, metadata, corpus identifiers, and evidence grades in reference or traceability artifacts unless the project explicitly requires inline identifiers.

## Comparisons and figures

When comparing three or more methods, use a table rather than a dense sequence of prose. Use checkable descriptions:

- good: 保留辛形式、能量函数或端口功率平衡
- weak: 保留几何本质

A comparison table should normally include:

| 路线 | 对象 | 保留信息 | 简化 | 接口 | 假设 | 失效方式 |
|---|---|---|---|---|---|---|

Use exact SVG, Mermaid, or conventional plots for formulas, arrows, timelines, guarantee stacks, and data flows. Use generated concept art only for spatial intuition, never as evidence.

Every caption must say:

1. what the objects are;
2. what arrows, colors, or variables mean;
3. what conclusion the figure supports;
4. what it cannot establish.

## Examples

Use a small recurring set of examples. Each reuse must answer a different technical question. Connect the example to prediction, input choice, constraints, stability, safety, or verification rather than showing an isolated identity.
