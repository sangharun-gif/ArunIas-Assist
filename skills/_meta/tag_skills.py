#!/usr/bin/env python3
"""
Bulk tag skills with SFIA, ACM, and SRE metadata.
Run from /Volumes/SangHarun05/skill x/
"""

import os
import yaml
import re
from pathlib import Path
from typing import Dict, List, Optional

SKILLS_DIR = Path(__file__).resolve().parent.parent

# SFIA 8 Categories (simplified)
SFIA_CATEGORIES = {
    "strategy": ["Strategy & Architecture", "Business Strategy", "Enterprise Architecture"],
    "development": ["Development", "Software Development", "Systems Development"],
    "testing": ["Testing", "Quality Assurance"],
    "operations": ["Operation & Maintenance", "Service Management", "Infrastructure"],
    "security": ["Information Security", "Cybersecurity"],
    "data": ["Data Management", "Analytics", "Business Intelligence"],
    "ai": ["Artificial Intelligence", "Machine Learning"],
    "ux": ["User Experience", "Human-Computer Interaction"],
    "management": ["Management & Leadership", "Project Management", "Portfolio Management"],
    "learning": ["Learning & Development", "Coaching & Mentoring"],
    "sales": ["Sales & Business Development", "Relationship Management"],
    "governance": ["Governance, Risk & Compliance", "Audit"],
}

# SFIA Levels (1-7)
SFIA_LEVELS = {
    "foundational": [1, 2],      # Follow, Assist
    "practitioner": [3, 4],       # Apply, Enable
    "senior": [5, 6],             # Ensure, Advise, Initiate
    "expert": [7],                # Set strategy, Inspire, Mobilize
}

# ACM CS2023 Knowledge Areas (abbreviated)
ACM_KNOWLEDGE_AREAS = {
    "AL": "Algorithms & Complexity",
    "AR": "Architecture & Organization",
    "CN": "Computational Science",
    "CS": "Cross-Cutting Concepts",
    "CY": "Cybersecurity",
    "DS": "Data Science",
    "GV": "Graphics & Visualization",
    "HCI": "Human-Computer Interaction",
    "IAS": "Information Assurance & Security",
    "IM": "Information Management",
    "IS": "Intelligent Systems",
    "NC": "Networking & Communication",
    "OS": "Operating Systems",
    "PBD": "Platform-Based Development",
    "PD": "Parallel & Distributed Computing",
    "PL": "Programming Languages",
    "SDF": "Software Development Fundamentals",
    "SE": "Software Engineering",
    "SF": "Systems Fundamentals",
    "SP": "Social Issues & Professional Practice",
}

# Bloom's Taxonomy Levels
BLOOM_LEVELS = ["remember", "understand", "apply", "analyze", "evaluate", "create"]

# SRE Practices (from Google SRE Book)
SRE_PRACTICES = [
    "slo-sli", "error-budgets", "toil-reduction", "monitoring", "alerting",
    "incident-response", "postmortem-culture", "capacity-planning",
    "release-engineering", "simplicity", "automation", "reliability"
]

# Skill categorization rules based on directory name patterns
CATEGORY_RULES = [
    # Affiliate marketing
    (r"^af-", {
        "sfia": ["sales", "development", "data"],
        "sfia_level": "practitioner",
        "acm": ["SP", "IM", "SE"],
        "bloom": "apply",
        "sre": ["monitoring", "automation"],
    }),
    # Business/Strategy (mc-, md-, bp-)
    (r"^(mc|md|bp)-", {
        "sfia": ["strategy", "management", "governance"],
        "sfia_level": "senior",
        "acm": ["SP", "SE", "CS"],
        "bloom": "evaluate",
        "sre": ["capacity-planning", "error-budgets", "postmortem-culture"],
    }),
    # Leadership/People (fm-, ls-)
    (r"^(fm|ls)-", {
        "sfia": ["management", "learning", "governance"],
        "sfia_level": "senior",
        "acm": ["SP", "SE", "CS"],
        "bloom": "evaluate",
        "sre": ["postmortem-culture", "toil-reduction"],
    }),
    # Technical skills (implement, codebase, prototype, tdd)
    (r"^(implement|codebase|prototype|tdd|diagnosing|improve|setup|migrate|perfect|software-|domain|git-)", {
        "sfia": ["development", "testing"],
        "sfia_level": "practitioner",
        "acm": ["SDF", "PL", "SE", "AL"],
        "bloom": "apply",
        "sre": ["automation", "monitoring", "release-engineering"],
    }),
    # Research/Analysis (research, triage, grill, analysis)
    (r"^(research|triage|grill|analysis|storm|wayfinder|chief|loop|retro|handoff)", {
        "sfia": ["strategy", "data"],
        "sfia_level": "practitioner",
        "acm": ["DS", "SE", "SP"],
        "bloom": "analyze",
        "sre": ["postmortem-culture", "monitoring"],
    }),
    # Film/Creative (film-, davinci-, resolve-, video-, sl-media, sl-template, sl-publish, sl-world, sl-software)
    (r"^(film|davinci|resolve|video|sl-media|sl-template|sl-publish|sl-world|sl-software|sl-simulation|sl-capability|sl-starlight|sl-site|sl-rocket|sl-nasa|sl-apod|sl-arxiv|sl-mission|sl-social|sl-space|sl-thumbnail|sl-waitlist|sl-swarm|sl-payment|sl-agentic|sl-arcanea|sl-cosmic|sl-frankx|sl-explain|sl-claim|sl-coding|sl-skill|sl-ai|sl-media|sl-product|sl-template|sl-publishing|sl-world|sl-simulation|sl-starlight|sl-site|sl-rocket|sl-nasa|sl-apod|sl-arxiv|sl-mission|sl-social|sl-space|sl-thumbnail|sl-waitlist|sl-swarm|sl-payment|sl-agentic|sl-arcanea|sl-cosmic|sl-frankx|sl-explain|sl-claim|sl-coding|sl-skill)", {
        "sfia": ["ux", "development"],
        "sfia_level": "practitioner",
        "acm": ["GV", "HCI", "SE", "PBD"],
        "bloom": "create",
        "sre": ["release-engineering", "simplicity"],
    }),
    # Data/AI (md-ai, md-data, fm-ai, md-cyber, md-tech)
    (r"^(md-(ai|data|cyber|tech|digital|supply|quality|process|procurement|system|tax|ip|transfer|territory|franchise|valuation|audit|internal|esg|restructuring|crisis|financial|org|workforce|leadership|compensation|culture|risk|market|pricing|gtm|competitive|scenario|change|operations|ma|deal|operational|tech|post|project|post|project|digital|project|digital|transformation|audit|internal|controls|esg|reporting|fraud|risk|restructuring|financial|modeling|reporting|advisory|franchise|feasibility|growth|legal|operations|performance|scoring|tax|structure|advisory|tech|architecture|review|due|diligence|territory|planning|transfer|pricing|unit|economics|valuation|workforce|planning|supply|chain|optimization|system|selection|procurement|strategy|category|quality|management|regulatory|compliance|mapping|tax|incentive|analysis|tax|structure|advisory|tech|architecture|review|tech|due|diligence|post|merger|integration|pricing|strategy|process|improvement|procurement|strategy|category|quality|management|regulatory|compliance|mapping|restructuring|fraud|risk|assessment|esg|reporting|supply|chain|optimization|system|selection|tax|incentive|analysis|tax|structure|advisory|transfer|pricing|unit|economics|valuation)$)", {
        "sfia": ["data", "ai", "security"],
        "sfia_level": "senior",
        "acm": ["DS", "IS", "CY", "IM"],
        "bloom": "evaluate",
        "sre": ["monitoring", "incident-response", "capacity-planning"],
    }),
    # Learning/Teaching (teach, scaffold, learn, lw-)
    (r"^(teach|scaffold|lw-)", {
        "sfia": ["learning", "development"],
        "sfia_level": "practitioner",
        "acm": ["SE", "SDF", "SP"],
        "bloom": "understand",
        "sre": ["toil-reduction", "automation"],
    }),
    # Writing/Communication (writing-, fm-writing, fm-story, fm-clarity, fm-plain, fm-business, fm-revising, fm-performance)
    (r"^(writing|fm-(writing|story|clarity|plain|business|revising|performance|memos|process|purpose|navigation|response|with|emotional|impact|building|finding|truth|vividness|storytelling))", {
        "sfia": ["management", "learning"],
        "sfia_level": "practitioner",
        "acm": ["SP", "SE"],
        "bloom": "create",
        "sre": ["postmortem-culture"],
    }),
    # Negotiation/Decision (fm-negotiation, fm-decision, fm-choosing, fm-evaluating, fm-tough, fm-game, fm-cooperative, fm-competitive, fm-delivering, fm-win, fm-prisoners, fm-information, fm-influencing, fm-persuasion, fm-strategic, fm-reading, fm-understanding, fm-meeting, fm-connecting, fm-carnegie, fm-covey, fm-radical, fm-giving, fm-psychological, fm-team, fm-leader, fm-leadership, fm-senior, fm-introvert, fm-situational, fm-style, fm-voice, fm-leading, fm-focus, fm-enemies, fm-building, fm-creative, fm-emotional, fm-stoic, fm-purpose, fm-humility, fm-learning, fm-resilience, fm-mortality, fm-pragmatism, fm-problem, fm-right, fm-self, fm-unbiased, fm-virtue, fm-kindness, fm-acceptance, fm-control, fm-duty, fm-emotional, fm-fortitude, fm-mastery, fm-vuca, fm-wanting, fm-what, fm-tipping, fm-thinking, fm-systems, fm-swot, fm-appreciative, fm-ambidexterity, fm-art, fm-blue, fm-balanced, fm-belbin, fm-black, fm-decision, fm-traps, fm-defining, fm-exploring, fm-delegation, fm-empowerment, fm-delivering, fm-disruptive, fm-doblin, fm-eisenhower, fm-courage, fm-impact, fm-intelligence, fm-engagement, fm-retention, fm-flow, fm-focus, fm-priority, fm-management, fm-foreman, fm-four, fm-marketing, fm-game, fm-fundamentals, fm-generating, fm-solutions, fm-grammar, fm-grow, fm-mindset, fm-identity, fm-obstacles, fm-perception, fm-awareness, fm-practice, fm-habit, fm-shaping, fm-craft, fm-kaizen, fm-bpr, fm-kotter, fm-change, fm-resilience, fm-wellbeing, fm-self, fm-reflection, fm-pipeline, fm-adaptation, fm-voice, fm-presence, fm-leading, fm-change, fm-managing, fm-up, fm-weakness, fm-mistakes, fm-maslow, fm-hierarchy, fm-right, fm-people, fm-conflict, fm-meeting, fm-connecting, fm-carnegie, fm-win, fm-friends, fm-neuro, fm-linguistic, fm-programming, fm-net, fm-promoter, fm-score)", {
        "sfia": ["management", "strategy"],
        "sfia_level": "practitioner",
        "acm": ["SP", "SE"],
        "bloom": "evaluate",
        "sre": ["postmortem-culture", "error-budgets"],
    }),
    # Default fallback
    (r".*", {
        "sfia": ["development"],
        "sfia_level": "practitioner",
        "acm": ["SE"],
        "bloom": "apply",
        "sre": ["automation"],
    }),
]

def get_category_tags(dirname: str) -> Dict:
    """Match directory name to category rules."""
    for pattern, tags in CATEGORY_RULES:
        if re.match(pattern, dirname):
            return tags
    return CATEGORY_RULES[-1][1]  # default

def parse_skill_file(filepath: Path) -> tuple:
    """Parse SKILL.md into frontmatter and content."""
    content = filepath.read_text(encoding='utf-8')
    if content.startswith('---'):
        parts = content.split('---', 2)
        if len(parts) >= 3:
            frontmatter = yaml.safe_load(parts[1])
            body = parts[2]
            return frontmatter, body
    return {}, content

def write_skill_file(filepath: Path, frontmatter: dict, body: str):
    """Write SKILL.md with updated frontmatter."""
    # Ensure required fields
    frontmatter.setdefault('name', filepath.parent.name)
    frontmatter.setdefault('version', '1.0.0')
    
    # Add new metadata fields if not present
    if 'sfia_categories' not in frontmatter:
        frontmatter['sfia_categories'] = []
    if 'sfia_levels' not in frontmatter:
        frontmatter['sfia_levels'] = []
    if 'acm_knowledge_areas' not in frontmatter:
        frontmatter['acm_knowledge_areas'] = []
    if 'acm_bloom_level' not in frontmatter:
        frontmatter['acm_bloom_level'] = ''
    if 'sre_practices' not in frontmatter:
        frontmatter['sre_practices'] = []
    if 'sources' not in frontmatter:
        frontmatter['sources'] = []

    # Write with consistent ordering
    ordered_keys = ['name', 'version', 'description', 'sfia_categories', 'sfia_levels', 
                    'acm_knowledge_areas', 'acm_bloom_level', 'sre_practices', 'sources', 'allowed-tools']
    
    lines = ['---']
    for key in ordered_keys:
        if key in frontmatter and frontmatter[key] is not None:
            if isinstance(frontmatter[key], list):
                if frontmatter[key]:
                    lines.append(f"{key}:")
                    for item in frontmatter[key]:
                        lines.append(f"  - {item}")
            elif isinstance(frontmatter[key], str):
                if frontmatter[key]:
                    # Multi-line string handling
                    val = frontmatter[key].strip()
                    if '\n' in val:
                        lines.append(f"{key}: |")
                        for line in val.split('\n'):
                            lines.append(f"  {line}")
                    else:
                        lines.append(f"{key}: {val}")
            else:
                lines.append(f"{key}: {frontmatter[key]}")
    lines.append('---')
    lines.append(body.lstrip('\n'))
    
    filepath.write_text('\n'.join(lines), encoding='utf-8')

def main():
    skill_dirs = [d for d in SKILLS_DIR.iterdir() if d.is_dir() and not d.name.startswith('_') and not d.name.startswith('.')]
    
    print(f"Found {len(skill_dirs)} skill directories")
    
    updated = 0
    errors = 0
    
    for skill_dir in skill_dirs:
        skill_file = skill_dir / "SKILL.md"
        if not skill_file.exists():
            continue
        
        try:
            frontmatter, body = parse_skill_file(skill_file)
            
            # Skip if already has new metadata (idempotent)
            if 'sfia_categories' in frontmatter and frontmatter['sfia_categories']:
                continue
            
            # Get tags for this skill
            tags = get_category_tags(skill_dir.name)
            
            # Update frontmatter
            frontmatter['sfia_categories'] = tags['sfia']
            frontmatter['sfia_levels'] = SFIA_LEVELS.get(tags['sfia_level'], [3, 4])
            frontmatter['acm_knowledge_areas'] = tags['acm']
            frontmatter['acm_bloom_level'] = tags['bloom']
            frontmatter['sre_practices'] = tags['sre']
            frontmatter['sources'] = [
                "sfia8",
                "acm-cs2023",
                "google-sre",
                "incident-io"
            ]
            
            write_skill_file(skill_file, frontmatter, body)
            updated += 1
            
            if updated % 50 == 0:
                print(f"  Updated {updated} skills...")
                
        except Exception as e:
            print(f"Error processing {skill_dir.name}: {e}")
            errors += 1
    
    print(f"\nDone! Updated: {updated}, Errors: {errors}")

if __name__ == "__main__":
    main()