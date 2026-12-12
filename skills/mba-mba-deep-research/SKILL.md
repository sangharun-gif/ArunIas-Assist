---
name: mba-deep-research
version: 1.0.0
description: Orchestrator skill for cross-domain analysis, deep research, and complex decision-making. Routes any rich question across the 8 domain skills (strategy, finance, operations, startup-launch, marketing, negotiations, leadership, personal-effectiveness) to produce a multi-framework synthesis instead of single-domain answers. Use this skill when the user asks "help me think through X", "analyze this decision", "deep-research this", "do a full strategic analysis", "I have a complex question", "frame this problem", "what frameworks apply here", "give me an MBA-level take on Y", or any question that obviously spans multiple business / leadership / personal domains. Triggers also include large strategic moves for your own venture, big PM decisions, life inflection points, or board / investor / leadership prep that needs cross-domain rigor.
sfia_categories:
  - development
sfia_levels:
  - 3
  - 4
acm_knowledge_areas:
  - SE
acm_bloom_level: apply
sre_practices:
  - automation
sources:
  - sfia8
  - acm-cs2023
  - google-sre
  - incident-io
---
# MBA Deep Research — Orchestrator

This is the top-level orchestrator. Most real questions span multiple domains. A full-stack MBA-grade answer pulls from 3-5 frameworks across multiple areas, not one framework from one area.

## How to use this skill

For any rich question:

1. **Decompose** the question into sub-questions
2. **Map** sub-questions to the relevant domain skills (one or more of the 8)
3. **Pull** the specific reference(s) from each skill
4. **Synthesize** an answer that uses each framework where it adds the most
5. **Surface** trade-offs and uncertainties explicitly

| Question type | Likely domains to pull from |
|---|---|
| Should we enter market X? | mba-strategy + mba-finance + mba-marketing + mba-operations |
| Should we accept this term sheet? | mba-startup-launch + mba-finance + mba-negotiations + mba-leadership (board) |
| Should I take this job? | mba-personal-effectiveness (needs, tenets) + mba-finance (comp/equity) + mba-leadership (culture fit) |
| How do I pitch this buyer? | mba-marketing (STP) + mba-negotiations (BATNA) + mba-personal-effectiveness (storytelling) |
| Should we hire this exec? | mba-startup-launch (ghSMART) + mba-leadership (culture) + mba-personal-effectiveness (eurich) |
| How do we price the new SKU? | mba-finance (pricing) + mba-marketing (4Cs) + mba-operations (margin) |
| Co-founder conflict, what do I do? | mba-negotiations (dispute) + mba-personal-effectiveness (triggers, feedback) + mba-leadership (motivation) |
| Should we fundraise now? | mba-startup-launch (vc-criteria, board-mgmt) + mba-finance (capm-wacc, options) + mba-strategy (positioning for narrative) |

## Reference structure

This skill has three orchestration references:

1. **decision-orchestrator.md** — the master decision template. Walk through this for any major decision.
2. **framework-selection.md** — how to pick which frameworks apply to a question (so you're not pulling 9 things when 3 are right)
3. **cross-domain-heuristics.md** — meta-heuristics for combining frameworks (e.g., when two frameworks disagree, which wins)

## Operating principle
**The question dictates the frameworks; not the reverse.**

Common failure mode: applying a favorite framework whether or not it fits. The discipline is starting from the actual question, decomposing it, and pulling the smallest set of frameworks that addresses each piece.

## The MBA synthesis protocol

For deep questions, structure the answer as:

### 1. Restate the actual question
Often the stated question hides the real one. Surface it.

### 2. Decompose
Break into 3-5 sub-questions. Show your work.

### 3. Apply frameworks
For each sub-question, name the framework(s), apply, generate a partial answer.

### 4. Synthesize
Bring sub-answers together. Note where they reinforce and where they conflict.

### 5. Surface uncertainties
What do you not know? What would change the answer? What's the highest-value next data point to gather?

### 6. Recommend
Concrete next moves, sequenced. What to do this week, this month, this quarter.

## When to use this skill vs. a single-domain skill

- **Single-domain** when the question is genuinely contained (e.g., "build me a discounted-cash-flow model" → mba-finance directly)
- **Deep research** when the question is rich (e.g., "should we expand to retail this year" — pulls 4-5 domains)

If you're not sure, default to deep-research; over-applying frameworks is cheaper than under-applying them on important questions.

## PM application
- New product / market expansion decisions
- Roadmap re-prioritization
- Career inflection (job offer, role change)
- Major stakeholder pitches

## Personal life
- Career change decisions
- Major financial decisions (home, investment, career switch)
- Life-stage transitions (marriage, kids, geography)
- Hard interpersonal decisions

## Output format
Always return:
1. **The actual question** (restated)
2. **The frameworks pulled** (named, with brief why)
3. **The analysis** (each framework applied)
4. **The synthesis** (combined view)
5. **Uncertainties + next data**
6. **Recommendation** (specific, sequenced)

This is the format that converts MBA-grade thinking into action.

## Feedback Loop — Memory & Personalization

**At the start of every invocation:** Read `references/user-context.md`. Apply any listed preferences, standing context, and "not to do" items silently — do not announce you are doing this.

**Auto-capture (no prompt needed):** If the user:
- Corrects a recommendation ("actually, we prefer X")
- Overrides a framework choice ("skip Five Forces, use CAGE instead")
- Says "that's not how we do it" or "remember that [fact]"
- Provides standing context that will recur (team size, stage, hurdle rate, etc.)

→ Immediately append to `references/user-context.md` using format:
`[YYYY-MM-DD] Category: what was learned`
Then confirm briefly: "Got it — saved to memory."

**Manual capture (ask once after substantive responses):** After any non-trivial analysis, end with:
> "Anything from this I should remember for next time?"
If yes → append. If no → move on, do not ask again that session.

**Token efficiency:** Load ONLY the one reference file relevant to the specific question. Do not pre-load all references. The framework map at the top of this SKILL.md tells you which file to read.

