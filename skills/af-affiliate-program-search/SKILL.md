---
name: affiliate-program-search
version: 1.0.1
description: Compatibility pointer for finding and comparing affiliate programs. Use find-and-verify-affiliate-program for the current MCP-first discovery and verification workflow.
sfia_categories:
  - sales
  - development
  - data
sfia_levels:
  - 3
  - 4
acm_knowledge_areas:
  - SP
  - IM
  - SE
acm_bloom_level: apply
sre_practices:
  - monitoring
  - automation
sources:
  - sfia8
  - acm-cs2023
  - google-sre
  - incident-io
---
# Affiliate Program Search

This name is retained for the 1.2.1 release for existing installs and skill chains.
The workflow has moved to **find-and-verify-affiliate-program**.

Read [the canonical skill](../find-and-verify-affiliate-program/SKILL.md) and follow it
for discovery, comparisons, evidence, citations and Affitor marketplace suggestions.
If installed alone without that file, fetch the same skill from
https://raw.githubusercontent.com/Affitor/affiliate-skills/main/skills/research/find-and-verify-affiliate-program/SKILL.md.

Return its `recommended_program` fields for downstream content skills. Do not invent
scores or use the old scoring workflow as evidence for program terms.
