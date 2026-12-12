#!/usr/bin/env python3
"""
Bulk tag skills with SFIA, ACM, and SRE metadata.
Run from /Volumes/SangHarun05/skill x/
"""

import os
import yaml
import re
from pathlib import Path
from typing import Dict, List

SKILLS_DIR = Path(__file__).resolve().parent.parent

# SFIA 8 Categories
SFIA_CATEGORIES = {
    "strategy": "Strategy & Architecture",
    "development": "Development", 
    "testing": "Testing",
    "operations": "Operation & Maintenance",
    "security": "Information Security",
    "data": "Data Management",
    "ai": "Artificial Intelligence",
    "ux": "User Experience",
    "management": "Management & Leadership",
    "learning": "Learning & Development",
    "sales": "Sales & Business Development",
    "governance": "Governance, Risk & Compliance",
}

SFIA_LEVELS = {
    "foundational": [1, 2],
    "practitioner": [3, 4],
    "senior": [5, 6],
    "expert": [7],
}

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

BLOOM_LEVELS = ["remember", "understand", "apply", "analyze", "evaluate", "create"]

SRE_PRACTICES = [
    "slo-sli", "error-budgets", "toil-reduction", "monitoring", "alerting",
    "incident-response", "postmortem-culture", "capacity-planning",
    "release-engineering", "simplicity", "automation", "reliability"
]

# Tag rules by prefix pattern
TAG_RULES = [
    # af- : Affiliate marketing
    ("af-", {
        "sfia": ["sales", "development", "data"],
        "sfia_level": "practitioner",
        "acm": ["SP", "IM", "SE"],
        "bloom": "apply",
        "sre": ["monitoring", "automation"],
    }),
    # mc-, md-, bp- : Business/Strategy
    ("mc-", {
        "sfia": ["strategy", "management", "governance"],
        "sfia_level": "senior",
        "acm": ["SP", "SE", "CS"],
        "bloom": "evaluate",
        "sre": ["capacity-planning", "error-budgets", "postmortem-culture"],
    }),
    ("md-", {
        "sfia": ["strategy", "management", "governance"],
        "sfia_level": "senior",
        "acm": ["SP", "SE", "CS"],
        "bloom": "evaluate",
        "sre": ["capacity-planning", "error-budgets", "postmortem-culture"],
    }),
    ("bp-", {
        "sfia": ["strategy", "management", "governance"],
        "sfia_level": "senior",
        "acm": ["SP", "SE", "CS"],
        "bloom": "evaluate",
        "sre": ["capacity-planning", "error-budgets", "postmortem-culture"],
    }),
    # fm-, ls- : Leadership/People
    ("fm-", {
        "sfia": ["management", "learning", "governance"],
        "sfia_level": "senior",
        "acm": ["SP", "SE", "CS"],
        "bloom": "evaluate",
        "sre": ["postmortem-culture", "toil-reduction"],
    }),
    ("ls-", {
        "sfia": ["management", "learning", "governance"],
        "sfia_level": "senior",
        "acm": ["SP", "SE", "CS"],
        "bloom": "evaluate",
        "sre": ["postmortem-culture", "toil-reduction"],
    }),
    # Technical: implement, codebase, prototype, tdd, diagnosing, improve, setup, migrate, perfect, software-, domain, git-
    ("implement", {"sfia": ["development", "testing"], "sfia_level": "practitioner", "acm": ["SDF", "PL", "SE", "AL"], "bloom": "apply", "sre": ["automation", "monitoring", "release-engineering"]}),
    ("codebase", {"sfia": ["development", "testing"], "sfia_level": "practitioner", "acm": ["SDF", "PL", "SE", "AL"], "bloom": "apply", "sre": ["automation", "monitoring", "release-engineering"]}),
    ("prototype", {"sfia": ["development", "testing"], "sfia_level": "practitioner", "acm": ["SDF", "PL", "SE", "AL"], "bloom": "apply", "sre": ["automation", "monitoring", "release-engineering"]}),
    ("tdd", {"sfia": ["development", "testing"], "sfia_level": "practitioner", "acm": ["SDF", "PL", "SE", "AL"], "bloom": "apply", "sre": ["automation", "monitoring", "release-engineering"]}),
    ("diagnosing", {"sfia": ["development", "testing"], "sfia_level": "practitioner", "acm": ["SDF", "PL", "SE", "AL"], "bloom": "apply", "sre": ["automation", "monitoring", "release-engineering"]}),
    ("improve", {"sfia": ["development", "testing"], "sfia_level": "practitioner", "acm": ["SDF", "PL", "SE", "AL"], "bloom": "apply", "sre": ["automation", "monitoring", "release-engineering"]}),
    ("setup-", {"sfia": ["development", "testing"], "sfia_level": "practitioner", "acm": ["SDF", "PL", "SE", "AL"], "bloom": "apply", "sre": ["automation", "monitoring", "release-engineering"]}),
    ("migrate", {"sfia": ["development", "testing"], "sfia_level": "practitioner", "acm": ["SDF", "PL", "SE", "AL"], "bloom": "apply", "sre": ["automation", "monitoring", "release-engineering"]}),
    ("perfect", {"sfia": ["development", "testing"], "sfia_level": "practitioner", "acm": ["SDF", "PL", "SE", "AL"], "bloom": "apply", "sre": ["automation", "monitoring", "release-engineering"]}),
    ("software-", {"sfia": ["development", "testing"], "sfia_level": "practitioner", "acm": ["SDF", "PL", "SE", "AL"], "bloom": "apply", "sre": ["automation", "monitoring", "release-engineering"]}),
    ("domain", {"sfia": ["development", "testing"], "sfia_level": "practitioner", "acm": ["SDF", "PL", "SE", "AL"], "bloom": "apply", "sre": ["automation", "monitoring", "release-engineering"]}),
    ("git-", {"sfia": ["development", "testing"], "sfia_level": "practitioner", "acm": ["SDF", "PL", "SE", "AL"], "bloom": "apply", "sre": ["automation", "monitoring", "release-engineering"]}),
    # Research/Analysis
    ("research", {"sfia": ["strategy", "data"], "sfia_level": "practitioner", "acm": ["DS", "SE", "SP"], "bloom": "analyze", "sre": ["postmortem-culture", "monitoring"]}),
    ("triage", {"sfia": ["strategy", "data"], "sfia_level": "practitioner", "acm": ["DS", "SE", "SP"], "bloom": "analyze", "sre": ["postmortem-culture", "monitoring"]}),
    ("grill", {"sfia": ["strategy", "data"], "sfia_level": "practitioner", "acm": ["DS", "SE", "SP"], "bloom": "analyze", "sre": ["postmortem-culture", "monitoring"]}),
    ("analysis", {"sfia": ["strategy", "data"], "sfia_level": "practitioner", "acm": ["DS", "SE", "SP"], "bloom": "analyze", "sre": ["postmortem-culture", "monitoring"]}),
    ("storm", {"sfia": ["strategy", "data"], "sfia_level": "practitioner", "acm": ["DS", "SE", "SP"], "bloom": "analyze", "sre": ["postmortem-culture", "monitoring"]}),
    ("wayfinder", {"sfia": ["strategy", "data"], "sfia_level": "practitioner", "acm": ["DS", "SE", "SP"], "bloom": "analyze", "sre": ["postmortem-culture", "monitoring"]}),
    ("chief", {"sfia": ["strategy", "data"], "sfia_level": "practitioner", "acm": ["DS", "SE", "SP"], "bloom": "analyze", "sre": ["postmortem-culture", "monitoring"]}),
    ("loop", {"sfia": ["strategy", "data"], "sfia_level": "practitioner", "acm": ["DS", "SE", "SP"], "bloom": "analyze", "sre": ["postmortem-culture", "monitoring"]}),
    ("retro", {"sfia": ["strategy", "data"], "sfia_level": "practitioner", "acm": ["DS", "SE", "SP"], "bloom": "analyze", "sre": ["postmortem-culture", "monitoring"]}),
    ("handoff", {"sfia": ["strategy", "data"], "sfia_level": "practitioner", "acm": ["DS", "SE", "SP"], "bloom": "analyze", "sre": ["postmortem-culture", "monitoring"]}),
    # Film/Creative
    ("film", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("davinci", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("resolve", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("video", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-media", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-template", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-publish", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-world", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-software", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-simulation", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-capability", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-starlight", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-site", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-rocket", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-nasa", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-apod", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-arxiv", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-mission", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-social", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-space", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-thumbnail", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-waitlist", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-swarm", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-payment", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-agentic", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-arcanea", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-cosmic", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-frankx", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-explain", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-claim", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-coding", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    ("sl-skill", {"sfia": ["ux", "development"], "sfia_level": "practitioner", "acm": ["GV", "HCI", "SE", "PBD"], "bloom": "create", "sre": ["release-engineering", "simplicity"]}),
    # Data/AI (md-ai, md-data, fm-ai, md-cyber, md-tech)
    ("md-ai", {"sfia": ["data", "ai", "security"], "sfia_level": "senior", "acm": ["DS", "IS", "CY", "IM"], "bloom": "evaluate", "sre": ["monitoring", "incident-response", "capacity-planning"]}),
    ("md-data", {"sfia": ["data", "ai", "security"], "sfia_level": "senior", "acm": ["DS", "IS", "CY", "IM"], "bloom": "evaluate", "sre": ["monitoring", "incident-response", "capacity-planning"]}),
    ("fm-ai", {"sfia": ["data", "ai", "security"], "sfia_level": "senior", "acm": ["DS", "IS", "CY", "IM"], "bloom": "evaluate", "sre": ["monitoring", "incident-response", "capacity-planning"]}),
    ("md-cyber", {"sfia": ["data", "ai", "security"], "sfia_level": "senior", "acm": ["DS", "IS", "CY", "IM"], "bloom": "evaluate", "sre": ["monitoring", "incident-response", "capacity-planning"]}),
    ("md-tech", {"sfia": ["data", "ai", "security"], "sfia_level": "senior", "acm": ["DS", "IS", "CY", "IM"], "bloom": "evaluate", "sre": ["monitoring", "incident-response", "capacity-planning"]}),
    # Learning/Teaching
    ("teach", {"sfia": ["learning", "development"], "sfia_level": "practitioner", "acm": ["SE", "SDF", "SP"], "bloom": "understand", "sre": ["toil-reduction", "automation"]}),
    ("scaffold", {"sfia": ["learning", "development"], "sfia_level": "practitioner", "acm": ["SE", "SDF", "SP"], "bloom": "understand", "sre": ["toil-reduction", "automation"]}),
    ("lw-", {"sfia": ["learning", "development"], "sfia_level": "practitioner", "acm": ["SE", "SDF", "SP"], "bloom": "understand", "sre": ["toil-reduction", "automation"]}),
    # Writing/Communication
    ("writing", {"sfia": ["management", "learning"], "sfia_level": "practitioner", "acm": ["SP", "SE"], "bloom": "create", "sre": ["postmortem-culture"]}),
    # Negotiation/Decision (fm-*, ls-*)
    # Default fallback
    ("default", {"sfia": ["development"], "sfia_level": "practitioner", "acm": ["SE"], "bloom": "apply", "sre": ["automation"]}),
]

def match_tags(dirname: str) -> Dict:
    """Match directory name to tag rules by prefix."""
    for prefix, tags in TAG_RULES:
        if dirname.startswith(prefix):
            return tags
    return TAG_RULES[-1][1]  # default

def parse_skill_file(filepath: Path) -> tuple:
    """Parse SKILL.md into frontmatter and content."""
    content = filepath.read_text(encoding='utf-8')
    if content.startswith('---'):
        parts = content.split('---', 2)
        if len(parts) >= 3:
            frontmatter_raw = parts[1]
            body = parts[2]
            
            # Fix unquoted description with colons before YAML parsing
            # Process line by line to handle description field properly
            lines = frontmatter_raw.split('\n')
            fixed_lines = []
            for line in lines:
                stripped = line.lstrip()
                # Match description: <value> where value is not already quoted
                if stripped.startswith('description:'):
                    # Extract the key and value properly handling leading whitespace
                    indent = line[:len(line) - len(stripped)]
                    # Split on first colon after 'description'
                    key_part, _, value_part = stripped.partition(':')
                    value = value_part.strip()
                    # If value contains colon and isn't already quoted or a YAML block scalar
                    if ':' in value and not (value.startswith('"') or value.startswith("'") or value.startswith('|')):
                        # Escape any existing quotes
                        value = value.replace('"', '\\"')
                        fixed_lines.append(f'{indent}{key_part}: "{value}"')
                    else:
                        fixed_lines.append(line)
                else:
                    fixed_lines.append(line)
            
            frontmatter_raw = '\n'.join(fixed_lines)
            frontmatter = yaml.safe_load(frontmatter_raw)
            return frontmatter, body
    return {}, content

def write_skill_file(filepath: Path, frontmatter: dict, body: str):
    """Write SKILL.md with updated frontmatter."""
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
            val = frontmatter[key]
            if isinstance(val, list):
                if val:
                    lines.append(f"{key}:")
                    for item in val:
                        lines.append(f"  - {item}")
            elif isinstance(val, str):
                if val:
                    val = val.strip()
                    if '\n' in val:
                        lines.append(f"{key}: |")
                        for line in val.split('\n'):
                            lines.append(f"  {line}")
                    else:
                        lines.append(f"{key}: {val}")
            else:
                lines.append(f"{key}: {val}")
    lines.append('---')
    lines.append(body.lstrip('\n'))
    
    filepath.write_text('\n'.join(lines), encoding='utf-8')

def main():
    skill_dirs = [d for d in SKILLS_DIR.iterdir() if d.is_dir() and not d.name.startswith('_') and not d.name.startswith('.')]
    
    print(f"Found {len(skill_dirs)} skill directories")
    
    updated = 0
    skipped = 0
    errors = 0
    
    for skill_dir in skill_dirs:
        skill_file = skill_dir / "SKILL.md"
        if not skill_file.exists():
            continue
        
        try:
            frontmatter, body = parse_skill_file(skill_file)
            
            # Skip if already has new metadata (idempotent)
            if frontmatter.get('sfia_categories'):
                skipped += 1
                continue
            
            # Get tags for this skill
            tags = match_tags(skill_dir.name)
            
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
    
    print(f"\nDone! Updated: {updated}, Skipped: {skipped}, Errors: {errors}")

if __name__ == "__main__":
    main()