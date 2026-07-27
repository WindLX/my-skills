# Evidence and Formula Rules

## Contents

1. Evidence hierarchy
2. Claim discipline
3. Formula presentation
4. Guarantee transfer
5. Citation and metadata audit

## Evidence hierarchy

Define evidence grades appropriate to the project. A useful pattern is:

- E1: metadata, abstract, or structured corpus comparison; use for coverage and candidate selection;
- E2: full-text reading; use for method mechanisms, assumptions, experiments, and stated limitations;
- E3: focused verification against the original theorem, derivation, or guarantee boundary.

Do not use E1 alone to support a mathematical guarantee.

Record theoretical conclusions and system evidence on separate axes.

Theoretical conclusion:

- empirical observation;
- probabilistic conclusion;
- nominal formal guarantee;
- robust formal guarantee.

System evidence:

- numerical simulation;
- Monte Carlo;
- hardware-in-the-loop;
- flight or field test;
- runtime monitoring.

A strong experiment is not a formal theorem, and a formal nominal result is not deployment evidence.

## Claim discipline

Maintain a claim traceability table where the project warrants it:

| Section | Claim | Paper | Evidence location | Claim kind | Assumptions | Uncertainty |
|---|---|---|---|---|---|---|

Differentiate literature fact, review synthesis, and review proposal.

Never:

- invent a paper, identifier, result, or missing metadata;
- infer a theorem from an abstract;
- write a local statement as global;
- write a model property as a real closed-loop guarantee;
- write simulation robustness as robust invariance;
- silently substitute a related paper when the requested source is unavailable.

Record failed retrievals, ambiguous metadata, and contradictory passages.

## Formula presentation

Introduce every important formula with one or two sentences explaining why the quantity is needed and what it measures.

After the formula:

- define each new term;
- identify input, disturbance, approximation, residual, and uncertainty terms;
- explain the control or analysis consequence;
- state the domain, smoothness, rank, definiteness, boundedness, or locality assumptions.

Use `$...$` for inline mathematics and `$$...$$` for display mathematics. Do not use `\(...\)` or `\[...\]`.

Keep mappings and types explicit. For example:

$$
E_\theta:\mathcal X\rightarrow\mathcal Z,\qquad
f_z:\mathcal Z\times\mathcal U\rightarrow T\mathcal Z.
$$

Do not mix a vector, matrix, operator, and function-space object without an explicit mapping.

Keep only derivation steps needed to understand the mechanism. Move algebraic expansions and secondary proofs to an appendix.

If a malformed token such as a missing backslash has an unambiguous correction, repair it. If the intended mathematics is uncertain, mark it for verification rather than guessing.

## Guarantee transfer

When a result is obtained in a latent, reduced, transformed, or learned model, check at least:

1. representation semantics: which original states are identified;
2. dynamic adequacy: residuals and uncertainty on the claimed domain;
3. control feasibility: input structure, constraints, controllability, and optimizer feasibility;
4. digital implementation: estimation, sampling, filtering, solver tolerance, and delay;
5. original-system correspondence: conditions converting the model-space conclusion to the physical system.

Express heterogeneous errors in a common quantity before adding them. For stability or safety analysis, convert errors into Lyapunov- or barrier-derivative units with explicit bounds. Do not write an exact additive decomposition unless it has been derived.

For certificate-based safety, separately verify:

- candidate training;
- continuous-domain certificate conditions;
- feasible control under input constraints;
- reliable online optimization;
- sampled-data and actuator implementation.

Failure of any layer limits the safety claim.

## Citation and metadata audit

For every claim containing words such as “证明”“全局”“精确”“误差界” or “安全保证,” inspect the original evidence location.

Check:

- title, author, year, DOI, and identifier consistency;
- theorem assumptions and the claimed domain;
- equation orientation, transposes, sign conventions, and symbol definitions;
- whether a reported number describes coverage, accuracy, success rate, or a subset;
- whether a survey paraphrase has become stronger than the source.

Keep unresolved items in explicit metadata and formula audit tables.
