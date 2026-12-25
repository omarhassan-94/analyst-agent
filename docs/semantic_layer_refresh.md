# Keeping the semantic layer fresh: design proposal

Status: proposal, nothing below is built yet. Written 2026-12-23.

## 1. The problem

The agent's knowledge of each dataset is a snapshot. Today a new dataset needs a person to: add an entry to `knowledge.DOMAINS` in code, add its ID to `.env`, run `scripts/profile_domain.py` and `scripts/build_domain_knowledge.py`, hand-write `domain.md`, `glossary.md`, `quirks.md`, `playbooks.md` (every number in them checked against Fabric), set the sales `coverage`, and build test questions. When a model changes (a column renamed, a table added, new data loaded), nothing notices: the agent keeps briefing the writer with columns that no longer exist, and learned lessons and remembered answers silently go stale.

In deployment, models will appear and change all the time. We need a routine that finds the changes, refreshes what can be refreshed safely, and puts a person in the loop for what cannot.

## 2. What we verified about Fabric (2026-12-23)

- `DiscoverArtifacts` works but is a **search**, not a list: `searchQuery` is required and may not be empty. It returns name, ID, workspace, type and `lastOpenedUtc`. It does **not** return a last-modified date, so we cannot ask "what changed since yesterday". Change detection must compare schemas ourselves.
- `GetSemanticModelSchema` (tables, columns, types, measures, relationships) is what our schema notes are already generated from.
- The MCP tools only see what the signed-in account can open. The token is a per-user refresh token (`~/.analyst-agent/refresh_token`).
- Not yet verified: how many models a real workspace returns per search, rate limits, and whether the schema comes back in a stable order (we sort before hashing, so order should not matter).
- Full enumeration is more reliable through Fabric's REST API (list semantic models per workspace). That needs a service principal with workspace access. Open decision 1 below.

## 3. Proposed way of working

Four stages, run on a schedule and on demand.

### Stage 1: Discover (nightly)
List the models in the configured workspaces (REST API if we get a service principal, otherwise repeated `DiscoverArtifacts` searches with broad terms and de-duplication by ID). Compare with the registry. Each model is one of: **known**, **new** (not in the registry) or **gone** (in the registry, not returned). A new model becomes a *candidate*: it is recorded and shown in the page's review panel, but it is **never routable** until someone approves it. A gone model is marked unavailable, not deleted.

### Stage 2: Detect change (nightly, cheap)
For every known model, pull the schema and compute two fingerprints:
- **Schema fingerprint**: a hash of the sorted tables, columns with types, measures and relationships. One call per model.
- **Data fingerprint** (weekly, or on demand): row counts per table, the min and max of each date column, distinct counts of low-cardinality columns. It catches "same schema, new data" (new year loaded, coverage moved).

If the schema fingerprint differs, store a **diff**: added / removed / type-changed columns, measures and relationships, plus likely renames (same table and type, similar name). The previous snapshot is kept as `knowledge/domains/<d>/history/<date>.json`.

Extra trigger: if "column does not exist" errors for one dataset exceed a threshold in the run log, force an immediate check of that dataset. Drift will often show up in failures before the nightly job runs.

### Stage 3: Refresh in two tiers
- **Tier A, mechanical and automatic** (nothing here involves judgement): regenerate `schema.md`, `schema_index.json`, the typed Date-columns section, and sales `coverage` from the new schema and data fingerprint.
- **Tier B, written knowledge, needs a human**: `domain.md` (including control totals), `glossary.md`, `quirks.md`, `playbooks.md`. A model drafts proposed changes from the diff and the profile, and writes them to `knowledge/_pending/<dataset>/<date>/` together with the verification queries it ran and their results. The person reviews in the page ("Review: 3 changes for Contoso") and approves, edits or rejects. Nothing in Tier B goes live unreviewed, because auto-written notes can be wrong (the lesson writer once stated a false cause with confidence, and every number in the current notes was verified by hand for the same reason). Control totals are never overwritten automatically: if the data fingerprint moved, they are flagged **stale** and the agent is told not to reconcile against them until they are re-verified.

### Stage 4: Gate and invalidate
- **Gate.** After a refresh, run that dataset's regression questions. The new knowledge is promoted only if the pass rate is no worse than before (tolerance set per dataset). Otherwise it stays pending and the previous version keeps serving.
- **Version stamp.** Every lesson and remembered answer carries the schema fingerprint it was learned under. When the fingerprint changes, entries that mention a removed or renamed column are retired (kept for audit, `active: false`). Others are kept but marked *unverified* until used successfully once.
- **New datasets** have no gold answers. Bootstrap a small suite automatically: row counts, the sum of each numeric measure column, and sums by the top few dimensions, with gold computed by direct DAX. A person adds business questions over time. Until a dataset has a suite, it stays candidate-only.

## 4. Registry change needed first

`knowledge.DOMAINS` is hard-coded and datasets are found through per-dataset keys in `.env`. Move each dataset to a manifest, `knowledge/domains/<d>/manifest.json`: title, blurb, Fabric item ID, workspace, sales coverage, extra columns, status (`candidate`, `live`, `unavailable`), schema fingerprint, last checked. The code reads the manifests at startup. This is the one structural change everything else depends on.

## 5. Things that will not be fixed by refreshing

- **The writer.** It was fine-tuned on AdventureWorks-style schemas. On the unfamiliar Contoso shape it scores lower (83% against 93% on the same type of benchmark), and a genuinely new schema will do worse until measured. Each new dataset should get a measured score from the benchmark generator, and the guardrails already in place (typed conditions, the pre-run check for invented columns) are what protect it in the meantime. If new datasets are frequent, plan periodic retraining.
- **Business meaning.** A refresh can tell us a column was added, not what it means. That is exactly why Tier B has a person in it.
- **Permissions.** The agent can only describe models the account can open. A scheduled job running as a personal token will break when that token expires.

## 6. Phasing

| Phase | Deliverable | Result |
|---|---|---|
| 0 | Manifests; code reads them instead of the hard-coded list | Adding a dataset no longer means editing code |
| 1 | Fingerprint and diff script (manual run), snapshots in `history/` | "What changed in this model?" has an answer |
| 2 | Tier A auto-regeneration; invalidate stale lessons and cached answers by fingerprint | Schema drift stops causing silent failures |
| 3 | Discovery and the review panel with Tier B drafts | New models appear as candidates; a person approves |
| 4 | Regression gate and bootstrap suite for new datasets | Promotion is measured, not trusted |
| 5 | Scheduler (nightly fingerprint, weekly profile) and the failure-triggered check | Runs without being asked |

Phases 0 to 2 are the part with the most value and the least risk. Phase 3 onward is where the review workflow matters.

## 7. Decisions needed

1. **Enumeration:** create a service principal with read access to the workspaces (reliable listing, runs unattended), or stay on the personal token and `DiscoverArtifacts` searches (no setup, but incomplete and tied to one person's access)?
2. **Who approves Tier B changes**, and is one approver enough?
3. **Scheduler:** a local job (launchd/cron) while this runs on one machine, or a hosted scheduler once it is deployed?
4. **Scope:** which workspaces are scanned. A new model should never become routable just because it exists.
5. **Gate strictness:** may a refresh be promoted with a slightly lower pass rate if the person approves, or is it blocked outright?

## 8. Risks

| Risk | Mitigation |
|---|---|
| A rename looks like a removal plus an addition, and the agent's old knowledge breaks | Rename heuristic in the diff; retire, do not delete; gate before promotion |
| Auto-drafted notes contain a wrong claim | Tier B always needs approval; drafts carry the queries that back each claim |
| Fingerprint is too sensitive (cosmetic changes trigger refreshes) | Hash only tables, columns, types, measure names and relationships; ignore descriptions and formatting |
| Nightly job fails silently | Each run writes a status record shown in the page; a missed run is itself a warning |
| Refresh cost | Nightly stage is one schema call per model; profiling and drafting only on a diff |
