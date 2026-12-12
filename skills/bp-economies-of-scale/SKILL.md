---
name: economies-of-scale
version: 1.0.0
description: Analyze cost advantages from scale. Use for understanding cost structure and competitive positioning.
sfia_categories:
  - strategy
  - management
  - governance
sfia_levels:
  - 5
  - 6
acm_knowledge_areas:
  - SP
  - SE
  - CS
acm_bloom_level: evaluate
sre_practices:
  - capacity-planning
  - error-budgets
  - postmortem-culture
sources:
  - sfia8
  - acm-cs2023
  - google-sre
  - incident-io
---
# Economies of Scale

## Metadata
- **Name**: economies-of-scale
- **Description**: Scale advantage and cost curve analysis
- **Triggers**: economies of scale, scale advantage, cost curve, experience curve

## Instructions

Analyze economies of scale for $ARGUMENTS.

## Framework

### Types of Scale Economies

| Type | Description | Example |
|------|-------------|---------|
| **Purchasing** | Volume discounts | Bulk buying |
| **Technical** | Fixed cost leverage | R&D spread |
| **Financial** | Lower cost of capital | Cheaper debt |
| **Managerial** | Specialization | Expert teams |
| **Marketing** | Brand leverage | Ad spend efficiency |

### Experience Curve

```
Cost
 │╲
 │ ╲
 │  ╲
 │   ╲___
 │      ╲___
 │         ╲___
 └───────────── Volume
```

## Output

```
## Economies of Scale: [Business/Product]

### Cost Curve Analysis

| Volume | Unit Cost | Savings | Source |
|--------|-----------|---------|--------|
| 100K | $10.00 | - | Baseline |
| 500K | $7.50 | 25% | Purchasing |
| 1M | $6.00 | 40% | Technical |
| 5M | $4.50 | 55% | Full scale |

### Scale Advantages

1. **Purchasing Power**: [Analysis]
2. **Fixed Cost Leverage**: [Analysis]
3. **Network Effects**: [Analysis]

### Competitive Implications

- **Barrier to entry**: [Analysis]
- **Cost leadership**: [Analysis]
- **Minimum efficient scale**: [Analysis]

### Recommendations

1. [Recommendation 1]
2. [Recommendation 2]
```

## Tips
- Identify minimum efficient scale
- Consider diseconomies of scale
- Factor in flexibility trade-offs
