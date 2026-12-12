---
name: mba-startup-launch
version: 1.0.0
description: Apply MBA-grade startup frameworks — Jobs-to-be-Done / Four Forces of Progress, Value Proposition Canvas, Business Model Canvas, LTV/CAC unit economics, VC investment criteria, Sales Learning Curve, ghSMART hiring, Entrepreneurial Selling, Board management — to validate ideas, design business models, raise capital, scale GTM, hire, and run a startup. Use this skill when the user asks "is this idea worth pursuing," "what's the business model," "how do I find product-market fit," "what should my pitch deck say," "how do I price / sell / scale," "should I raise / accept this term sheet," "who do I hire next," "how do I manage my board," or any startup / new-venture question. Triggers also include strategic and growth questions for your own venture, evaluating other founders' pitches, and personal entrepreneurial decisions.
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
# MBA Startup & Launch Frameworks

This is the venture-building toolkit. Use it for any new-venture / new-product / new-business-line situation — your own startup, side projects, evaluating others' startups, or PM 0→1 work.

## How to use this skill

| Question | Lens | Reference |
|---|---|---|
| What problem is the customer hiring our product for? | JTBD / Four Forces | `references/jtbd.md` |
| Does our value proposition fit the customer? | VPC / BMC | `references/vpc-bmc.md` |
| Is the unit economics viable? | LTV / CAC / Payback | `references/unit-economics.md` |
| Is this VC-fundable? | VC criteria | `references/vc-criteria.md` |
| How do we sell at the early stage? | Entrepreneurial selling | `references/entrepreneurial-selling.md` |
| How do we hire founders / first team? | ghSMART / Topgrading | `references/ghsmart-hiring.md` |
| How do we manage the board? | Board management | `references/board-mgmt.md` |
| When can we add salespeople / shift to scale? | Sales Learning Curve | `references/sales-learning-curve.md` |

## The startup operating priorities

Stage-by-stage truth:

### Pre-PMF (Problem-Solution Fit, then Product-Market Fit)
- Talk to customers obsessively. Don't build until the pain is unmistakable.
- The job is **discovery, not execution.** Hypotheses → experiments → learning loops.
- Founder selling only. No VPs.
- Cash discipline: every dollar buys a learning.

### Sales Learning Curve (Leslie & Holloway)
- **Initiation phase** — founder + a few "missionary" reps. Learn the sale.
- **Transition phase** — codify the playbook, hire methodical sellers, prove repeatability.
- **Execution phase** — scale headcount on a known playbook.

The mistake: hiring a VP of Sales and a quota-carrying team in the Initiation phase. They burn through cash without learning. Don't.

### PMF achieved → scale carefully
- Now you can spend on growth.
- LTV must exceed CAC by ≥3x before scaling spend.
- Channel quality dominates channel quantity early.
- Hire a VP of Sales when the playbook is documented and reps are missing quota by execution failure, not learning failure.

## The 7 things every startup needs
1. **Customer obsession** > everything
2. **Defensible product** > clever marketing
3. **Cash runway clarity** at all times (12+ months default)
4. **Honest metrics dashboard** — leading + lagging
5. **A-player team** (see ghsmart-hiring.md)
6. **Governance discipline** — board, advisors, cap table clean
7. **Founder energy** — protect it; without it, none of the above happens

## Cross-skill calls
- For market structure / moat analysis → **mba-strategy**
- For valuation, term-sheet math → **mba-finance**
- For ops scaling → **mba-operations**
- For pitch / negotiating with investors → **mba-negotiations**
- For team dynamics / culture → **mba-leadership**

## Output format

For startup questions:
1. **What stage / decision is this?** (Discovery / fit / scale / governance)
2. **Right framework**
3. **Apply to specifics** with the user's evidence
4. **Recommendation** — explicit action with timing
5. **What would change my mind** — falsification conditions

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

