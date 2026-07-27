# Review Architecture

## Contents

1. Central questions
2. Recommended progression
3. Restructuring blueprint
4. Content disposition
5. Reusable examples
6. Research agenda

## Central questions

Design the review so a reader can answer:

1. What object does the field represent, estimate, identify, reduce, or certify?
2. What are the main methodological routes, and which objects do they manipulate?
3. How does each route simplify prediction, planning, control, analysis, or verification?
4. What information is discarded, and where do approximation or implementation errors arise?
5. Under what conditions do results in a transformed or learned space apply to the original system?

For representation-oriented control reviews, distinguish at least:

- system representations such as coordinates, observables, latent states, manifolds, or metrics;
- task representations such as state abstractions, value-equivalent models, or planning states;
- certificates such as Lyapunov, barrier, reachability, or recoverability functions.

Do not combine these merely because all of them can be learned.

## Recommended progression

Prefer “problem → method → guarantee → application” over chronology or paper counts.

A robust long-review structure is:

1. problem, definitions, scope, corpus, and comparison framework;
2. classical or analytical foundations;
3. major mathematical simplification routes;
4. learned dynamics and decision representations;
5. conversion of model-space conclusions to real closed-loop claims;
6. a system-level application that exposes engineering assumptions;
7. synthesis and falsifiable research agenda.

Adjust chapter names to the domain, but preserve this cognitive progression.

At each chapter opening, state:

- what question the chapter answers;
- why it matters;
- the chapter’s conclusion.

At each chapter ending, give three to five concrete takeaways and one transition. Do not repeat the opening as an abstract declaration.

## Restructuring blueprint

Complete the following before rewriting a long manuscript.

### Three-sentence thesis

Write exactly three sentences:

1. define the review’s object;
2. explain how the major routes simplify the problem and what errors they introduce;
3. state the conditions needed for conclusions to apply at system level.

### Argument outline

For every chapter and section, add a one-sentence “section claim.” A heading without a claim is not an argument plan.

### Disposition table

Use:

| Source material | Action | Destination | Reason | Needed bridge or verification |
|---|---|---|---|---|

Actions include merge, move earlier, move later, retain, compress, delete repetition, append, and verify.

### Terminology and symbols

Record:

| Preferred term or symbol | Definition | Avoid or distinguish from |
|---|---|---|

Use one preferred term after its first definition. Distinguish sensor observations from mathematical observables, latent variables from estimated physical states, and preimages from inverse maps.

### Pending verification

List:

- formula or symbol errors;
- local/global ambiguity;
- theorem assumptions;
- numerical coverage claims;
- metadata conflicts;
- citations that do not support the sentence;
- figures with outdated counts or misleading arrows.

## Content disposition

Centralize repeated warnings. Explain a guarantee-transfer limitation fully once, then use specific back-references. Move the following to appendices unless they are essential to the main argument:

- full search statistics and detailed chronology;
- long algebraic expansions;
- complete theorem assumptions already available in cited sources;
- exhaustive corpus lists;
- secondary taxonomy tables.

Delete slogan-like headings and summaries. Replace them with direct titles stating the method and its tradeoff.

## Reusable examples

Use two or three examples throughout the manuscript instead of introducing unrelated examples in every chapter. Reuse each example to answer a new question.

Good recurring examples include:

- a controlled nonlinear pendulum for coordinates, observables, and latent dynamics;
- a simple attitude or longitudinal aircraft model for input effectiveness and relative degree;
- an envelope constraint with sensor noise and actuator saturation for safety and implementation.

Explain a difficult concept intuitively before formalizing it. For an encoder fiber, first state that two physical states may map to one latent state, then write $E^{-1}(z)$.

## Research agenda

Organize each direction as:

> current gap → falsifiable proposition → theoretical or experimental test → failure criterion

Avoid lists of aspirations. Define Go/No-Go conditions where possible, such as failure to reduce synthesis complexity, absence of usable error bounds, loss of control authority information, or lack of a safe fallback.
