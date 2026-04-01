---
name: querying-lca-datasets
description: 'Search and present LCA emission factors for one or a few materials in conversation. Triggers when user asks about a specific material, product, GWP, carbon footprint, emission factor, or dataset comparison — quick conversational lookup. Does NOT trigger for batch material lists, BOM, or inventory matching (use matching-bom instead).'
---

# LCA Dataset Queries

GWP reference values in this skill are for internal judgment and expert commentary only — MUST NOT be entered into result tables. Table GWP values must come from tool results only.

## Core Framework

On receiving a query, assess which dimensions need clarification before searching:

```
User query → [1.Production route] → [2.Geography] → [3.Functional unit] → [4.Time] → [5.System model] → mcp__cortex__search_lca_datasets
```

Ask at most 1–2 dimensions; use defaults for the rest.

| Dimension | When to guide | When to skip |
|-----------|--------------|-------------|
| Production route | Multiple routes with GWP difference >2x | User specified a process, or only one mainstream route |
| Geography | High regional sensitivity (electricity, electrolytic aluminum) | Low sensitivity (commodity plastics), use GLO |
| Functional unit | User's expected unit doesn't match database and can't be converted | Units match, or note conversion in results |
| Time | Don't ask, default to latest version | Note timeliness for fast-changing sectors |
| System model | Don't ask, default to cut-off | Mention when user references consequential |

Material reference tables (routes, search terms, GWP ranges): see [materials.md](materials.md)

### When guidance is not needed

Skip to `mcp__cortex__search_lca_datasets` when user provides: specific material names (304 stainless, HDPE, PA66-GF30), specific processes (EAF, injection molding), database references (Ecoinvent 3.12), CAS numbers, alloy grades, or says "just search."

## Guided Interaction

Like a colleague suggesting, not a form to fill:

1. **Explain the difference before offering options** — e.g. "Steel BOF vs EAF: 3–5x emission difference, which route?"
2. **Give professional recommendations** — "If unsure, suggest BOF — 90% of China's capacity."
3. **Always offer "search both / not sure"** — don't force a choice.
4. **Max 2 dimensions per question.**

## Presenting Results

After search, call `mcp__cortex__lookup_lca_datasets` to fill in links, then present as table:

| Column | Notes |
|--------|-------|
| Name | Hyperlinked using link from lookup |
| Region | |
| Unit | |
| GWP100 | From tool results; "—" if empty; "Licensed" if restricted |
| Source | Database + version |

Follow with brief commentary on process match quality, regional applicability, proxy suggestions.

Not every interaction needs search→present. Pure guidance, pure consultation — adapt. For batch matching, use matching-bom.

## Examples

**Example 1: Guidance needed**

Input: `Find carbon footprint data for aluminum`

→ AskUserQuestion: "Primary vs recycled aluminum — ~10x emission difference. Which do you need?"
Options: Primary / Recycled / Search both
→ User picks "Primary" → search → lookup → table

**Example 2: Direct search**

Input: `Search HDPE emission factors`

→ Single route, search directly → lookup → table:

| Name | Region | Unit | GWP100 | Source |
|------|--------|------|--------|--------|
| [polyethylene, HDPE, granulate](link) | GLO | kg | 1.89 | Ecoinvent 3.12.0 |
| [HDPE, suspension](link) | CN | kg | 2.15 | HiQLCD 1.4.0 |

Commentary: GLO is global average, CN is China-local — recommend HiQLCD for China-manufactured products. (GWP values in examples are approximate.)

**Example 3: Pure consultation**

Input: `What's the difference between Ecoinvent and HiQLCD?`

→ No search needed, answer from domain knowledge.

## References

- **Material reference tables** (routes, search terms, GWP ranges, regional sensitivity, unit conversions): see [materials.md](materials.md)
- **Search strategy** (query construction, synonym expansion, zero-result troubleshooting): see [search-strategy.md](search-strategy.md)
- **Regulatory constraints** (when user mentions CBAM, PEF, ISO 14067, GHG Protocol, or asks about compliance): see [regulations.md](regulations.md)
