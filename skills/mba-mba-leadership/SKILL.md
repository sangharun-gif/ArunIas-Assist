---
name: mba-leadership
version: 1.0.0
description: Apply MBA-grade leadership and people frameworks — Drucker effectiveness, Groysberg culture, Burt social capital, motivation (autonomy/belonging/relatedness/purpose), Kotter change management, decision biases, Cialdini influence — to managing teams, building culture, navigating organizations, leading change, and influencing without authority. Use this skill when the user asks "how do I manage X", "how do I build culture", "how do I influence Y", "we're going through a change", "I have a difficult report / boss / stakeholder", "I need to motivate", "how do I get buy-in", "what biases are at play here", or works on team building, hiring, performance management, org design, or career/leadership development. Triggers also include startup team scaling, PM cross-functional leadership, board management (see mba-startup-launch), and personal leadership growth.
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
# MBA Leadership & People

Leadership = producing results through other people. The frameworks below cover three layers: **self** (effectiveness, biases), **team** (motivation, culture), and **organization** (change, influence, networks).

## How to use this skill

Pick the reference that matches the question:

| Question | Reference |
|---|---|
| Am I being effective? Where should I spend my time? | drucker.md |
| Why does this team/org behave the way it does? Should we change culture? | groysberg-culture.md |
| Who do I need to know? How do I build influence? | social-capital.md |
| Why isn't my team motivated? How do I energize them? | motivation-abrp.md |
| We need to change something — how do I lead it? | change-management.md |
| Why are we making bad decisions? What biases are operating? | decision-biases.md |
| How do I get buy-in without authority? | influence.md |

## Core operating principle
Leadership is not a personality trait — it's a **set of practiced behaviors**. The four most leveraged ones:
1. **Clarity** — about goals, priorities, expectations, what matters
2. **Listening** — to understand what people actually need vs. what they say
3. **Calibration** — adjust your approach to the person and situation
4. **Consistency** — small things done reliably build trust

Leaders are made, not born. Practice produces the result.

## The leader's three jobs (Drucker)
1. **Set direction** — what are we doing, why, what does success look like
2. **Build the team** — right people in right seats, growing them
3. **Execute** — get results

If any of the three is broken, leadership is failing. Check yourself against all three weekly.

## Quick decision rules

**When something's not getting done:**
- Is it unclear? → fix clarity
- Is the person not capable? → train, replace, or restructure
- Is the person not motivated? → see motivation-abrp.md
- Is something blocking them? → remove the obstacle

**When team morale is low:**
- Listen first (1:1s, no fixing)
- Identify whether the problem is direction, team, or execution
- Address the actual cause, not the symptom

**When facing organizational resistance:**
- Map stakeholders (allies, neutrals, blockers)
- Find the smallest credible win
- Build coalition before announcing change

## PM application
- **Cross-functional leadership** — PM rarely has authority over engineering, design, marketing. Influence and clarity are the entire job. See influence.md.
- **Stakeholder management** — read social-capital.md to map who matters and how to invest.
- **Driving change** — moving an org from one product direction to another is a change-management problem (see change-management.md).
- **Self-management** — most PMs are bottlenecked by their own habits more than the org. Drucker and decision-biases are the most leveraged.

## Cross-skill calls
- For startup leadership specifically (founder mode, hiring, board): mba-startup-launch
- For difficult conversations and conflict: mba-negotiations
- For self-awareness and habits: mba-personal-effectiveness
- For org design (structure, span, comp): human-resources skill

## Output format
When asked a leadership question, structure the response as:
1. **Diagnosis** — what's the real problem (often different from stated)
2. **Framework that applies** — name the reference and why
3. **Concrete next moves** — what to do this week
4. **What to watch** — leading indicators of whether it's working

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

