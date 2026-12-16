# ODYSSEY: Sentinel (alert monitoring agent for the Finance pre-prod platform)

Phase: 4 Build: flows tested, ALL PAUSED pending user review and the open gaps  ·  Started: 21 Nov 2026  ·  Last update: 7 Dec 2026

## Problem
Platform (pre-prod) failed-run alerts are posted to Slack every 5 minutes by an automation, plus a dashboard app; but someone still has to watch them. Nobody replies to the alerts. A missed failure has turned into client escalations. We want an agent that watches on its own: sees a failed run, understands it, checks whether it is expected or already reported, asks the product team when it is not, and follows up until it is handled.

## Goal and success criteria
- Goal: no distinct failure on the Finance pre-prod platform goes without a human decision, and known/expected failures stay silent.
- Success looks like: every new failure fingerprint gets a Slack thread with context and buttons within minutes; every thread gets an answer or an escalation; suppressed noise never pings anyone; the team trusts the channel enough to retire the old 5-minute feed.
- Out of scope (v1): Main pre-prod platform, prod, recovery detection from success runs, Atlas write-back.

## Constraints, dependencies, assumptions
- Finance tenant only (finance.toc.tekioncloud.xyz). Build access via the tenant MCP servers with a session cookie (Jay's); a Sentinel service user is still needed.
- The tenant has no agent-core: the agent runs through automations, not the test API.
- Platform failure volume is high (11.8k failed runs in 90 min on 25 Nov), dominated by a few automations.
- All assets tagged `alert-monitoring`; no platform project.

## Decisions (numbered; never delete, supersede)
See the "Decisions & Open Qs" tab of the sheet (Alert_Agent_Case_Tracker, 40 rows). Headline decisions:
| # | Date | Decision | Why |
|---|---|---|---|
| 1 | 25 Nov | Finance pre-prod only first (changed from Main + Finance) | one platform, simpler fingerprint and objects |
| 5 | 23 Nov | On first unique error, ask product in the thread with error details; answers become records | knowledge is built by humans, only when needed |
| 6 | 23 Nov | Two counters: totalCount (never resets) and countSinceLastAck (resets on answer); escalate at threshold | one counter either re-escalates right after an answer or never again |
| 8 | 23 Nov | Deterministic ingestion/grouping in code; LLM only for interpretation and replies | the LLM can be down without losing events |
| 23 | 25 Nov | Names: Sentinel (system), Sentry (agent), #sentinel-finance | |
| 29 | 25 Nov | Trigger payload shape as observed (per-node error entries), parser handles thrown, HTTP and wrapped errors | |
| 35 | 25 Nov | Exclude the 4 known-noise automations at the notifier trigger (same as the old poller) | thousands of runs/hour, by design |
| 37 | 25 Nov | Escalation: tag product on first failure; count unanswered failures to 5; escalate and tag again | user's rule |
| 39 | 26 Nov | Sentry runs via invoke_agent in automations (useAgentCore false) | tenant has no agent-core |
| 42 | 7 Dec | ~~Control Tower signatures and diagnoses come into Sentinel~~ superseded by 44 | | |
| 45 | 7 Dec | Diagnosis is on demand only: a 7th button "Debug" on the Issue post; nothing is debugged automatically for now. Later: auto-debug every new Issue and drop the button; a repeat of an already-debugged Issue posts "already debugged" with a link to the earlier RCA instead of debugging again | user: no load from debugging every alert | |
| 46 | 7 Dec | Diagnosis input (v1): the automation's details (how it works) + the row-level error details already in sentinel_failed_run | user | |
| 47 | 7 Dec | Golden cases: user provides the debugging summaries later | user | |
| 48 | 7 Dec | Diagnosis ends with an outcome the agent decides: (1) expected → post the RCA and close the Issue; (2) needs info → it could not finish (missing or forbidden data), post how far it got and what it needs from a person; (3) needs action → RCA done, raise to the owner (devs / service / DevOps) with the RCA. On completion: post RCA, swap eyes for check | user | |
| 51 | 7 Dec | Raise to owner: tag the recorded automation owner, else @tekion-product | user | |
| 52 | 7 Dec | Anyone can tell Sentry in a thread to set or change an automation's owner by tagging the person (Slack id comes from the mention) | user | |
| 53 | 7 Dec | For a confirmed bug that needs devs, the diagnoser drafts a #tekion-delivery (C0A1EPNSLJ1) post in the channel's style (sentinel/agent/delivery-raise-template.md); it is posted only after a person approves in the thread, never automatically | user | |
| 54 | 7 Dec | Outside-service / connection failures: tag product for now (no connection owners) | user | |
| 55 | 7 Dec | An automation can have several owners: registry field ownerSlackIds (list); Sentry adds, removes or replaces owners from a tagged thread message. Old single owner fields removed (no values existed). Escalation and reopen posts tag the owners, else @tekion-product | user | 52 |
| 56 | 7 Dec | #tekion-delivery drafts: cc list is confirmed with the user each time; anyone in the thread can approve; Sentinel is in the channel; NEVER post there during testing | user | |
| 58 | 7 Dec | Nothing goes live until the user has reviewed every automation and the open gaps are filled; un-pausing needs the user's explicit go | user | |
| 59 | 8 Dec | Gap 49 closed: the "Sentinel Automation Debugging Field Guide" PDF is the diagnoser's method, as platform skill `sentinel-debugging-field-guide` (e_6b17ccdd2a2ee02954efe47c, unattached until the diagnoser agent exists; repo copy sentinel/agent/skills/). Adapted: Sentinel tools per input, 15-call / 5-parent budget, outcome mapping to decision 48, dev-group routing | user PDF | 49 |
| 60 | 8 Dec | Gap 50 closed: automation context = Get Workflow Summary (always called) + Get automation details (live definition, always called). Summary marked present / empty / stale (stale = its node ids do not match the definition). Tool `sentinel · tool-get-automation-context` 6b17cc7fa29d2327b5b3213f, saved as DRAFT only, tested on 4 cases | user + probe: 82/100 sampled automations have no summary; some summaries are stale | 50 |
| 61 | 8 Dec | Gap 57 closed (provisional): object `sentinel_dev_team` holds the user's team sheet: 43 dev_team rows + 23 other_group rows (Single-use codes row skipped); the diagnoser picks only kind=dev_team, never other_group/unclear on its own; overlap tiebreaks in the skill await confirmation (Q65) | user sheet | 57 |
| 62 | 8 Dec | Run evidence comes from analytics WORKFLOW_NODE_EXECUTION (INPUTS and OUTPUTS per node are queryable), not Fetch Run Details (that only reads live executions: finished runs return "not found") | probe | |
| 71 | 8 Dec | S0B23CF34HK is @tekion-product (the team sheet was wrong; dev_team row corrected) | user | Q63 |
| 72 | 8 Dec | No golden-case run ids exist; the PDF cases become knowledge (12 pattern rows), and accuracy is judged on real Debug clicks (RCA correct / wrong feedback) | user | Q64 |
| 73 | 8 Dec | Routing table confirmed, but the diagnoser must ALWAYS ask the user to confirm the dev group (and cc) before going further | user | Q65 |
| 74 | 8 Dec | No searching #tekion-delivery. Instead, Sentinel keeps its own knowledge: object sentinel_debug_knowledge (many rows per automation, plus pattern rows). Captured from the Sentinel alert thread, the delivery thread Sentinel raised, and each diagnosis; read FIRST on every debug via `sentinel · tool-get-knowledge` (draft 6b17d0a6ac74c801b722478a, tested: exact / pattern / none) | user | Q66 |
| 75 | 8 Dec | Automations with node logging off: no logging suggestion; debug with past knowledge + error details | user | Q67 |
| 76 | 8 Dec | No backfill of past threads for now. Revisit (import past alert / delivery threads) if the knowledge store does not work out | user | Q68 |
| 77 | 8 Dec | Capture triggers: Issue closed (Fixed / Expected button) and ETA passed (sweeper, once per Issue), plus any @Sentinel message giving an RCA, solution or correction (Sentry tool capture_knowledge). If the thread lacks a root cause or solution, Sentinel posts in the thread asking to fill the gap | user | Q69 |
| 78 | 8 Dec | Every captured entry is posted for review (Approve / Reject buttons, action ids _8 / _9; corrections by tagging @Sentinel). No answer within 1 hour → auto-approved, and that is posted in the thread. Only approved rows (active=true) are used by the diagnoser; a new approval retires older rows for the same fingerprint | user | Q70 |
| 44 | 7 Dec | Sentinel builds its OWN diagnosis: walk the failure like a person does (expected? → error → input-caused? → parent chain) to an RCA, post it in the thread or raise to devs. Nothing taken from Control Tower | user | 42 |

## Open questions
| # | Question | Owner | Blocks | Status |
|---|---|---|---|---|
| 10 | How to know a fix PR is deployed on Finance (Atlas field? release record?) | user | A6, F3 | open |
| 11 | Atlas MCP actions: read + create + update? | user | A5, E1, F1 | on hold |
| 36 | Who owns the embeddings HTTP connection returning 405 (Generic Fetch Embeddings, Knowledge Indexer)? | user | the loudest real Issue | open |
| 40 | Slack app URLs: Interactivity and Event Subscriptions must point at connection `6b07126be…` webhooks; no click or reply has reached the platform | user / Jay | buttons, thread replies | open |
| 41 | Resume: everything, or notifier + grouper only? | user | restart | open |
| 43 | ~~Control Tower data access~~ | | | dropped (44) |
| 49 | ~~golden cases~~ method closed by 59; eval runs still open as 63 | | | closed (59) |
| 57 | ~~dev group per area~~ | | | closed (61) |
| 50 | ~~automation details~~ | | | closed (60) |
| 63 | ~~Golden-case evals: the PDF's 10 cases have no run ids. Give failed-run links (Finance pre-prod, still within log retention) for 5+ cases with their known RCA so the diagnoser can be scored~~ | user | diagnoser accuracy test | answered (71) |
| 64 | ~~S0B23CF34HK: Sentinel config calls it "Product team (FDSE + manager)" and tags it as @tekion-product; the team sheet calls it "DevOps group (Tekion deployments)". Which is right, and what is the tekion-product group id?~~ | user | every product tag (poster, button-handler not_sure) | answered (72) |
| 65 | ~~Confirm the overlap tiebreaks in the skill (runs stuck → Workflow Runs; scheduler → Scheduler Devs; StarRocks/SQL → Analytics Backend; indexer → indexing-devs; etc.)~~ | user | delivery drafts | answered (73) |
| 66 | ~~Duplicate check: may the diagnoser read #tekion-delivery history (and later Atlas, Q11) to find an existing thread/ticket, or only Sentinel's own Known Issues?~~ | user | step 1 of the guide | answered (74) |
| 67 | ~~Automations with node logging off have no INPUTS/OUTPUTS: report as Unknown, or also suggest the owner turn on error-only logging?~~ | user | steps 3-5 of the guide | answered (75) |

| 68 | ~~Knowledge backfill: capture only from now on, or also one-time import of past threads (old alert channel / past #tekion-delivery posts about Finance automations)?~~ | user | knowledge on day one | answered (76) |
| 69 | ~~When to capture from a thread: when the Issue closes (Fixed / Expected), or also when a delivery thread gets a dev reply?~~ | user | capture automation | answered (77) |
| 70 | ~~Does a person confirm a captured knowledge row before the diagnoser uses it, or is it used straight away and treated as a lead?~~ | user | capture automation | answered (78) |

## Proposed, not yet decided
- Diagnosis design (7 Dec): evidence tools + investigator agent with a step budget, compare with last good run, structured RCA object, shadow mode first. Awaiting user answers.
- Retention job for grouped runs (object grows ~50k rows/day at current failure rate).
- Recount Issue totals from grouped rows (first grouper test double-counted 200 runs).
- Exclude "Generic Fetch Embeddings" at the trigger, or keep it as a real Issue (decision 36 pending).

## Case catalog
Sheet "Cases" tab: 42 cases in 7 types; A1, F2, F5 dropped (need success data), B5 dropped (single platform). Each row names the scheduler/component that handles it.

## Solution design
- Flow (simple): `sentinel/reference/sentinel-flow-simple.drawio` (five questions: real or noise → new or known → who owns it → how bad → action; Flow B human answers; Flow C follow-up)
- Flow (detailed): `sentinel/reference/sentinel-flow-detailed.drawio` (system overview, pipeline, Issue states, sweeper, data model)
- Hand-off between automations with goals: `sentinel/CONFIG.md`
- Components: notifier → grouper → poster → button-handler / reply-handler → Sentry → tool-record-answer; helpers registry-sync, ask-sentry, test-failure.
- Data model: sentinel_failed_run, sentinel_issue, sentinel_config, sentinel_workflow_registry, sentinel_incident, sentinel_slack_post, sentinel_known_issue, sentinel_decision_log.
- Integrations: platform trigger On Automation Run Failed; Slack connection `Sentinel | Jay` 6b07126be1098f3f51e57be4; channel C0CKNN7U4M9; Atlas on hold.
- Build order: 1 notifier + FailedRun → 2 grouper + Issue/Config/Registry/Incident → 3 poster + agent + handlers → 4 follow-up sweeper → 5 safety checks + stuck runs → 6 incidents, Atlas, retention.

## Build log
| Step | Built | Verified how | Ids | Date |
|---|---|---|---|---|
| 1 | FailedRun object, notifier, test-failure | test failure → record in ~100 ms; parser fixed for 3 payload shapes | 6b071c56…, 6b071bd0… | 25 Nov |
| 2 | Issue/Config/Registry/Incident objects, grouper, registry-sync | 400 runs grouped into Issues; registry 4805 rows; backlog of excluded noise deleted (3242 rows) | 6b0732e5…, 6b0732b8… | 25 Nov |
| 3 | SlackPost/KnownIssue/DecisionLog objects, poster, Sentry agent + 2 tools, reply-handler, button-handler, ask-sentry | 27 threads posted; agent question answered from data; agent decision → Issue suppressed + Known Issue + Decision Log | 6b07c3cf…, e_6b07c410…, 6b07c43e…, 6b07c40f… | 26 Nov |
| 3b | Audit of our own failures | notifier v6 ignores platform-internal runs; poster v1, tool-get-issue v1 fixes; Issues from our bugs resolved | | 26 Nov |

## Platform gotchas learned
See `.claude/skills/odyssey/references/lessons.md` (UnifyApps section) and `sentinel/CONFIG.md` (Build notes).

## Known gaps and deferred items
- Flow C follow-up, Flow D safety checks, Flow E stuck runs: not built.
- Storm detection computes flags but writes no Incident and posts nothing.
- Cascade grouping only within one 2-minute batch.
- No retention; no recount of early double-counted totals.
- Sentinel runs on a person's session cookie, not a service identity.

## Assets
Sheet "Assets" tab (every automation, object, agent, connection, channel, webhook, with ids and state). All 10 automations PAUSED since 26 Nov on request.

## Resume notes
- 7 Dec: briefly un-paused for a go-live check, then ALL 10 automations re-paused on the user's instruction (not reviewed yet; gaps first). Do NOT un-pause anything without the user's explicit go after their review.
- 7 Dec go-live check (since reverted): test rows cleared; notifier v15, grouper v3, poster v5, ask-sentry deployed; tools and handlers live; registry-sync left paused; test-failure live (callable only). First live check: test failure 18:00 UTC → stored, grouped, posted by the scheduled runs with no manual step; 0 failed runs of our own.
- Waiting on user: Slack app event cleanup (keep only app_mention); owner test from Slack; switch to C0CKNN7U4M9 when told.
- 8 Dec: gaps 49/50/57 closed (decisions 59-62); new open questions 63-67. Built but not live: skill sentinel-debugging-field-guide (unattached), object sentinel_dev_team (66 rows), tool-get-automation-context (draft 6b17cc7f…). Next build: evidence tool get-node-io (analytics INPUTS/OUTPUTS, parent chain, last good run), then the Debug button + diagnoser agent (decisions 44-48, 51-56, 59-62).
- Where to pick up: fix Slack app URLs (open 40) → resume notifier + grouper → resume poster → verify a button click and a thread reply end to end → build Flow C.
- What is paused / live: all automations paused; objects, agent (published v3), Slack threads remain.
- First thing to check: `search_workflows tag alert-monitoring` deployment statuses; run history of each for failures; `needsPost` count before resuming the poster (it will post everything pending at once).

- 8 Dec (later): user answered 63-67. Built: object sentinel_debug_knowledge (12 field-guide pattern rows), tool-get-knowledge (draft). Skill updated (step 0 knowledge check, no logging suggestion, confirm dev group, save what was learned). Knowledge CAPTURE not built yet: open questions 68-70.
- 8 Dec (knowledge capture built, all DRAFT / not deployed): extractor agent `Sentinel Knowledge Extractor` e_6b17d3912a2ee02954efeab4 (published; no tools; JSON only); `sentinel · knowledge-capture` 6b17d441a29d2327b5b36592; `sentinel · knowledge-review` 6b17d3f5ac74c801b7226027; `sentinel · knowledge-sweeper` 6b17d480a29d2327b5b3677f (every 10 min); button-handler v5 (Fixed/Expected → capture; _8 approve, _9 reject); Sentry DRAFT has tool capture_knowledge + instruction 9 (publish at go-live, not before). Objects: knowledge review fields, Issue.etaKnowledgeAskedAt, slack_post kinds knowledge_review/knowledge_ask, postedBy knowledge.
- Tested: capture gap path (posted ask in safety thread), sweeper picks overdue rows, review auto-approve + idempotent. NOT yet tested: capture of a thread that does contain an RCA (needs a human reply in the test thread).
- Go-live list (when user says go): deploy tool-get-automation-context, tool-get-knowledge, knowledge-capture, knowledge-review, knowledge-sweeper, button-handler v5; publish Sentry; then un-pause the rest.
- 8 Dec review of the knowledge build (independent reviewer, 13 findings) — fixed and re-verified, all still DRAFT:
  1 sweeper never re-asked after a new ETA (marker 0) → filter `missing OR 0`; record-answer v4 resets marker on "working". Verified: picked once, not re-picked.
  2 review post could exceed Slack's 3000-char section → fields 300 / text 2900; post failure marks the row rejected (never auto-approved).
  3 click vs auto-approve race → review claims the row with a pending-only update and acts only if count = 1; sweeper never posts "already reviewed". Verified.
  4 two concurrent captures → newest pending entry wins (second supersede by capturedAt).
  5 extractor failure no longer posts a misleading gap ask.
  6 Expected closures don't need a solution; ask says "why this is expected". Verified.
  7 thread with no human message never becomes knowledge (Sentinel cannot confirm itself); extractor ignores Sentinel's own suggestions.
  8 masking: bearer tokens, JWTs, emails, phone numbers, error fallback.
  9 thread read raised to 1000 replies.
  10 approval also retires older rows of the same Issue (no-fingerprint case). Verified.
  11 NOT fixable: Slack connector has no message-update op, so review buttons stay; late clicks get "already <status>".
  12 knowledge clicks logged as kind knowledge_review.
  13 get-knowledge locale-safe scores, exact only for own automation; context masking no longer hits "skip…".
  Still untested: capture of a thread that contains a human RCA (needs a person's reply in Slack); button-handler _8/_9 routing end to end (needs deployed review automation).
- 8 Dec Part A live test (safety thread, nothing deployed; capture/review run by hand in test lane): user reply with RCA → captured (19/19 nodes), pending row + review post + knowledge_review post record OK; correction reply → new entry, first marked superseded, owner shown as mention, howFound no longer embellished; auto-approve → auto_approved + active + thread notice; late reject on superseded → refused; get-knowledge returns it as exact match. Kept as real knowledge for test-failure. Part B (clicks, @Sentinel → Sentry, Fixed/Expected → capture, owner, ETA ask) needs the user's go for a temporary deploy (auto-mode blocked the deploy without it).

### Part B test results + knowledge fixes (2026-12-08)
- B1–B6 passed: Reject, correction + Approve (older active entry retired), ETA → sweeper → capture (reason eta), Fixed → capture (reason closed), owner add / replace / list (registry = U0A2N4QNUKC, U0BS0LA6XPV, U09ME1BHLEL). ✅ reaction fixed (white_check_mark).
- Found in B5: one thread produced 6 near-identical entries; extractor padded the solution with Sentinel/button events ("approved by", "marked fixed").
- Fix (capture v5, deployed for test; extractor republished):
  - Transcript sent to the extractor holds only human messages (Sentinel posts, button clicks, review posts removed).
  - Extractor gets EXISTING KNOWLEDGE (the active approved entry for the same automation+fingerprint, or the Issue) and returns newInfo, rootCauseQuote, fixQuote.
  - Grounding: each quote must match a human line (words only, punctuation ignored) or outcome = `ungrounded`, nothing saved or posted. "None needed" with resolution Expected needs no fix quote.
  - Dedupe: outcome = `unchanged` (no review, no gap ask) when an approved entry exists and the quoted lines were all written before it was captured, or newInfo is false.
  - Extractor hallucination rules: every field traceable to a person's line; no process words; ISSUE facts only for signature/symptom; never upgrade evidence; ownerTeam = owner of the fix, not automation-owner changes; empty beats guessed.
- Verified: replay on the test Issue → `unchanged`, quote matched, ownerTeam empty, newInfo false. Positive path (new correction after approval) still to check live.
- Note: capture reason is already stored in `capturedBy` ("knowledge-capture (eta)").
- Positive path verified live: new correction after approval → entry 3db099 captured (reason answer), older pending superseded, review shows only the person's words.
- Sentry v7: no decision recorded from an RCA/solution alone (decision words required; asks if it thinks a decision is meant); clear relative ETAs ("tomorrow", weekday, "in 3 days", "next week") recorded without a confirm step, date echoed back; relays capture outcomes (captured / unchanged / ungrounded / gap) and never claims a capture that did not happen.

### Cleanup + Debug build (2026-12-08)
- Cleanup done: all 15 Sentinel automations paused or never deployed (6 test-deployed re-paused via /api/workflow-definition/<id>/pause); 7 test knowledge rows deleted (12 pattern rows remain); test Issue reset to resolved. Test-failure automation owners left as Jay, Ankit, Shikha (from B6).
- Known gap (user: keep in mind): capture's "unchanged" compares only with the APPROVED entry; a person's later statement contradicting a PENDING entry is ignored and the pending entry can auto-approve. Fix when needed: re-capture if any human line is newer than the pending entry.
- Debug build (decisions 44-48, 51, 53, 73-75, 78), all saved, NONE deployed:
  - `sentinel · tool-get-run-evidence` 6b17e51cac74c801b7230d3a: analytics WORKFLOW_EXECUTION (parent, trigger, version, failed nodes) + WORKFLOW_NODE_EXECUTION (per-node status, INPUTS/OUTPUTS; focus node 6000 chars) + latest COMPLETED run's same node; 30-day window; masked (UUID-safe phone mask). Tested on the test run and a real failed child run (call to an undeployed automation).
  - `sentinel · tool-get-dev-teams` 6b17e56dac74c801b7230f3b: 43 known dev_team rows with <!subteam^> mentions. Tested.
  - Agent `Sentinel Diagnoser` e_6b17e5b0406d2556703db460 (published, agent-core off): instructions sentinel/agent/diagnoser-instructions.md, skill sentinel-debugging-field-guide attached, tools get_knowledge, get_issue, get_automation_context, get_run_evidence, get_dev_teams. JSON answer (outcome, label, headline, rootCause, evidence, howFound, nextAction, verify, missing, devGroup, slackText).
  - `sentinel · debug` 6b17e63ba29d2327b5b425b1: gate (busy if running < 15 min; repeat with no new failures → link to last diagnosis unless force), claim (debugState running), 👀 on alert + "Debugging…" post, invoke Diagnoser, post diagnosis (outcome title + label + owners tagged / @tekion-product; dev-group PROPOSAL asking a person to confirm group and cc; nothing raised to #tekion-delivery), Confirmed/Likely non-needs_info → pending knowledge row (sourceType diagnosis) with Approve/Reject on the same message; ✅ on alert; Issue debugState/lastDebugTs/lastDebugOutcome/lastDebugTotalCount.
  - `sentinel · tool-start-debug` 6b17e660a29d2327b5b42636 (Sentry tool start_debug; async). Sentry v8 published with rule 10.
  - button-handler v8 (branch 7 Debug → debug async; click kind debug_status), poster v6 (7th button ":mag: Debug", action _7). Saved, not deployed.
  - Objects (step8_debug_fields.json): slack_post kind + debug_status, diagnosis; postedBy + diagnoser; Issue fields debugState, lastDebugAt, lastDebugTotalCount, lastDebugTs, lastDebugOutcome.
  - Platform best-practice report errors server-side (No such property: id for class String); not usable.

## 2026-12-08 — #tekion-delivery draft (built locally, NOT yet saved to the tenant)
- User feedback on Sentry's improvised draft: no "Hey", cc at the END, follow the channel's format. Sentry also wrote a wrong cause and live-pinged @ai-agent-backend.
- New `sentinel · delivery-draft` (modes draft/post/cancel) + Sentry tool `sentinel · tool-draft-delivery` + button-handler branches `_post` / `_cancel` + Sentry rule 12 + object step9 (Issue delivery* fields, slack_post kind delivery_draft).
- Format (from Ankit's posts): `Pre-Prod env | <title>` / group tag + "Could you please investigate…" + what/where/frequency / ask / Automation link / Failed run link (activeStep) / trimmed error JSON / Root cause (Sentinel) / cc last.
- Draft only from a non-rejected diagnosis knowledge row; group and cc must be named by a person (else asks). Preview in thread shows plain names (no pings); exact text saved on the Issue.
- Testing mode: Post records approved_test and says NOT sent. No op in the code can post to C0A1EPNSLJ1; the live path is added only on the user's go.
- Blocked: tenant `_at` cookie expired (401). Placeholders `__DELIVERY_DRAFT_ID__` to fill after create.
- 2026-12-08 later: (the 401 earlier was my mistyped cookie, not expiry.) Fields applied (step9). Created `sentinel · delivery-draft` 6b17f118ac74c801b7239a8a (v1 saved) and `sentinel · tool-draft-delivery` 6b17f11eac74c801b7239a8e (v0 saved); button-handler v9 saved. Fix after first test: automation name from registry; root-cause line = diagnosis headline trimmed to whole sentences; line 2 only says what fails + frequency.
- Test lane on Run Checks Issue (e_6b17ecfb2a2ee02954f01557): draft COMPLETED (preview posted in safety channel thread; exact text saved; state pending); Post → approved_test, "not posted" note; Cancel after Post → "already handled"; no cc → asks for cc; handle "@ipaas-backend-dev" matched.
- NOT deployed (deploy blocked pending explicit go). Sentry not yet republished with rule 12 + draft_delivery tool.

## 2026-12-08 — Cleanup + GO-LIVE (user go: "clean up first of all then go-live everything")
- Cleanup (dry run, then delete with expectedCount): 4 Issues, 4 failed_runs, 54 slack_posts (incl. 1 orphan), 6 diagnosis knowledge rows, 4 known_issues (test-failure automation), 7 decision_log rows. Kept: 12 field_guide knowledge rows, config, registry, dev teams. Slack messages from tests remain in the channel (their buttons now answer "not linked to a Sentinel Issue").
- Deployed at latest saved version (all unpaused): registry-sync v3, knowledge-sweeper v1 (first deploy), knowledge-capture v6, delivery-draft v1, tool-draft-delivery v0, button-handler v9, poster v6 (Debug button), grouper v3, ask-sentry v1, notifier v15. Already live: debug v3, the 5 diagnoser tools, start-debug, record-answer v4, get-issue v3, reply-handler v8, knowledge-review v1. test-failure stays PAUSED.
- Sentry v11 published: draft_delivery tool + rule 12.
- Still in force: channel = safety channel C0ALG4DKU72 (config slackChannelId; reply-handler filters on it); delivery Post = testing mode (never sends to C0A1EPNSLJ1) until a separate explicit go.
- Next: user monitors 2-3 h, then switch to the main Sentinel channel (config slackChannelId + reply-handler channel filter + Slack app membership).
- 2026-12-08: poster v7 deployed: answer buttons split in two rows (Expected/Known/Working/Fixed; Debug [primary]/Needs devs/Not sure) — Slack hid buttons 6-7 behind '+2 more'; Needs devs no longer the highlighted one.
- 2026-12-08: poster v8 deployed: bold labels above the rows ('Want to close or track this alert?' / 'Need next actions?'); body ask trimmed to 'is this expected? Answer below or reply in this thread.'
- 2026-12-08: GO LIVE for real alerts (safety channel C0ALG4DKU72 only). Found the notifier only took RUN_TIME_TYPE DEFAULT, but #tekion-uat-alert's Finance alerts are mostly IN_MEMORY callables (e.g. Confluence Store UserSpace, Confluence Space -> UserGroups), so Sentinel saw almost nothing. Notifier v16 deployed: DEFAULT + IN_MEMORY (test-lane runs are not in analytics). Cascade parent/child grouping already in grouper.
- 2026-12-08 (user ask): (1) Expected is no longer fully silent: grouper v4 flags postKind expected_count each time countSinceLastAck crosses a multiple of escalationCountThreshold (5); poster v9 replies in the thread "Still failing while marked expected: N since it was marked expected on <date> (T in total)… tag @Sentinel not expected". State stays suppressed/expected. (2) ETA follow-up: knowledge-sweeper v2 replaces the old "ETA passed → capture/RCA ask" with an "is it fixed?" thread post tagging lastAckBy, buttons Fixed (_5) / Need more time +3 days (_3), reminders every 24 h, max 3 (3rd adds @tekion-product); only while state=suppressed/eta (a repeat failure after the ETA is escalated by the grouper instead). record-answer v5 resets etaFollowupAt/Count on a new ETA. Object step10: postKind enum + expected_count, Issue etaFollowupAt/etaFollowupCount, slack_post kind eta_followup.
- Tests on the test-failure Issue: expected 3→6 posted one thread note (Issue stayed expected); past ETA → one follow-up posted, rerun within 24 h posted nothing.
- 2026-12-08: Debug 'no usable answer' on TRE Fetch ERP (run 6b1822b9…): Diagnoser wrote invalid JSON (raw double quotes around an error text inside a string). Second click succeeded. Fix: debug v4 / knowledge-capture v7 parse with PARSE(src) ?: PARSE(REPAIR(src)) (escape stray quotes per "key": "value" line; verified on the platform Groovy against the failed answer → needs_action/Confirmed). Diagnoser v7 + extractor v7: 'valid JSON, quote with single quotes'.
- 2026-12-08 (user ask, image of congested diagnosis): (1) "Known · tracked" and "Being worked on" merged into one button "Tracked / being fixed" (_3 → answer working: silent until a date, 3 days default, ETA follow-up after it). Old alerts' _2 clicks map to the same branch. record-answer v6 wording "Recorded as tracked / being fixed (link)". Sentry v12: "known/tracked in/task link" → working (+atlasLink); answer known no longer used. (2) Needs devs removed from new alerts (poster v10 rows: [Expected][Tracked / being fixed][Fixed] / [🔍 Debug][Not sure]); old _4 clicks still record needs_devs and point to Debug + "@Sentinel draft for <group> cc @name". Debug v5: a diagnosis that names a dev group shows "*Needs devs:* <group> … To raise it in #tekion-delivery, reply: `@Sentinel draft for <group> cc @name @name`". (3) Diagnosis layout: Diagnoser v8 slackText with blank lines between Root cause / Evidence / Next / Verify, ≤4 code spans; debug normalizes blank lines, puts the knowledge-save and "details" notes in a small context block under the main section. Tested on TRE issue (test lane, safety-channel thread), then deployed poster v10, button-handler v10, debug v5, record-answer v6. Button-flow images regenerated (7 now).
- 2026-12-08 (user go: "move every changes which were posting in slack to C0CKNN7U4M9 ... deploy it (do clean up also)"): channel switched to #sentinel-finance C0CKNN7U4M9 (config slackChannelId row e_6b0732b8f61bef41ade8f246; poster v11, button-handler v11, reply-handler v9 deployed; Sentinel bot p2p_helpdesk2 confirmed a member). Cleanup before the switch: deleted 3 Issues, 14 failed runs, 34 slack_posts, 5 diagnosis knowledge rows, 2 known issues, 4 decision logs (all tied to safety-channel threads); kept 12 field_guide knowledge rows. Overview diagrams redrawn in sentinel/docs/overview (3 pages + drawio).
- 2026-12-10 (user: "have you used the team sheet ... every time it's asking which team to tag"): supersedes decision 73's "person always names group and cc" for drafts. Now: no group named → Sentry calls get_dev_teams (now attached to Sentry, output adds handle) and picks the one dev_team matching the diagnosis, passing group + groupWhy; delivery-draft also falls back to the diagnosis ownerTeam. cc optional (no cc line; preview says how to add). Preview shows "Group X picked from the team sheet: why. Wrong team? edit: group @x". Post still needs a click and is still testing-only. Deployed get-dev-teams v1, delivery-draft v2, tool-draft-delivery v1; Sentry v13 published. Tested on Ankit's issue e_6b1a1036… (MEC · Q2 Execute SQL Query): Sentry picked text-to-sql S0BJN249T44, draft pending in the thread.
- 2026-12-10: cc stays optional but the draft now ends with a reminder (":bell: Reminder: you have not added anyone to cc… edit: cc @name, or Post without cc"), and Sentry's reply ends with the same reminder. delivery-draft v3 deployed, Sentry v14 published.
- 2026-12-10 (user shared 'UnifyApps Dev Teams - Sentinel Routing Enriched' sheet): 50 dev teams, 24 other groups, new routing column. vs stored: 6 retired (Alternicq Product, Connector Product, Lowes ES QA, QA Team, Low Code Backend, IPaaS Backend Dev), 13 added (Observability, Memory, Meeting, Routine, Agent Exec, EB [unclear: area unconfirmed], Agent Optimiser, Txt2SQL [secondary], RAG, Event Stream, MCP, Versioning, On-prem Agent). Prepared locally (NOT applied: _at cookie expired, tenant 401): objects/step11 (routing field, certainty 'retired'), data/dev_teams_2026-12-10.json, tools/sync_dev_teams.py (retire = active false, not delete), get-dev-teams returns routing, delivery-draft ignores retired, Sentry + Diagnoser follow routing rules (agent-generated SQL → agent/solution owner, not text-to-sql/analytics).
- 2026-12-10 (fresh cookie; user: "post draft ... instead of delivery channel post in sentinel channel", "new top level message"): dev-team sheet synced (12 created, Versioning converted from other_group, 60 updated, 6 retired as active=false/certainty retired; 49 active known dev teams; EB unclear). get-dev-teams v2 (routing), Sentry v15 + Diagnoser v9 published with routing rules. Post = REHEARSAL: delivery-draft v5 posts the approved draft as a new top-level message in the Sentinel channel with every mention made plain (":test_tube: Rehearsal of the #tekion-delivery post"), records deliveryPostedTs, state approved_test; never C0A1EPNSLJ1. Found and fixed: previews rendered "*@handle*", which Slack turned into a real group mention (the earlier ipaas-backend-dev / text-to-sql previews likely pinged); plain names now have no "@". Tested on thread 1796816911.409109 (Issue e_6b193fa2…, Best Practice Run Group Checks | Storage): redraft picked Workflow Core Devs, rehearsal posted ts 1796908468.263039. Ping question unanswered by user: defaulted to no pings.
- 2026-12-14 (user: "posting message after expected itself is becoming noise" → "i would prefer daily digest"): supersedes the 2026-12-08 expected_count thread notes. Grouper no longer flags expected_count (stays silent while suppressed; counts still go up). New `sentinel · daily-digest` (cron 40 9 * * * Asia/Calcutta): ONE top-level message in config slackChannelId with (1) Expected Issues that failed in the last 24 h (failures in 24 h, since marked expected, thread link), (2) ETA-passed Issues still suppressed/eta (ETA date, days overdue, follow-ups sent, who set it), (3) debugs run (diagnosis slack_posts) and knowledge captured/approved/auto-approved/rejected in 24 h; all-clear line when empty; ≤8 rows per section, cut to 2,900 chars. Records slack_post kind/postedBy 'digest' (objects/step12). Groovy verified locally (Groovy 4) on sample data and on an empty day. NOT yet on the tenant: every tenant call returns "did not answer … NEBULA_MCP_TOOLS" (cookie likely expired). To do with a fresh cookie: apply step12, create + save digest, test-lane run, deploy digest + grouper.
- 2026-12-14 later (fresh cookie; UnifyApps Headless plugin not loaded in this cloud session, used sentinel/tools/ua_mcp.py against the same tenant MCP endpoints): step12 applied via apply_object_batch (sentinel_slack_post v5: kind/postedBy + digest). `sentinel · daily-digest` created 6b1f9b42a29d2327b50445ca (v0) with a hard guard (config channel C0A1EPNSLJ1 → C0CKNN7U4M9). Test-lane run 6b1f9b48a29d2327b5044614 COMPLETED and posted ts 1797233482.006499 in #sentinel-finance: 3 expected-still-failing, 0 ETA passed, 1 debug, 1 knowledge captured/approved. Bug: Issue automationName is empty, so labels showed fingerprints. Fix saved as digest v1: ids node + registry fetch (isIn automationId) → names; registry checked for the 3 ids. Grouper v5 saved (tenant code edited in place: only the expected_count line removed; 1 statement changed). Notifier no longer has an id self-exclusion list, so nothing to add there. NOT deployed: grouper deployed version still has expected_count; digest v1 untested; waiting on the user (second test post, or deploy as is). Deploy both together. 2026-12-14 (user: "id/node_id looks so weird"): digest v2 saved: label = registry name + error code + short error message (e.g. "Call Custom HTTP Application Embeddings · HTTP 405 _Method Not Allowed_"); still untested on the tenant, not deployed.
- 2026-12-14 (user go: "yes go for it"): second test-lane run of digest v2 (run 6b1f9cfaa29d2327b5045a31) COMPLETED, posted ts 1797233915.677409 in #sentinel-finance with registry names, error code and short message. DEPLOYED: `sentinel · daily-digest` 6b1f9b42a29d2327b50445ca v2 (cron 40 9 * * * Asia/Calcutta, first scheduled post 15 Dec 09:40 IST) and grouper v5 (expected_count removed; Expected issues silent, listed in the digest). Both test digests (13:01 fingerprint labels, 13:08 fixed) remain in the channel.
- 2026-12-16 (user: thread p1797409592440339 "why there is no run link"): grouper bug. lastRunUrl was set only when a non-parent run had ts >= lastSeen; a cascade parent ends after its child, so when the parent was read first lastSeen jumped ahead, the child never qualified, and lastRunUrl was written as '' (overwriting the stored link every tick). Fix in repo (not on tenant): newest child run tracked on its own timestamp; with only parent runs in the batch, the newest parent run is linked. Reproduced locally (old code → empty link, new → child link). Needs: save + deploy grouper (tenant unreachable from the cloud session: "did not answer … NEBULA_MCP_TOOLS"). Also seen in that thread: an escalated Issue posts "Seen again" every 2-min tick (+~17 each), which is noise like the old expected_count posts; not changed, waiting on the user.
- 2026-12-16 (fresh cookie): run-link fix applied to the tenant's own grouper code in place (same Groovy change as the repo; tenant stores a decompiled form, so the repo file was not pushed over it), saved v6, Groovy re-checked locally (parent read first → child link), DEPLOYED (deploy 7). Ticks after deploy COMPLETED (111-178 ms). Example 1 Issue e_6b224b23… (4 child runs, each with a parent run, link empty) matches the bug. No live Issue has failed since the deploy, so the first post with the fixed link is still to be seen; existing Issues get their link on their next failure. Escalated "Seen again" every tick: still waiting on the user.
- 2026-12-16 (user go: "yes make changes and deploy"): 'Seen again' repeats throttled to at most one per hour per Issue. New Issue field lastThreadPostAt (objects/step13, applied via apply_object_batch). Grouper decide: a repeat within 60 min of lastThreadPostAt is held (needsPost false), unless a post is already waiting for the poster; escalations, reopens and new Issues post at once and set lastThreadPostAt; old Issues without the field post their next repeat, then throttle. Decision cases tested locally (Groovy 4, 9 cases). Tenant grouper saved v7 (edited in place) and DEPLOYED (deploy 8); repo grouper mirrors it. Ticks after deploy COMPLETED. Run-link fix confirmed live: example 1 Issue e_6b224b23…ca9 failed again after deploy 7 (now escalated, 9) and has lastRunUrl set (3 sibling Issues too).
