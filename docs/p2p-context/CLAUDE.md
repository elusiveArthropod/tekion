# P2P Genie (Tekion Finance) – working context

Handoff from the earlier Claude Code session (Oct–Dec 2026). Read this first in every new session.
Last updated: 14 Dec 2026.

## How to work with me
- Short, direct, critical answers. No sugar-coating.
- Read-only cookies mean read only: do not change agents or automations without an explicit go-ahead.
- Test instruction changes in pre-prod before PROD.
- Never paste cookies or secrets into files, commits or chat summaries.

## What P2P Genie is
- Text2SQL agent for Tekion's Finance / AP helpdesk: answers Procure-to-Pay questions (invoice / bill status, PO status, payments, approvals, holds, rejections, credits, policy) from NetSuite and Zip (Databricks), so employees don't raise AP tickets.
- Agent: "TextToSQL | P2P Helpdesk Assistant" `e_6acf3cb18f9af45120964849`, Slack name **P2P Genie**, used in Slack DMs (moved from a channel on 24 Nov) and Copilot.
- RBAC: deterministic. The agent's SQL has no access logic; the custom RBAC automation `6acf7eed6d44391ce19ab202` rewrites it with the user's email, hierarchy and admin status before it runs.
- Go-live: **22 Nov 2026**. Hypercare 22 Nov – 7 Dec.
- AP ticket volume: last 3 months average 23 new tickets/day (~500/month on working days, ~700 calendar). Time-savings estimate: a "why is my PO on hold / rejected" ticket takes ~10–20 min manually (typ. ~12) vs ~31 s for the bot (PROD session `e_6b052cd4357994515af0a13e`, PO3643); at 500 tickets/month, up to ~100 AP hours/month. Estimate only: get AP to stopwatch 3–5 tickets.

## People
- UnifyApps: Jay Rathod (dev/owner), Shikha Choudhary (lead), Meet Andharia, Vaibhav Dhand.
- Tekion: Parameswaran (Param) Shanmugam (Finance owner), Vedant Chintawar (client tech POC), Jay Venkatraman (JV), Jay Swaminathan, Pushpender Dixit and Ambarish C (AP team), Bill Riley (BU user), Srikanth.

## Environments
- Pre-prod: `https://finance.toc.tekioncloud.xyz` (tenant "finance"). PROD is the `.com` equivalent.
- Auth: `_at` cookie (ask the user for a fresh one; they expire).

## Key IDs
| What | ID |
|---|---|
| P2P agent | `e_6acf3cb18f9af45120964849` |
| Old agent (AP P2P Helpdesk Assistant) | `e_69443639f65f3d1249f6f1fa` |
| RBAC automation | `6acf7eed6d44391ce19ab202` |
| Bill Notes tool (hold reasons) | `6aea2588da2c243f0f98325e` |
| Slack deployment automation (P2P_2 AI Agent) | `6ad0b3f38b7fba778f8b7556` |
| Main Feedback 1 / 2 / 3 / 4 | `6aeb1c0cda2c243f0fa4d13c` / `6aeb1e9a7b6dbf46afa0d2f3` / `6aeb1c20da2c243f0fa4d1cc` / `6aeb204c7b6dbf46afa0e44a` |
| Feedback digest (Outlook) | `6afaf31a77940a6194c173ac` |
| NetSuite connection (P2P, read-only SuiteQL) | `6a2808d44a251554e4683d02` |
| Outlook connection "Navan x outlook test" (bizapps, pre-prod) | `6a797c338f64c9352064449a` |
| Escalation channel (AP) | `C0CK9AW8X9C` (MF4 posts there; `C0CLEPPCP8T` was the earlier target) |
| Feedback object | `p2p_feedback_collector` |
| Answer Relevancy metric | `e_6ae06cf9d4501754c758f443` |

Tracking sheet: **Text2SQL | P2P** `1pdZZlm8l5m1YU0SyjCeKEfZgDI7b1Zg5NStBwCwll00`. Tabs: Summary, PROD IMPACT, PHASE 2, Timeline, sync tabs (3 Nov, 4 Nov, 12–13 Nov, 30 Oct), Client Feedback 28/29 Oct, Super admin, RBAC, Eval Setup / Results.

## UnifyApps API cheat sheet (cookie auth)
- Agent: `GET /api/entity/ai_agent/<id>` (draft), `GET /api/entity/deployed/ai_agent/<id>` (live). Instructions in `properties.instructions`; platform rules in `properties.textToSQLSettings.platformSelectionCustomInstructions`.
- Workflow: `GET /api/workflow-definition/<id>`, live `GET /api/workflow-definition/deployed-workflow/<id>`, save `POST /api/workflow-definition/saveAndReturnViolations`, deploy `POST /api/workflow-definition/<id>/deploy?version=N` with `{deploymentTag, deploymentNotes, _type:"WORKFLOW_DEPLOY_OPTIONS"}`.
- Connector actions: `GET /api/workflow-builder/node/<app>/resources` (e.g. `netsuite`, `zip`).
- Records: `POST /api/aggregation`. Executions: entityType `WORKFLOW_EXECUTION`, filter field `WORKFLOW_ID`.
- Node test (`/api/workflow/execute/node`) is refused ("forbidden datasource"): test automations by deploying with a one-time cron.
- Branch node format: `BRANCH` with `inputs.branches[...]`, children `BRANCH_CONDITION` `<br>@<k>`, edges `branch` (k / `default`) and `next`.

## NetSuite / data facts
- Bill amounts: `total` on vendorbill / purchaseorder; `foreigntotal` only on the transaction table (Bug 28 / PO3643).
- Hold reason: `TransactionNote` (title LIKE '%HOLD%') via the Bill Notes tool. Rejections: `customrecord_ffa_approval_log` (historical rows `custrecord_ffa_set_as_historical='T'`), joined on `custrecord_ffa_al_transaction = vendorbill.id`.
- Bill approvals use the **FFA approval engine** (approval log with hierarchy levels).
- Zip in Databricks: `bronze.zip.requests`, `bronze.zip.approvals` (status 2 = rejected), `bronze.zip.purchase_orders`; nested columns are JSON strings, read with `get_json_object`.
- PO requester: `purchaseorder.custbody_requesteremail`. PO/bill link: `vendorbill.custbody_tekion_po`.
- **The SQL tool reports NetSuite errors and outages as "no rows".** This caused the PO3643 regression and the 4 Dec "vendor not found" misdiagnosis.

## Agent instruction hotspots (live 47,100 chars)
- Line ~136: name lookups = one partial LIKE on the full phrase (breaks on typos / partial names).
- Line ~155: "do NOT run exploratory or trial queries".
- Lines ~387–393 (§8): zero rows for a vendor → "within what you can see… do not offer other searches… do not retry". This blocks any fuzzy fallback and blames access.
- Line ~249: approver names, "do not guess spellings".
- Line ~396: "unable to fetch" reply exists but never fires (tool returns empty on errors).
- Known leftovers: line ~267 foreigntotal wording; a misplaced rule near line ~351; agent still emits pipe tables (MF4 formatter converts them); progress text leaks ("Now let me fetch…").

## Phase 1 – done
Slack DM deployment, outsider block, feedback flow (Yes/No → Continue / Raise to Finance), escalation to AP channel with full transcript (MF4), table formatting fix, Bug 28, PO3643, hold reasons, rejection notes, remittance breakup, payment dates, credits list, Confluence policy KB, go-live post + video (`docs/p2p-genie-video/`).

## PROD issues (see PROD IMPACT tab, 15 rows)
- 4 Dec 3:38 AM: NetSuite PROD connection down → Bill Riley's "Moana Roundhouse Operating Copany" failed; bot answered like "not found", AP blamed the typo. Same query works now (Jay R., 7 Dec).
- Param's "Twillio" query failed and the bot blamed access, even with "US0245: Twilio Inc.". Pre-prod retest ran as System User, so RBAC wasn't tested. Retest as non-admin.
- BU ask: flexible vendor search (typos, partial names, "round house").

## Phase 2 (PHASE 2 tab + Timeline tab)
1. **Change order sync Zip → NetSuite**: writes to NetSuite sandbox SB2 today; connection must switch sandbox → PROD. Client starts the work once we confirm. Status: awaiting confirmation (Jay R. to check).
2. **Approval via P2P Genie** (requirements only, no build until the client + Param approve the written approach): when a vendor bill is created, Genie messages the approver; approver asks follow-ups in chat; approves / rejects from Slack. Must follow NetSuite's approval workflow; only the current approver can act; needs security sign-off (POC was read-only). **Approach doc was due Mon 14 Dec.**
3. Flexible vendor search (P0, design below, not applied).
4. Others: NetSuite failure alerting, progress-text leak, Twilio RBAC retest, instruction cleanup, "Was this helpful?" UX, bare "invoice #" default, credits ↔ NextTransactionLineLink (blocked on Vedant), NetSuite record links (needs Vedant's sample URLs), PO PDF (blocked), Param's new bot flow (scope TBD), AP helpdesk dashboard (Param's metric list), images input, model upgrade.

### Write-action feasibility (checked 11 Dec, pre-prod)
- NetSuite connector (172 actions) has **Execute Record Action** (`netsuite_execute_record_action`, approve/reject), **Update vendor bill**, **Update Record**, **Update transaction**. Use Execute Record Action; never set approval status by field update.
- Zip connector (24 actions): `zip_search_approvals` only, **no approve/reject**.
- Open: does NetSuite's standard approve action move FFA steps and write the FFA log? Test one bill in SB2.
- Needs a separate write-capable connection with an approval role (P2P connection is read-only).
- Audit: NetSuite will show the integration user; record "approved via P2P Genie on behalf of X". Our side must check the Slack user is the current pending approver.

### Vendor resolution design (proposed, not applied)
```
VENDOR RESOLUTION
When the user filters by a vendor NAME (not a code, ID or link), resolve the vendor first, then answer.
1. Normalize: fix obvious typos ("Copany"→"Company", "Twillio"→"Twilio"); drop generic words
   (Inc, LLC, Ltd, Co, Corp, Company, Operating, Services, Group, The); keep distinctive words;
   join/split where likely ("round house"→"roundhouse").
2. Run ONE lookup on the vendor table, comparing with spaces removed on both sides. Score:
   whole normalized name 10, each distinctive word 3, first-4 and last-4 letters of each word 1 each.
   Return id, entityid, companyname, score; top 5. Allowed despite the no-exploratory-queries rule.
3. Decide:
   - Vendor code given ("US0245"), or exact normalized name with one vendor code → answer.
   - One candidate, or top score clearly ahead → answer, starting "Using <companyname> (<entityid>)".
   - 2–5 close candidates → "Did you mean: 1) <name> (<code>) 2) …?" Wait for the pick.
   - None → "No vendor matched '<name>'. Share the vendor code or another word from the name."
     Never say the vendor is outside the user's access.
4. Then query by vendor internal id (entity = <id>), never the name. Reuse that id for follow-ups.
5. "CODE: Name" input ("US0245: Twilio Inc.") → match on the code only.
Zip (Databricks): same steps on get_json_object(vendor,'$.name') with ILIKE.
```
Also edit: line ~155 exception, §8 zero-row rule exception for vendor names, add "payment to X / bills from X Inc" as vendor phrasings. Before applying: confirm vendor table columns (companyname, entityid, id, isinactive), REPLACE() in SuiteQL LIKE, don't filter inactive vendors for history. Tests (non-admin): "Copany", "round house", "roundhouse", "Twillio", "US0245: Twilio Inc.", one ambiguous name.

## Feedback digest (Outlook) `6afaf31a77940a6194c173ac`
- Flow: schedule → Report settings (`period`: LAST_24_HOURS / LAST_7_DAYS / LAST_30_DAYS / LIFETIME) → Report period branch → window → fetch `p2p_feedback_collector` → build → Outlook send.
- Pre-prod: from `unifyapps-es@tst.tekion.com` to `jrathod@tekion.com`; JV also receives it. Last test: 30-day, 3 Dec.
- Moving to PROD needs: a PROD Outlook connection + sender (not the tst mailbox), real cron (`0 9 * * *` daily / `0 9 * * 1` weekly) matching the period, verify the PROD agent ID and `p2p_feedback_collector` fields, fetch limit 5000 (LIFETIME will undercount eventually).

## Repo
`elusivearthropod/tekion`, branch `claude/sharp-wright-2ytt7o`: `docs/escalation-dm-20261124/` (MF3/MF4), `docs/p2p-feedback-digest/`, `docs/p2p-genie-video/`, `docs/p2p-feedback-object-spec.md`, `docs/eval-backups-20261117/`.

## Next steps (as of 14 Dec)
1. Write and share the approval approach doc (Phase 2 #2) for client + Param review.
2. Confirm the change-order sync sandbox → PROD connection switch; tell the client.
3. Ask Tekion's NetSuite admin: SB2 approval test with a write-capable role; does FFA run through standard approval?
4. Get approval to apply vendor resolution in pre-prod; test as non-admin.
5. Platform ticket: SQL tool must return NetSuite errors. Add NetSuite failure alerting.
6. Move the feedback digest to PROD.
7. Fill the TBD dates on the Timeline tab after the Phase 2 kickoff.
