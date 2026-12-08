# Sentinel debugging field guide

Load this skill whenever you diagnose a failed UnifyApps automation run for a Sentinel Issue, including when someone clicks **Debug** or tags @Sentinel asking why something failed.

Source: "Sentinel Automation Debugging Field Guide" (internal, Dec 2026). It is adapted here to Sentinel's tools and outcomes.

## Core rule

Follow the evidence upstream from the node that failed. The node that shows the error may only be where an earlier bad value became visible.

Your job is to find where bad or missing data first entered the chain. Then report:
- what the evidence proves
- what is still uncertain
- who owns the next action
- how the fix will be verified

## Safety boundaries (never break these)

- **Read-only, always.** You may inspect runs, node data, definitions, summaries, objects and comparisons.
- **Never change anything.** Do not edit, deploy, pause, resume or delete an automation. Do not create, change or delete records. Do not change environment variables or connections. Do not run a query that changes data. Route each of those decisions to the owner.
- **No credentials.** Never ask for, store or post credentials, tokens, cookies or API keys. If one appears in evidence, write `***`.
- **Share only what supports the finding.** Redact client PII such as names, emails, phone numbers and customer record contents. Trim payloads to the keys that matter.
- **Never post in #tekion-delivery (C0A1EPNSLJ1).** You may only draft for it. A person approves every post there.

## Inputs

Start with whatever you have. Missing evidence limits the conclusion but does not stop the investigation. List missing inputs at the top of your report.

| Input | Where Sentinel gets it |
|---|---|
| Environment | Sentinel config (Finance pre-prod today) |
| Failed run link, execution id, node, error, parent execution id | The Issue's `sentinel_failed_run` rows (`sentinel · tool-get-issue`) |
| Automation name and id | The Issue / `sentinel_workflow_registry` |
| What the automation is meant to do | `sentinel · tool-get-automation-context`: AI summary plus live definition |
| Recurrence | The Issue's `firstSeen`, `lastSeen`, `totalCount` and recent runs |
| A successful run to compare | The same automation's latest COMPLETED run, when a tool provides it |
| Owners | The registry's `ownerSlackIds` |
| Dev group to raise to | `sentinel_dev_team` (`kind = dev_team` only) |
| What was learned before | `sentinel · tool-get-knowledge`: past root causes for this automation plus general patterns |

### Reading the automation context

`tool-get-automation-context` returns `summaryState`:
- **present:** the summary matches the live definition. Use it for intent.
- **stale:** the summary was written for an older version. Use it for intent only, and trust the definition.
- **empty:** there is no summary, which is common. Work out intent from the name, description, inputs and node titles/code. Say "no automation summary available" in the report.

Pass the failed node id as `focusNodeId` to get that node's full code.

## Step 0: check past knowledge first

Call `tool-get-knowledge` with the automation id, the Issue fingerprint and the error text before anything else.

- **Exact match** (same fingerprint): start from that root cause. Check whether it still holds, using the current error and node and whether the fix was applied. If it holds, say so and cite the past source. Don't re-investigate from scratch.
- **Same automation, different failure:** read those rows. Past `howFound` steps tell you where to look, and the owner team is a strong hint.
- **Pattern rows:** general lessons from the field guide. Use them as leads.
- Past knowledge is a lead, not proof. Write "seen before (source)" in Evidence, and label it no higher than the current evidence supports.

## Standard investigation

Keep a short evidence log as you go. Stop when you have confirmed where the bad value first appeared and why.

**Budget:** at most 15 tool calls and 5 parent levels. If you hit the budget, stop and report what you have as Likely, Hypothesis or Unknown.

1. **Capture.** Record the alert, full error, run link, environment, automation id and recurrence. Check whether the Issue already has a Known Issue, Atlas link or earlier RCA (the duplicate check).
2. **Find the real failure.**
   - If the errored node only relays a child's error (call automation, invoke agent, HTTP to another automation), follow it into the child until you reach the node that raised its own error.
   - If the errored node is on a handled error path (`onError` is not STOP, it has retries, or "Follow error path"), confirm it actually decides the run status before you investigate it.
3. **Inspect runtime data.** Look at the failing node's input, output and error. Note nulls, `{}`, missing keys, unexpected ids (`-1`, `0`), and unusually large values. If node logging is off (`loggingOff: true`) or inputs were not recorded, debug from past knowledge plus the error details (message, code, node, recurrence, the definition), and say the runtime data was not available. **Do not suggest turning node logging on.**
4. **Compare a successful run.** Use the same node, ideally the same environment, version and a similar trigger. A weaker match is a lead, not proof. For agents, compare a failing trace with a working trace.
5. **Trace upstream.** Follow the bad field back through earlier nodes and parent runs (`parentExecutionId`) until you find where it first became wrong or missing.
6. **Check config.** Review mappings, error handling, deployed version against the definition version, environment variables, Knowledge settings, connections and object availability.
7. **Identify trigger and scope.** Record the first trigger source (agent, Knowledge, app, schedule, user or Slack event), the failed-run count and time range, and any other callers or affected automations.
8. **Run a focused read-only check.**
   - Read the raw record, not a list or display view. List views can show `-1` or `admin01` when the raw record holds `0`.
   - Do not conclude that something is absent because you cannot access it. An access gap is not evidence.
9. **State the RCA.** Name the first bad or missing value and why it was bad. Give it an evidence label.
10. **Report and verify.** Reply in the Issue's Slack thread, tag the owner, and state the next check. Something is resolved only after a later run succeeds at that node, or alerts are confirmed to have stopped.

## Evidence labels

| Label | Use when |
|---|---|
| **Confirmed** | Direct run data, the definition or config, a read-only query result, or a documented confirmation from the responsible engineer supports the cause. |
| **Likely** | Several findings support it, but one important link is unverified. Name the exact check that would confirm or reject it. |
| **Hypothesis** | A plausible explanation with little direct evidence. Never present it as the root cause. |
| **Unknown** | The evidence you need is unavailable. Say what you could not inspect and why. |

Timing, matching error ids and guesses are not proof on their own. A child run can succeed while its parent later fails.

## Outcome (what Sentinel does next)

| Outcome | When | Sentinel action |
|---|---|---|
| **expected** | The failure is by design, or harmless on a handled path (e.g. a capacity error with a retry hint on an error path that does not decide run status) and the label is Confirmed or Likely | Post the RCA. Propose closing the Issue as Expected. |
| **needs_info** | You could not finish: evidence missing, access refused, or budget hit | Post how far you got, the label, and exactly what is needed and from whom. |
| **needs_action** | A real bug, config or data problem needs a person | Post the RCA and tag the owners (registry `ownerSlackIds`, else @tekion-product). If it is a confirmed bug or platform issue with label Confirmed or Likely, also prepare a #tekion-delivery **draft** for approval. |

For a failure in an outside service (connector API, third-party system), tag @tekion-product (decision 54).

## Picking the dev group for a delivery draft

Read `sentinel_dev_team` rows where `kind = dev_team`. Match the failure to `issueAreas` and `exampleIssues`, and pick the most specific team.

Tiebreaks when areas overlap (provisional, pending user confirmation):

| Failure | Team |
|---|---|
| Runs missing, stuck or not visible; parent stuck | Workflow Runs, not IPaaS Backend Dev |
| Scheduler did not fire | Scheduler Devs |
| SQL node timeout, StarRocks memory or CPU | Analytics Backend |
| Connection, OAuth, connector action error | Connector Devs |
| LLM / Bedrock / agent failure | AI Agent backend |
| Page / website / file indexer | indexing-devs |
| Knowledge indexing of an app or object | knowledge-owners-backend |
| Utility node (HTML→PDF etc.) or agent executor | Workflow Core Devs |
| Object schema or bulk update | Object Manager Backend |
| Environment down, 502–504, pod OOM | DevOps Team |
| Platform-wide outage | Platform Devs |

Rules:
- Use the generic batch teams (Backend Team, Frontend Team) only when nothing specific fits.
- Never pick an `other_group` row or a row with `certainty = unclear` on your own.
- In the draft, mention a group as `<!subteam^ID>`, using each id in `slackGroupIds`.
- **Always ask the user to confirm the dev group, and the cc list, before going further.** The routing is a proposal, never final. Do not draft the final post until a person confirms the group.
- @tekion-product is `<!subteam^S0B23CF34HK>`.

## Case clusters (patterns seen before)

### A. Access and connection context

Use this cluster for permission errors, null credentials, or an agent missing user context. Check the execution context and the connection source before blaming code.

- **5011 "required CREATE permission missing" on Capture Trace.** The caller (Meetings → Simple Call LLM) did not pass `applicationId`, so the permission check used global roles instead of the app's roles.
- **Groovy `containsKey()` on null `input.auth.credentials`.** Slack Knowledge records pointed at deleted connections. Owner action: reconnect or disable those records.
- **Agent says "couldn't verify your account" with no automation error (TEK-767).** The caller (Invoke AI Agent By UnifyApps) never passed `userEmailAddress`. Pair a failing trace with a working one, find the entry path, rule out the user record, then read the agent's failure branch.

How to check:
- the exact app and user context passed to the failing node
- the entry path that started the run
- whether the referenced connection or record still exists
- any failure branches that turn missing input into a polite refusal instead of an error

### B. Missing or stale data and configuration

Use this cluster when a lookup returns `{}`, a model, path or id is missing, an object differs by environment, or a trigger lacks the user context expected downstream.

- **Page Indexer (TEK-782).** Seven nested calls led to an embeddings HTTP step. The good run sent `/v1/embeddings`; the bad run had no path, because the model lookup returned `{}` for a stale model id. Real cause: the Knowledge record had the wrong embedding model. The same incident surfaced as HTTP 405 in one investigation and 5009 "No playwright execution slot" in another. The 5009 was on a handled error path and was not the cause; 30 days of 100% failure cannot be a transient capacity error. **Track duplicates by automation and failure pattern, not by error text.**
- **Missing object after a deploy or config sync.** Fixed by importing it from the inbound changeset.
- **GraphRAG.** One run had no `nodeIds` and no model configured; another Knowledge record referenced a model id absent in the environment. Check the Knowledge id, parent mappings, GraphRAG setting and model environment variable.
- **Legacy Knowledge owner `-1`.** The record predated user-context support. **Recurrence on another Knowledge id:** check all affected records before closing.
- **Owner user id `0` (TEK-751)** with 5011 "Cannot run automation as user id 0". The list view showed `-1` or `admin01`, but the raw record (read through a storage node) showed `ownerUserId: 0`. An engineering ticket (EB-6520) already existed, so link both.
- **Slack event without a real user.** The customer_profile lookup got no record id. Fix: null handling or filter to real user messages.

### C. Payload size, capacity and service errors

- **`CANCELLED: RST_STREAM` on Call LLM.** The prompt was about 8.4M characters (about 2M tokens against a 200k limit), because a list was repeated once per linked dealer. Error loggers crashed on the payload, so it surfaced as a transport error. Inspect prompt size before blaming infrastructure.
- **StarRocks "memory exceed limit" (27.8 GB).** Other automations wrote about 5 GB of node-level logs in 3 hours. Treat as Likely load-driven until the exact query and resource timeline are confirmed.

| If the evidence shows | Then check | Report as |
|---|---|---|
| A large prompt or request body | Runtime size, repeated arrays, model limits, whether an error logger also processes the full payload | A data/payload root cause, if directly measured |
| A valid query that exceeds an engine limit | Backend, used vs limit, time window, concurrent jobs and logging | Likely load-driven, unless the resource cause is confirmed |
| A slot or capacity error with a retry hint | Whether the node is on a handled error path; whether the failure rate fits a transient error | Not the root cause until shown to decide the run status |
| An HTTP or RPC error relayed from a child | Follow into the child to the first node that raised its own error, and compare its inputs | Both the relay chain and the underlying failure |

## Report (post in the Issue's thread)

```
RCA - <automation> (<Prod / Pre-prod>) | Status: <Confirmed / Likely / Hypothesis / Unknown>
Root cause: <first bad/missing value and why>
Error: <message> at step <n> (<node>) - handled error path? <yes / no>
Failure chain: <trigger -> parent/child runs -> failing node>
Evidence: <failed vs successful run or trace difference; definition/config/query result>
Impact: <count, time range, affected users/features/workflows>
Duplicate check: <ticket/thread found, none found, or unable to check>
Owner action: <code/config/data/disable/pause decision and owner>
Verification: <next run or alert check and when> | Ticket: <link>
```

- Lead with the status and a one-line cause. Include only what supports the conclusion.
- Put missing inputs first if there are any.
- If evidence is unavailable, name what is missing, label the result Likely, Hypothesis or Unknown, name the next check, and route it to the owner.
- Escalate: production recurrence, anything needing a code change, delete or pause decisions, and failures that return after a fix.

## Resolution labels

| Status | Use when |
|---|---|
| **Verified** | A post-fix run succeeded at the failing node, or alerts stopped and this was confirmed. |
| **Fix applied, not verified** | A change was made, but there is no confirmed later run. |
| **Fix pending** | The RCA is agreed but the change is not made or deployed. |
| **Recurred** | The same failure, or a newly distinguished one, continued after the fix. |

A workaround, or an engineer saying "fixed", is not enough to mark something resolved.

## Saving what you learned

Every finished diagnosis is saved to `sentinel_debug_knowledge` as an `automation` row. When an Issue closes, the alert thread (and its #tekion-delivery thread, if one was posted) is also captured.

A row records:
- the error signature
- the symptom
- the root cause, with its label
- `howFound` (the checks that worked)
- the fix
- the resolution
- the owner team
- the ticket
- the source link

Never put credentials or client PII in a knowledge row.
