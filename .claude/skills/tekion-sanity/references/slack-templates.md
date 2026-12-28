# Slack message formats

Channel: results channel (default `C0CLBMLJ10T`). The first message is the plan, rendered by `sanity_state.py render --plan`. Everything else is a reply in that thread. No model names.

**Syntax: standard markdown, not Slack mrkdwn.** `slack_send_message` converts `**bold**`, `_italic_`, `` `code` ``, `[label](url)`, `>` quotes, lists, fenced code blocks and a `---` horizontal rule. Slack-native `*bold*` renders as italic and `<url|label>` is not converted, which is what made the 25 Nov posts look wrong. Users as `<@U…>`.

Formatting rules, learned from the first runs (the posts were too dense to scan at midnight):

- **End every reply with a blank line and `---`.** That rule is the divider between consecutive replies in the thread; without it, replies run into each other.
- One idea per line. A blank line between the headline, the verdict sentence, each section, and the evidence.
- Headline: icon, bold check id and status. Nothing else on that line. The next line is one sentence that gives the verdict in plain words.
- Section labels in bold on their own line (**What ran**, **Verified**, **Suspected area**, **Next**, **Evidence**). Inline labels in bold, then the value: `**Session** [observability session](url)`.
- Durations at the end of the step line as `— 42 s`, never inside the sentence. Bullets use `•`.
- Error text always in a fenced code block, trimmed to 40 lines. Never inline.
- Links as `[label](url)`, never bare URLs longer than one line.
- Per-check detail replies, alert replies and the paused/skipped replies carry one emoji, the status icon, and nothing decorative. The plan, progress and final posts are the exception: they carry one status icon per check line by design, because that column is what people scan.
- Under 1500 characters per reply (a six-row table with the headline and verified section fits). `sanity_state.py render` enforces this for the plan, progress and final posts: over the cap it prints parts separated by a `=====PART n/N` line, and each part is sent as its own reply in order, never merged. For hand-written replies, move the code block or the evidence into a second reply.
- Times in IST, `HH:MM IST`.

## Check result (one reply per check, posted the moment it finishes)

Shape, validated by the team on 30 Nov (thread C0CLBMLJ10T/p1795869749732309): headline, one-sentence verdict, then **What ran** as a numbered list or a step table, then **Verified** bullets, then evidence. Never a paragraph that chains the steps with semicolons; one step per line, its duration at the end of the line.

Choose the body shape by the check:

- Steps of the same shape (FDE-CRUD, EVAL): a **table** `| Step | Result | Time |`.
- Mixed steps (WFB, SB, SB-APP, FDE-QA): a **numbered list**, one line each, `— <time>` at the end.
- Single-fact checks (FDE-UI): one sentence, no list.

PASS, list form:

```
✅ **WFB — PASS**

Workflow Builder explained a throwaway automation, added one node, removed it. Nothing else changed.

**What ran**
1. Created `sanity-finance-20261128-1812-wfb` from the template: API trigger, Groovy `step one`, 1 s Delay, Respond 200 (`status: 200`) — 20 s
2. Explain: trigger and both nodes named in order — 8 s
3. Detail question: Delay node answered correctly — 1 s
4. Add node: Groovy `return "sanity node ok"` after the Delay, version 2 — 10 s
5. Remove node: definition back to the snapshot — 8 s
6. Deleted the automation at 18:26 IST, confirmed gone

**Verified**
• Original trigger and nodes byte-identical to the snapshot after the add
• 8 traces across 3 sessions, all Success, no error text
• No other Workflow Builder sessions failing

**Evidence** [Part A session](https://…) · [Part B session](https://…) · 18:28 IST

---
```

PASS with warnings (approved 28 Dec): the status stays PASS; the headline adds the count, and a **Warnings** section comes after **What ran** (or after **Verified** if there is one). One bullet per warning: its kind (`agent code error, recovered` · `platform error, recovered` · `fixture problem`), what happened in one line, the attempt count, and the trace link. Never use ⚠️ here: that icon means AUTH_EXPIRED.

```
✅ **WFB — PASS (1 warning)**

Workflow Builder explained the automation, added the node and removed it. Nothing else changed.

**What ran**
1. Fixture from template: API trigger, Groovy `step one`, 1 s Delay, Respond 200 — 20 s
2. Explain: trigger and all nodes named in order — 14 s
3. Detail question: 1 second, `step one` runs first — 8 s
4. Add in a fresh chat: Groovy `return "sanity node ok"` after the Delay — 26 s
5. Remove: definition back to the snapshot — 14 s

**Warnings**
• Agent code error, recovered: first compile rejected (`UAC4020`), the retry in the same trace saved correctly — 1 of 2 allowed attempts · [trace](https://…)

**Evidence** [Part B trace](https://…) · 02:44 IST

---
```

PASS, table form:

```
✅ **FDE-CRUD — PASS**

AI FDE created an object, worked its records, and deleted it, all in one chat. Every step verified by API, not by the agent's reply.

**Object** `sanity_20261128_1812` (`obj_l489i`): fields name TEXT, amount DOUBLE, status TEXT

| Step | Result | Time |
|---|---|---|
| C1 create object | 3 fields present | 16 s |
| C2 add 2 records | alpha, beta present | 8 s |
| R filter status = open | alpha only | 5 s |
| U update alpha | amount 15, status closed; beta unchanged | 8 s |
| D1 delete beta | 1 record left (one confirmation) | 9 s |
| D2 delete object | records API: `ENTITY_TYPE obj_l489i not found` | 7 s |

**Verified**
• Object list before and after identical: 379 objects, no other change
• 8 traces, all Success; no other failing FDE sessions

**Evidence** [session](https://…) · 18:34 IST

---
```

PASS, single fact:

```
✅ **FDE-UI — PASS**

Copilot panel opens with the greeting and 3 conversation starters.

**Evidence** [screenshot](https://…) · 14:12 IST

---
```

FAIL: same shape. The verdict sentence says what broke; the list or table marks the failed step with ❌ in its line; the error goes in a code block after the list; then **Suspected area** and **Next**.

```
❌ **SB — FAIL**

Build completed in 31 min, but the session trace has 2 error steps and the app did not load.

**What ran**
1. Solution created from the Solutions page, plan auto-started — 6 min
2. Build completed — 31 min
3. ❌ Trace: 2 error steps in `Create Page` (9/17 pages)
4. ❌ Functional 0/8: app did not load

```
<first 40 lines of the error text>
```

**Suspected area** Solution Builder → page pipeline (known defect 5011, see platform-api.md)
**Next** on-call to confirm whether the same error appears in the alert channel

**Evidence** [observability session](https://…) · 23:04 IST

---
```

Upload the screenshot to the thread on FAIL (`slack_get_file_upload_url` → `slack_complete_file_upload`), as a separate reply right after the result.

AUTH_EXPIRED:

```
⚠️ **EVAL — PAUSED**

The API token expired at step "poll experiment runs".

**Still to finish** EVAL, SB
**Needed** a fresh token in the chat; nothing else is affected.

---
```

NOT_COMPLETED (posted the moment a budget expires, or 15 min after a cookie expiry with no new cookie):

```
⏱️ **SB — NOT COMPLETED**

Exceeded the 60 min build limit. The build was still at "Creating pages (9/17)" when time ran out.
This is not a platform failure verdict: the test did not finish.

**Session** [observability session](https://…)
**Next** check the session manually, or re-run SB alone with a longer limit.

---
```

BLOCKED (something outside the platform could not be reached):

```
🚫 **SB-APP — BLOCKED**

Cannot access the application URL from the sanity environment.

**URL** https://e-6a12…-finance.toc.tekioncloud.xyz
**Needs** allow-listing with Tekion DevOps for the sanity runner, then re-run SB-APP.
Publish and the application user were completed; login was not tested.

---
```

SETUP_FAILED (the check could not build its own fixture; not a product verdict):

```
🛠️ **WFB — SETUP FAILED**

The throwaway automation came out with the wrong shape in 3 attempts, so the Workflow Builder was not tested.

**Seen** callable-from-automation trigger and "Respond to automation" end step; expected API trigger and API response
**Kept** [sanity-…-wfb](https://…) for debugging until 18 Dec, definition JSON uploaded below

---
```

Recovered PASS (SB after one rebuild request):

```
✅ **SB — PASS (recovered)**

Solution built; 2 automations failed at first and built after one rebuild request. All 8 functional checks passed.

**What ran**
1. …
2. ❌ First build: `Submit purchase request`, `Decide purchase request` FAILED — 33 min
3. Rebuild requested in the solution chat; both COMPLETED — 6 min
…

**Intermittent defect** Workflow Agent save payload rejected by fastjson 2.0.64 · seen before 9 Dec ([alert](https://…)) · ticket-worthy, not a deploy blocker

---
```

SKIPPED:

```
⏭️ **WFB — SKIPPED**

Workflow Builder agent is not present in this tenant (confirmed by <@U…>).

---
```

## New alert from the alert channel (one reply per failure)

```
🔔 **New failed run — Load Case Sync**

**Failing step** Session variable → Set case payload
**Links** [alert thread](https://…) · [run](https://…)

```
<error message, trimmed>
```

**Depends on** agent `Case Extractor` → knowledge base `Tekion DMS docs`
**Verdict** deployment-suspect — new error signature, first seen 14:20 IST

---
```

Only failed runs get this reply. "Node In Progress" alerts are not failures and are not posted unless the run is still in progress 15 minutes later.

Verdict wording, pick one:

- `deployment-suspect — <why: new signature / touches deployed component / matches SB error>`
- `pre-existing — same error seen before deploy (<link>)`
- `triggered by this sanity run — <check id>, counted against that check`
- `triggered by this sanity run, recovered — <check id>: the agent retried the call and it succeeded; a warning on that check, not counted against it`
- `root cause TBD — next check: <what>`

## Progress (only when the user asks, or after a resume)

`sanity_state.py render --progress`.

## Final (last reply; mention on-call only on ❌)

`sanity_state.py render --final` (it lists retained assets with expiry, and the warnings: the headline reads `✅ SANITY PASSED — <env> · N warning(s)` when every check passed with warnings), then two lines:

```
**Cleanup** deleted (passing checks): dataset, 2 test cases, experiment · retained (failing checks): listed above · not deleted: none
<@oncall> decision needed: rollback or hotfix. Evidence is in this thread.
```

The renderer already ends the final post with `---`; put these two lines before it or send them as one more reply ending with `---`.

The second line only on ❌.
