# IP&M Journal Figure Prompts

## 0. Usage Note

These prompts are designed for publication-oriented academic figure drafting, not for decorative poster generation.

Recommended workflow:

1. Use the prompts to generate composition drafts.
2. Manually refine labels, arrows, captions, and typography in Figma, Illustrator, PowerPoint, or draw.io.
3. Keep the final figures clean, vector-like, and journal-ready.

---

## 1. Global Style Prompt

```text
Create a publication-ready academic figure for an Information Processing & Management journal article, clean vector infographic style, white background, flat 2D design, minimal and professional, balanced layout, high information density but not crowded, subtle blue-teal-orange palette, consistent line weight, sharp labels, publication-quality typography, no photorealism, no 3D, no glossy effects, no dark background, no decorative icons, no cartoon style, suitable for a methods paper in information science.
```

---

## 2. Figure 1: Framework Overview

```text
Create a journal-quality overview figure for a highlight-aware multi-agent scholarly review generation framework. Show the full pipeline from a fixed corpus of topic-related papers as input, including title, abstract, and automatically generated research highlights, then a five-agent architecture with Planner, Comparator, Section Writer, Intro/Conclusion Writer, and Auditor. Visualize the data flow from input papers to structured review outline, cross-paper comparison matrix, section drafting, introduction/conclusion synthesis, and final focused academic review. Emphasize claim-level citation grounding, evidence mapping, and final reference consistency. Show three local feedback loops only: Planner-Auditor, Section Writer-Auditor, and Intro/Conclusion Writer-Auditor. Use a clean horizontal or layered workflow, restrained color coding for agents and artifacts, simple arrows, compact legend, and publication-ready academic styling.
```

---

## 3. Figure 2: Highlights Mechanism Selection

```text
Create a publication-ready academic figure showing the mechanism selection strategy for research highlights in a multi-agent review framework. Visualize a 3 by 3 design space with three highlight representations on one axis: Raw Bullets, Facet-Tagged Bullets, Evidence-Linked Claim Cards; and three injection strategies on the other axis: Planner-Only, Planner plus Section Writer, Planner plus Auditor. Show that all nine combinations are tested in a development stage, followed by two-stage fine screening, then selection of a conditionally optimal mechanism. Make the figure analytical and method-oriented rather than decorative. Use matrix plus flow integration, concise labels, white background, flat vector style, publication-ready for an information science methods paper.
```

---

## 4. Figure 3: Experimental Design

```text
Create a clean experimental design figure for a scholarly review generation study. Show a staged research protocol with Development Set, Main Evaluation Set, and Optional Subset. In the development stage, visualize 3 by 3 coarse screening and two-stage fine screening. In the main evaluation stage, visualize a 2 by 2 factorial experiment with Single-Agent versus Multi-Agent and Abstract-Only versus Abstract plus Highlights. Include repeated runs, fixed topic corpus, focused review output length, and citation-constrained generation. Use a structured flowchart layout with clear stage separation, restrained academic colors, minimal icons, and publication-quality vector styling.
```

---

## 5. Figure 4: Claim-Level Citation Grounding

```text
Create a detailed academic figure focusing on claim-level citation grounding in an automatic literature review system. Show how each generated claim is linked to cited paper IDs, evidence spans, and a reference registry. Visualize the transition from comparison evidence to section drafting, then to in-text citations and the final reference list. Include an Auditor module that detects missing citations, wrong citations, unsupported claims, misplaced citations, and reference inconsistency, and triggers local revision loops. The figure should communicate traceability, reliability, and evidence-aware generation. Use clean flat vector graphics, white background, precise arrows, compact annotation boxes, and a style suitable for an IP&M methods paper.
```

---

## 6. Figure 5: Evaluation Framework

```text
Create a publication-ready evaluation framework figure for an AI-generated scholarly review study. Organize the evaluation into four blocks: content quality, synthesis quality, reliability, and utility. Include metrics such as coverage, contribution recognition, cross-paper synthesis, structure quality, research gap quality, faithfulness, academic readability, claim-level citation coverage, unsupported claim rate, citation correctness, and reference consistency. Also show three evaluation channels: automatic evaluation, human expert assessment, and citation-specific manual auditing. Use a clean dashboard-style or modular panel layout, balanced spacing, minimal academic color palette, flat vector design, and journal-ready readability.
```

---

## 7. Graphical Abstract Prompt

```text
Create a graphical abstract for a study on highlight-aware multi-agent automatic scholarly review generation. Summarize the key idea: research highlights provide high-density contribution signals that complement abstracts, a five-agent framework organizes planning, comparison, writing, auditing, and citation grounding, and the system produces a focused academic review with claim-level citations and improved review quality. Keep the composition compact, elegant, and publication-ready, with minimal text, strong visual hierarchy, white background, flat vector academic style, and no flashy or artistic effects.
```

---

## 8. Short Prompt Variant

```text
Publication-ready academic infographic for an Information Processing & Management methods paper, white background, clean flat vector style, highlight-aware multi-agent scholarly review generation, five-agent pipeline, 3x3 mechanism selection, 2x2 experiment design, claim-level citation grounding, evaluation framework, balanced layout, restrained blue-teal-orange palette, no photorealism, no 3D, no decorative style.
```

---

## 9. Figure 6: Detailed Multi-Agent Interaction Flow (Sequence + Artifacts)

```text
Create a publication-ready academic process figure that visualizes the detailed interaction workflow of a five-agent highlight-aware scholarly review system. Use a hybrid sequence-diagram and workflow style with explicit agent lanes: Planner, Comparator, Section Writer, Intro/Conclusion Writer, Auditor. Add artifact lanes or nodes for papers corpus (title/abstract/auto-highlights), outline, coverage plan, comparison matrix, claim-citation map, section drafts, intro/conclusion drafts, reference registry, and final review. Show the exact execution order: pre-run setup -> Planner planning -> Comparator evidence alignment and initial claim-citation construction -> Section writing with in-text citations -> Intro/Conclusion synthesis -> Auditor checks. Explicitly draw three local feedback loops only: Planner-Auditor loop, Section Writer-Auditor loop, Intro/Conclusion Writer-Auditor loop, each with loop conditions such as missing coverage, unsupported claims, and citation-reference inconsistency. Emphasize claim-level citation grounding and traceability from each key claim to cited paper IDs and evidence spans. Include final validation gates before release: claim-citation coverage threshold, unsupported-claim threshold, and reference consistency check. Keep visual language clean, white background, flat vector, restrained blue-teal-orange palette, thin consistent arrows, compact labels, high readability, journal-ready for Information Processing & Management.
```
