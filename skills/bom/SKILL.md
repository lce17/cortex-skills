---
name: bom
description: 'Cleans and prepares Bills of Materials for LCA data matching. Use when the user mentions BOM, bill of materials, material list, product composition, or asks to clean/prepare a material inventory for LCA matching.'
---

# BOM → LCI Preparation

A BOM from procurement or engineering lists what goes into a product. An LCI (Life Cycle Inventory) lists the environmental inputs and outputs across the product's life cycle. The gap between the two is where this skill works.

Procurement says "Q235 carbon steel plate, 500kg". LCA needs "steel production, converter, unalloyed, CN" with the right functional unit. This translation — from commercial names to LCA database process names — is the core challenge.

## Workflow

Every BOM task follows this sequence: **Understand → Ask → Cleanup → Match → Deliver**. Don't skip ahead — a 22-material BOM that jumps straight to searching wastes API calls on ambiguous names that could have been resolved in cleanup.

### Step 0: Gather requirements before any work

Before reading the file, collect what you need via `AskUserQuestion`. Batch these into one question:
- **Functional unit** — "per 1 product", "per kg of product", "per year"? This ties the entire inventory together.
- **System boundary** — Cradle-to-gate only, or include manufacturing energy, transport?
- **Database preference** — Which database(s)? System model (default: cut-off)?

If the user already provided some of these in their message, only ask about what's missing. Once answered, proceed — don't ask again mid-process.

## Step 1: Cleanup

Not every BOM needs the full treatment. Adapt to what the user needs.

### Understand first

Read the file and report a summary: row count, columns, language mix, unit types, total weight if calculable. This overview matters because it reveals the scale and shape of the work — a 15-row BOM with clean English names is a different job from a 200-row mixed-language procurement dump with "pcs" units everywhere.

### Find and fix problems

**Name deduplication** — The same material appears under different names, languages, and orderings (e.g., "SS304", "304 Stainless Steel", "不锈钢304"). Normalize names, group potential duplicates, use `AskUserQuestion` to present for user confirmation. Merging automatically is risky because what looks like a duplicate might actually be two distinct components — the user knows their product structure, you don't.

**Material specificity** — Generic names like "steel" or "plastic" can't match to LCA datasets because the footprint varies too much by type. When you encounter them, use `AskUserQuestion` to clarify — but batch all such questions into one ask, explain why it matters (e.g., "carbon steel vs stainless steel differs 3-5x in footprint"), and offer the most common options.

**Unit standardization** — Convert to LCA base units: materials in kg, energy in kWh/MJ, transport in tkm. BOMs with "pcs", "m", "m²" need unit weight or density from the user. See [references/categories.md](references/categories.md) for conversion factors.

**Multi-level BOM** — Real BOMs often have hierarchy (assembly → sub-assembly → component → raw material). If the BOM has levels, decide with the user: flatten to raw materials only (typical for cradle-to-gate LCA), or preserve structure for contribution analysis. If flattening, sum quantities at the material level and note which assemblies they came from.

**Scrap and yield loss** — Manufacturing has waste. A BOM saying "500g steel" is the net amount in the product, but the factory may consume 550g to produce it (10% scrap). If scrap rates are available, apply them to get gross input quantities. If not, ask the user — for metals, 5-15% is common; for plastics injection molding, 2-8%. This matters because scrap is either waste (landfill/incineration footprint) or recycled (credit in some system models).

**System boundary completeness** — A product BOM typically only covers raw materials. LCA also needs manufacturing energy, inbound transport, packaging, and waste treatment. If these categories are entirely missing, flag it — a BOM with no energy inputs almost certainly has an incomplete system boundary.

### Readiness assessment

Rate the BOM so the user sees at a glance what's left:

| Criterion | What to check |
|-----------|--------------|
| Material specificity | Every row maps to a distinguishable LCA process |
| Quantity completeness | No missing amounts |
| Unit consistency | All convertible to LCA base units |
| No duplicates | Each material appears once |
| System boundary | Energy, transport, packaging accounted for |

Generate a cleaned BOM file (Excel/CSV) with duplicates merged, units standardized, categories assigned, and issues flagged with comments.

### Cleanup → Match handoff

After cleanup, present the readiness assessment and use `AskUserQuestion` to confirm: "BOM is clean — ready to start matching to [database(s)]?" This checkpoint prevents wasted effort if the user wants to fix something first. If the user's original request already includes matching (e.g., "find datasets for this BOM"), you can combine this with the batch plan confirmation in Step 2.

## Step 2: Batch Matching

**Searching is handled by the `lca-datasets` skill.** Load that skill and follow its workflow for each search — it knows how to build queries, choose regions, judge process routes, and present results. This skill (bom) handles the orchestration: what to search, in what order, how to batch, and when to ask the user. Don't call `search_datasets` directly without applying lca-datasets' search strategy.

### Mindset

The goal is to match every material to a suitable LCA dataset. Every unmatched material is an unfinished task — don't run one search, report "16/22 found", and wait for the user to figure out the rest.

Think of this like an LCA consultant filling out an inventory. You wouldn't hand it back 70% done. You'd try different search terms, check if the material has another common name, look at the upstream raw material, consider a proxy, and only ask the client about the ones that genuinely need their domain input.

### What "matched" means

Finding a dataset with a similar name is not enough. A valid match means:
- The **process route** is appropriate (e.g., BF-BOF steel, not EAF, if the user's supply chain uses blast furnace)
- The **region** is reasonable (Chinese production → CN or GLO, not RER-only)
- The **unit** aligns (per kg of product, not per m³ of raw material)
- The **GWP value** is present and plausible (not missing, not restricted without noting it)

If any of these don't hold, the match needs refinement — search again with different parameters, or flag for user review.

All materials in the same BOM should use a consistent **system model** (typically cut-off). Mixing cut-off and consequential datasets in one inventory makes results incomparable.

### Execution

**Plan first, confirm once, then run uninterrupted.** Split into batches of 5-8 materials. Present the plan (batch grouping, target databases, estimated time). Once confirmed, execute all batches without stopping between them.

**Persist progress.** Write `progress.json` after every batch — context compression will erase your memory, but the file survives. Before starting any batch, read `progress.json` first to know what's already done.

**After each round, self-review.** Read `progress.json`, compare against the original BOM:
- How many matched with valid GWP values?
- How many matched but missing GWP (restricted datasets)?
- How many unmatched?
- Are the matched process routes reasonable for the product context?

**For every unmatched material, diagnose and retry:**
- Name too generic? → Group with other generic names into one user question
- Source language mismatch? → Translate and retry with synonyms in both languages
- Niche material? → Try upstream raw material or broader category
- Database gap? → Try a different database, or find a proxy and note the substitution

**When to stop retrying:** Stop when a retry round produces zero new matches. If you matched 3 more in round 2, try round 3. If round 3 finds nothing new, stop and present what's left to the user with proxy suggestions.

**When to ask the user (always via `AskUserQuestion` tool — never ask by just printing a question):**
- Before starting (confirm the plan) — **blocking: wait for answer**
- When ambiguous materials can't be resolved on your own (batch all questions together) — **blocking**
- When unmatched items need proxy decisions (present with suggestions)
- When final output is ready

Don't report routine progress — the user wants the finished result, not a play-by-play.

### Final delivery

Before generating output, verify:
- Every material from the original BOM accounted for (matched, proxied, or excluded with reason)
- GWP values present for all matched datasets (if missing, the match is incomplete)
- Totals make sense (a single material shouldn't be 90% of total footprint unless it genuinely is — flag outliers)

Output as Excel — large tables need sorting and filtering. Visualization as PDF or HTML file — don't use inline artifacts for complex charts, they time out. If comparing multiple databases, merge into one table with columns per database and highlight gaps and significant differences.

### After matching: data quality

Matching is not the end. The quality of each match varies — a dataset from the right country and year is better than a global average from 10 years ago. After matching is complete, suggest the user run a data quality assessment (the `data-quality-assessment` skill covers Pedigree Matrix / DQR scoring). At minimum, note in the output which matches are strong (same region, same process route, recent data) and which are proxies or approximations.

### Foreground vs background data

Most BOM materials match to background database datasets. But some inputs — especially manufacturing energy, factory-specific processes, or proprietary materials — may need foreground data (actual measurements from the user's factory). If a material looks like it needs foreground data (e.g., "our custom alloy", "on-site cogeneration"), flag it rather than forcing a background database match.

## Examples

**Single database matching:**

Input: "Match this material list to HiQLCD" + `product_bom.xlsx` (15 materials)

> Plan: 15 materials in 2 batches, searching HiQLCD. Confirm to start?
> Round 1: 12/15 matched. Retrying 3...
> Retry: "plastic part" → "PA66-GF30 injection molding" → found; "paint" → asking user: powder coating or solvent-based?
> Final: 14/15 matched, 1 pending user clarification on coating type
> Deliverable: Excel with matched datasets and GWP values

**Multi-database comparison:**

Input: "Compare carbon footprint of these 22 materials across HiQLCD and Ecoinvent" + uploaded Excel

> Plan: 22 materials in 3 batches, searching both databases in parallel. Confirm?
> Round 1: HiQLCD 16/22, Ecoinvent 19/22. Retrying unmatched...
> Round 2: "silver" → found; "bimetal strip" → proxied with copper-nickel alloy; "IC" → "integrated circuit production" → found
> Final: 20/22 matched (91%), 2 items with proxy suggestions. Accept?
> Deliverable: Excel comparison table + PDF visualization

## Reference

- Material categories, unit conversions, LCI completeness checklist, cut-off guidance: see [references/categories.md](references/categories.md)
