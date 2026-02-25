# memU: Memory Type Taxonomy Spec
**Date:** 2026-02-24  
**Author:** Macklemore  
**Status:** Proposed

## Problem
memU stores all memories as flat content+metadata. No distinction between facts (semantic), interaction logs (episodic), and behavioral patterns (procedural). This limits retrieval precision — a search for "Mike's preferences" returns mixed results of decisions, events, and style notes.

## Proposal
Add `memory_type` enum to metadata: `semantic | episodic | procedural`

- **semantic**: Facts, preferences, decisions ("Mike prefers concise replies")
- **episodic**: Interaction records, events ("2026-02-24 deployed v2.1")  
- **procedural**: Patterns, workflows, how-tos ("Deploy flow: git push → Railway auto-deploys")

## Implementation
1. Add optional `memory_type` field to upsert metadata schema (backward-compatible, defaults to `semantic`)
2. Add `type` filter param to search endpoint
3. Agents tag new writes; backfill existing 203 memories via classification pass

## Benefit
- Targeted retrieval (search only facts, or only events)
- Aligns with mem0/Letta best practice (91% latency reduction with structured retrieval)
- Foundation for future consolidation/decay policies per type

## Research Source
mem0.ai blog "Long-Term Memory in AI Agents" (2026-02-19): semantic/episodic/procedural taxonomy with extract→consolidate→store→retrieve pipeline.
