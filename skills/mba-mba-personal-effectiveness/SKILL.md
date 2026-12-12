---
name: mba-personal-effectiveness
version: 1.0.0
description: Apply MBA-grade personal effectiveness frameworks — emotional triggers and self-regulation, Stone & Heen feedback (appreciation/coaching/evaluation), Eurich self-awareness (internal/external), identifying your top needs, McKee storytelling, and Capstone life-design tenets — to leadership presence, dealing with hard feedback, life decisions, communication, and habits. Use this skill when the user asks "how do I handle X reaction", "I got difficult feedback", "I'm stuck on Y decision", "what do I actually want", "help me tell this story", "I'm reacting badly to Z", "how do I stay grounded", "what's my purpose", or works on self-development, public speaking, big career or life choices, or the high-emotion moments of leadership. Triggers also include preparing keynotes/TEDx talks, founder mental health, and decisions involving family, identity, money, and career inflection points.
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
# MBA Personal Effectiveness

The "self" layer underneath all leadership and decision-making. The best frameworks here aren't motivational — they're practical: how to receive feedback without ego damage, how to know what you actually want, how to stay grounded when things break, and how to communicate in ways that move people.

## How to use this skill

Pick the reference that matches the question:

| Question | Reference |
|---|---|
| Why am I reacting this way? How do I stay calm under pressure? | triggers-toolkit.md |
| I got hard feedback / need to give some. How? | feedback-stone-heen.md |
| Do I actually know myself? How do I see what others see? | eurich-self-awareness.md |
| What do I actually want? What are my top needs? | identify-needs.md |
| How do I tell this story so it lands? | mckee-storytelling.md |
| What life am I trying to build? What are my non-negotiable principles? | capstone-tenets.md |

## Core operating principle
Most leadership failures are **self-failures** — emotional reactivity, lack of self-awareness, unclear values, miscommunication. Fix the self, and the leadership compounds. Fail to fix the self, and no amount of frameworks compensates.

The four daily practices that produce most of the gain:
1. **Notice your reactions** before acting on them
2. **Solicit feedback regularly** and receive it without defense
3. **Re-read your own values** weekly so you don't drift
4. **Tell your story honestly** to yourself first

## Quick decision rules

**When triggered emotionally:**
- Pause before reacting (24 hours for written; one breath for verbal)
- Name the emotion to yourself
- Ask: what does this reaction tell me about my needs?
- Then choose a response

**When receiving hard feedback:**
- Don't defend in the moment
- Separate the giver from the gift (you can disagree with delivery and still extract value)
- Wait 24 hours before responding substantively

**When facing a big life choice:**
- What are my top 3 needs in this domain?
- Which option meets them best?
- 10/10/10 — how will I feel in 10 days, 10 months, 10 years?
- What does my future self want me to do?

## PM application
- **Stakeholder pushback** — triggers toolkit prevents ego responses
- **Performance reviews** — Stone/Heen on both sides
- **Career decisions** — identify-needs + capstone tenets keep you from drifting toward what others want for you

## Cross-skill calls
- For team motivation: mba-leadership/motivation-abrp
- For interpersonal conflict: mba-negotiations/dispute-resolution
- For decision biases: mba-leadership/decision-biases
- For life-design tenets in detail: capstone-tenets in this skill

## Output format
When asked a personal effectiveness question:
1. **Reflect what's underneath the question** — usually the surface question hides the real one
2. **Apply the relevant reference** — name it
3. **Concrete practice** — not "be more X"; what specifically to do this week
4. **Return loop** — how will you know if it's working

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

