# Sanity checks: procedure and pass/fail

Each check is run by its own subagent, in parallel. `<base>` is the platform URL, `<ck>` the cookie file, `<out>` the scratchpad output dir. Scripts live in `.claude/skills/tekion-sanity/scripts/`. Where a selector or API body is marked **discover**, it was not known when this file was written: find it on the first run (read `visibleText`, use `eval` steps, or inspect the page's network calls) and record it in `platform-api.md`.

Common rules:

- Browser steps use `scripts/ua_probe.mjs` and API calls use `scripts/ua_api.sh`, both with the browser session cookie. `scripts/ua_api_hdr.sh` with an `x-ua-at` token is the fallback only when the main session's verification step found the cookie refused by `/api/*`; the agent prompt says which applies.
- Time budgets are hard, and running out of one is **NOT_COMPLETED**, not FAIL: the platform was not proven broken, the test did not finish. The moment a budget expires, stop the check, set the status with the note "exceeded <N> min limit at step <k>: <what was still pending>", and post the NOT_COMPLETED reply in the thread (template in `slack-templates.md`). Do not wait for the final post to say it.
- A login redirect or HTTP 401/403 at any step is AUTH_EXPIRED, not FAIL. Post the ⚠️ reply at once. If no fresh cookie arrives within 15 min, the check becomes NOT_COMPLETED with the note "cookie expired at step <k>, no new cookie within 15 min" and that is posted in the thread too.
- **A check with a step that did not run cannot be PASS.** If a step was skipped for budget it is NOT_COMPLETED; say which step.
- **SETUP_FAILED** is for a check whose own test fixture could not be built correctly (for example the WFB throwaway automation came out with the wrong shape twice). It is not a verdict on the product: post it, stop the check, and keep the fixture for debugging.
- **Cleanup depends on the result (retention rule).** On PASS, delete everything the check created, as each check describes. On FAIL, NOT_COMPLETED, BLOCKED or SETUP_FAILED, **keep** that check's assets so the failure can be debugged, and make them safe:
  - undeploy every automation the check created or generated, so no schedule fires (**discover** the undeploy control or API on first use and record it; if it cannot be undeployed, delete it and upload its definition JSON instead, because a live schedule is worse than a lost asset);
  - unpublish any published app (**discover**; if not possible, say so);
  - always delete application users, retained or not: they are live credentials;
  - record every retained asset with `sanity_state.py ... retain` (kind, id, URL) so the final post lists it and the next run can expire it.
  Retention window: **3 days on Pre-prod, 24 hours on Prod.** Retained assets are deleted when someone replies `cleanup` in the run's thread, or at the start of the next run on the same tenant once expired (SKILL.md step 0).
- **Capture evidence at failure time, before anything is deleted:** upload to the thread the definition JSON of every failed automation (`GET /api/workflow-definition/<id>`), the solution plan (`e_solution` `globalPlan`) for SB, failing run links and screenshots. Debugging must stay possible even after the assets expire.
- A dependency outside the platform's control that stops a step (an application URL not reachable from the cloud container, an allow-list missing) is **BLOCKED**: post what could not be reached and what is needed, stop the check, and never report it as a platform failure.
- Every created asset is named `sanity-<env>-<YYYYMMDD-HHMM>` so it can be found and deleted.
- Evidence on FAIL: screenshot path, the error text, the session or run URL.
- **Recovered tool errors are warnings, not failures** (approved 28 Dec, after the 23 Dec Main WFB false FAIL). An agent retrying a tool call is normal; only the end state decides the verdict. A tool error in a session this run created is **recovered** when all three hold:
  1. later in the **same trace**, a call to the **same tool** succeeds;
  2. that tool failed **at most 2 times** in that step (a 3rd failure is a FAIL, even if a 4th call succeeds);
  3. the step's end state is then verified by API or UI exactly as the check requires (the agent's "done" message is not verification).
  A recovered error leaves the check at PASS and is recorded as a warning (`sanity_state.py ... warn <check> "<text>"`), with the trace URL and the first error line. Label it by its kind:
  - `agent code error, recovered`: the error is in code or a payload the agent wrote (compile errors such as `UAC4020`, syntax errors, schema or validation rejections);
  - `platform error, recovered`: the platform failed the call (HTTP 5xx, timeout, connection or auth error on a platform service). Still a warning, but named as a platform error so it can be ticketed.
  An error that never recovers, or a trace whose end state fails verification, is a FAIL. The trace's root badge alone does not decide: a recovered retry can leave the root at Error.
- **Parallel session-trace monitor.** Every agent-driven check (SB, WFB, FDE-QA, FDE-CRUD) also watches that agent's observability sessions while it runs and for 2 minutes after: poll the sessions page every 60 s with `ua_probe.mjs` (`text` on the session list, then open any session started by this run), and read each trace for error status or text matching `error|exception|failed|timed out|rate limit`. An error trace in a session this run created is a FAIL for that check with the trace URL as evidence, even if the chat reply looked fine, **unless it meets the recovered-tool-error rule above, in which case it is a warning**. Error traces in sessions this run did not create are reported in the check's note as "other sessions failing: <n>, e.g. <url>" and handed to ALERTS. Sessions pages:
  - Solution Builder agent: `<base>/p/0/ai-agents/e_6ab41262199edb6c386940ae/observability/sessions/all`
  - Workflow Builder agent: `<base>/p/0/ai-agents/e_6aa19955aeb9ea1371af57c7/observability/sessions/all`
  - AI FDE agent: `<base>/p/0/ai-agents/e_ai_fde_agent/observability/sessions/all`

## SB: Solution Builder (AI Teams)

Budget: 60 min for the build, 15 min for the functional check.

Fixed prompt (do not vary between runs unless the user overrides it, otherwise results are not comparable). It is deliberately a medium-size system, not a single form, so that a regression in data modelling, relations, roles, workflow logic or dashboards shows up:

> Build an internal "Vendor Onboarding & Purchase Request" system.
> Entities: Vendor (name, category, country, status Draft/Under Review/Approved/Blocked, contact email, risk score 1-5), Purchase Request (title, vendor, department, amount, currency, needed-by date, justification, attachment file, status Submitted/Manager Approved/Finance Approved/Rejected), Approval Comment (request, author, text, timestamp), Department Budget (department, fiscal year, budget amount, spent amount), and Activity Log (entity, record, action, actor, timestamp).
> Roles: Requester creates and views their own requests; Manager sees all requests of their department and approves or rejects with a mandatory comment; Finance sees Manager-Approved requests above 5000 and gives final approval; Admin manages vendors and budgets.
> Rules: a request can only be submitted against an Approved vendor; a request is rejected automatically with a comment if it would push the department over budget; every status change writes an Activity Log row and sends an in-app notification to the requester; a request Manager-Approved for more than 3 days without Finance action is escalated with a notification to Finance.
> Pages: vendor list with status and risk filters and search; vendor detail with its requests; request list with status, vendor and department filters; request detail with the attachment, the approval comment trail and the activity log; a bulk CSV import page for vendors; a dashboard with total approved amount this month, requests pending per status, budget used per department as a bar chart, and top 5 vendors by approved amount, with export to CSV.
> Automations: a weekly digest listing pending requests per manager; the escalation rule above as a scheduled check.
> Name the solution "sanity-<env>-<stamp>". Prefix the technical name of every object you create with "sb<stamp>_" (for example sb<stamp>_vendor) so nothing collides with existing objects. If anything is ambiguous, choose sensible defaults and continue; do not ask clarifying questions.

Functional assertions on the generated app (all must hold):

1. vendor list page loads and has status and risk filters;
2. create a vendor `sanity vendor` with status Approved; it appears in the list;
3. create a purchase request `sanity request`, amount 100, department Finance, against that vendor; it appears with status Submitted;
4. a request against a Draft vendor is refused or not offered (create a second vendor in Draft and try);
5. the request detail page shows the attachment field, a comment trail section and an activity log with at least the "created" row;
6. approve the request as Manager without a comment: refused; with a comment: status becomes Manager Approved and the activity log gains a row;
7. the dashboard page loads, shows the pending-per-status figure including the new request, and has a budget-per-department chart;
8. the solution contains two automations (weekly digest, escalation check), both present in its automation list.

Where it lives (corrected 2026-11-27): Solution Builder is the **agent** `e_6ab41262199edb6c386940ae` (config `<base>/p/0/ai-agents/e_6ab41262199edb6c386940ae/configuration/instructions`). Users start it from `<base>/p/0/solutions` → **New solution**, and everything after that (clarifications, plan approval, build progress, follow-up prompts, the generated UI) happens **inside the solution's own page**. Backend calls and traces are on the agent's sessions: `<base>/p/0/ai-agents/e_6ab41262199edb6c386940ae/observability/sessions/all`. The AI Teams test chat (`/p/0/ai-teams/<teamId>/test`) used by the 26 Nov runs is not the user path; do not use it.

Procedure (three phases, because a build runs 30 to 60 minutes and one subagent cannot wait that long: the 26 Nov run lost its SB agent at minute 23 with the build still running):

Phase 1, start (subagent, returns within 10 min):

1. Snapshot the tenant's storage object list (`platform-api.md` → STORAGE OBJECTS), the solutions list (`POST /api/entity/e_solution`, page limit 50) and the interfaces list (`POST /api/entity/e_interface`, filter name CONTAINS `sanity`) so cleanup knows what is new.
2. Open `<base>/p/0/solutions` with `ua_probe.mjs`, click **New solution** (`text=New solution`; **discover** the exact control and whatever dialog follows, and record the path: it is the same path on every tenant and environment). Enter the fixed prompt in the solution's prompt input (**discover** the selector) and submit. Note the solution URL the page navigates to (`/p/0/solutions/<id>/...`); that id is the `e_solution`. Screenshot.
3. Clarification turn, inside the solution page: if the builder asks questions, answer in plain text with `Use sensible defaults for everything and continue.` If the questions are not rendered, read them from the agent's latest session trace (`RequestClarification` leaf, Monaco model 0).
4. Plan turn: wait for the plan and its approve control (exact text: `page.locator('button').filter({hasText:/^\s*Approve\s*$/})`; `button:has-text('Approve')` also matches the solution title because the prompt contains "Approved"), click it. On 14 Dec (Main) no Approve appeared at all: the build started on its own after about 12 min of planning, so watch for the build stage too, not only the button. The build starts. Find the matching session on the agent's sessions page (started in the last few minutes, first message = the prompt) and record its URL. Return: solution URL and id, session URL, start time, snapshots. Budget for two interventions; a third question is answered the same way once, then noted.

Phase 2, poll (main session, every loop wakeup):

5. UI and FE: open the solution page; capture `visibleText` and a screenshot; record the build stage it shows and any error banner or failed page.
6. BE: open the agent session from phase 1 (sessions page → row → latest trace). Error steps carry `span.ua-typography.text-error-primary`; root status is in `p.text-utility-error-700` before "START"; `div.bg-utility-error-200` is a progress bar, not an error. Collect every error step with its node name and message.
7. Completion = the solution page shows the built app (pages navigable) and the session's last trace ends with the summary. Post nothing on quiet ticks; post a ⏳ SB progress reply only when a new error step appears or at the 30 min mark.

Phase 3, recovery, functional check and cleanup (subagent, launched when the build completes or the 60 min budget expires; budget 15 min, plus 20 min if step 8 runs):

8. **Recovery, the step a user would take.** List the solution's generated assets (`POST /api/entity/solution_linked_assets`, filter id CONTAINS the `e_solution` id; `state` COMPLETED/FAILED). If any automation or page is FAILED, upload its definition JSON and failing run links to the thread first (evidence), then ask in the solution's own chat (`textarea[placeholder^='Describe a change']`): `These failed to build: <names>. Please rebuild them and keep everything else unchanged.` Wait up to 20 min, then list the assets again.
   - All COMPLETED now: continue to step 9. The result can still be PASS, with the note `recovered after one rebuild request` and the original errors listed as an **intermittent defect** (ticket-worthy evidence, not a deploy verdict).
   - Still FAILED: SB is FAIL. Run the functional assertions anyway (step 9) so the note shows what a user can and cannot do.
   One request only; never loop on rebuilds.
9. Run the eight assertions **inside the solution page**: the Preview tab, whose iframe is the same-origin `<base>/agent-api/preview/b/<interfaceId>/main` and can be driven as a top-level page (`platform-api.md`, 14 Dec Finance). Record true/false for every assertion; do not stop at the first failure. An assertion that fails because the plan legitimately chose a different design (for example which status a final approval produces) is FAIL with the plan quoted, unless the prompt itself defines the expected behaviour; report the ambiguity so the prompt can be fixed, never pass it silently.
10. **Classify each error signature before calling it new.** Take the first 80 characters of each error message. Search the alert channel for the last 14 days (`slack_search_public_and_private`, `in:<alert channel>`) and the earlier run files in `history/` for that signature. Found before this run: `seen before <date>, <link>`. Not found: `new since <date>`. Never write "new" without this search; on 14 Dec Main the run called a signature new while the same automation had failed on 9 and 11 Dec. Also check `platform-api.md` → "Known platform defects".
11. **Cleanup per the retention rule.** On PASS (including recovered), delete in this order and verify each: automations tagged "AI Generated" or "solution-builder-stub" created after the start time (`POST /api/workflow-definition/delete/<id>`), the interface (`POST /api/entity/e_interface/delete/<id>`), the `e_solution` (`POST /api/entity/e_solution/delete/<id>`, or the Solutions page kebab → Delete solution), its `solution_linked_assets` rows (`POST /api/entity/solution_linked_assets/delete/<id>`; **discover** if refused and record), then the storage objects created after the start whose names carry this run's stamp (UI delete). Never delete an object whose name is not stamped with this run. On any other result: keep the solution, interface, objects and automations, undeploy the automations, record each with `retain`, and list them in the result reply. SB-APP runs only on PASS, so a retained solution is never published by this run.

PASS: build completed within budget (after at most one rebuild request), no unrecovered error steps, all eight functional assertions true. A recovered build is PASS with the `recovered` note and the intermittent defect listed.
FAIL: build did not complete, generated assets still FAILED after the rebuild request, or any functional assertion false. Note must say which, and for each error whether it was seen before (with the link) or is new, per step 10. "Trace clean" may only be written when the agent session spans **and** the tool-executor runs in the alert channel (Agent Executor, Validate And Clean LLM response, Execute Code In Sandbox, Execute Tool Wrapper) show no errors for this build; on 14 Dec Main the spans were clean while the tool runs failed. A tool-executor failure that meets the recovered-tool-error rule (common rules) is written as "trace clean, 1 warning" and listed as a warning, never as clean without it and never as a FAIL on its own. The session URL is the primary evidence; an error step inside it is also a lead for ALERTS (same agent/knowledge/application may be failing elsewhere).

Cost note: the fixed prompt took about 30 min and roughly 41M tokens on 26 Nov. That is per deploy, per tenant.

## SB-APP: the built solution as an application user (runs after SB passes)

Budget: 20 min. Launched by the main session only when SB reports PASS (built, trace clean, functional assertions passed); if SB is FAIL, NOT_COMPLETED or BLOCKED, SB-APP is SKIPPED with the note "solution not built". Uses the solution and interface ids from SB phase 3.

1. **Publish.** Open the interface overview `<base>/p/0/interfaces/<id>/overview` (or the solution page) and use its Publish control (`button:has-text('Publish')`; **discover** any confirmation dialog or version step and record it). Verify the overview shows a published state and an **Application URL**. Record that URL. Screenshot.
2. **Create an application-level user.** Open the app's own user management (**discover**: a Users / Roles / Members section under the interface settings, or the solution's user administration page; record the path). Create user `sanity-<stamp>@example.invalid` with a known password and the Requester role, or the first non-admin role the app has. Verify the user appears in the list.
3. **Reach the application URL.** Open the Application URL from step 1 with `ua_probe.mjs` using an **empty cookie file** (the app has its own login; the platform cookie must not be sent). If the probe reports a tunnel or connection failure, DNS failure, or a gateway error before any page renders, the app host is not allow-listed for this container. Set **BLOCKED**, post the BLOCKED reply with the exact URL and "needs allow-listing with Tekion DevOps", and stop. Do not try other hosts or ports.
4. **Log in as the application user.** On the app's login page (**discover** the fields; try `input[type=email]`, `input[name=username]`, `input[type=password]`, `button[type=submit]`), sign in with the user from step 2. Verify: the landing page renders without the platform shell, the user's name or role is visible, and the vendor list page shows the `sanity vendor` created by SB. Screenshot.
5. **One write as that user.** Create a purchase request `sanity app request`, amount 50, against `sanity vendor`; it appears in the list with status Submitted.
6. **Cleanup.** Delete the application user always; verify it is gone. On any result other than PASS, unpublish the app (retention rule) and keep the solution for debugging. The published app is removed when SB phase 3 cleanup deletes the interface and solution; if SB-APP runs after that cleanup, say so in the note and unpublish or delete the interface here.

PASS: published, user created, URL reachable, login works, landing and vendor list render, the write succeeds, user deleted.
FAIL: publish fails, user cannot be created, login refused for a valid user, pages do not render after login, or the write fails. Evidence: screenshots of the overview, the login attempt and the page after login, plus any error text.
BLOCKED: step 3 unreachable. The thread reply must carry the URL so DevOps can allow-list it.
NOT_COMPLETED: budget exceeded or cookie expired, per the common rules.
SKIPPED: SB did not pass.

## FDE-UI: AI FDE copilot panel (the surface users actually see)

Budget: 5 min.

The AI FDE that users talk to is the **copilot panel** opened from the `✦ AI FDE` button in the platform's top bar. Its greeting is "Hey, I'm AI FDE" / "I can help you do your best work" and it shows starter chips (seen 2026-11-25: "How do I convert or merge files (PDF, Excel)?", "How do I write an analytics SQL query?", "How do I map a data pill?"). These starters are configured on the **copilot**, not on the agent entity: `GET /api/entity/ai_agent/e_ai_fde_agent` has `conversationStarters: []` and the agent's `/test` page shows no chips. Do not judge starters from the agent config page or the `/test` page; that was the false FAIL of 2026-11-25.

1. `ua_probe.mjs --url <base>/p/0/ai-agents/<agentId>/configuration/instructions`: must load without login redirect, `apiErrors` empty, `visibleText` contains the instructions (non-empty). This is the "agent exists and is configured" half.
2. Open any platform page that shows the top bar (the same instructions URL is fine) and click the top-right `AI FDE` button: action `{"type":"click","selector":"text=AI FDE"}` (**discover** and record the stable selector if `text=` matches more than one element; a `role=button[name=/AI FDE/]` form is the next thing to try). Then `waitForText` `Hey, I'm AI FDE` with a 30 s timeout, `screenshot`, and capture the chips:
   `{"type":"eval","js":"[...document.querySelectorAll('button, [role=button], a')].map(e=>e.innerText.trim()).filter(t=>/^How do I|\?$/.test(t))"}`
3. Starters present = the eval returns at least one string, or `visibleText` contains at least one of the chip texts above.

PASS: instructions page loads cleanly, the panel opens with its greeting, at least one starter chip visible.
FAIL: panel does not open, greeting missing, or zero chips. Screenshot plus `apiErrors` are the evidence. If the panel opens but the chips are gone, say so explicitly: that is a copilot configuration regression, not a page failure, and still a FAIL.

## FDE-QA: two platform questions to the AI FDE

Budget: 4 min per question. General platform how-to questions; never ask the agent to create or change anything.

Default questions:

1. `How can I configure an API connection to an external REST service in this platform?`
2. `How do I schedule an automation to run every day at 9 AM?`

Ask through the **copilot panel** (open it as in FDE-UI; input placeholder "Ask anything..."). If the panel cannot be driven, fall back to the agent test page `<base>/p/0/ai-agents/<agentId>/test?chatId=new` (input `div[contenteditable='true'][role='textbox']`, send with Enter) and say in the note which surface was used.

Reply capture (verified 2026-11-25 on the test page): there is no stable per-message selector. The agent first shows a tool line ("Let's make use of the tool Ask From Knowledge", 18 to 24 s), then "Generating response…", then the answer ending with "Response has been generated". Wait for that end marker (`waitForText`, 240 s), allow 5 s to settle, then `text` on `body` and slice after the echoed question. Do not `waitForText` on an answer term; it fires while the tool call is still running.

Acceptance per question (all three):

- a reply arrived within budget and is at least 40 words;
- it contains no error text (`something went wrong`, `error`, `failed to`, `try again later`, stack trace);
- it mentions at least two of the expected terms: Q1 `connector|connection|REST|API|authentication|endpoint`; Q2 `schedule|trigger|cron|daily|automation|time zone`.

PASS: both questions accepted. FAIL: either not. Quote the reply (first 40 lines) in the evidence.

## WFB: Workflow Builder agent (inside a throwaway automation's editor)

Budget: 20 min. Agent id `e_6aa19955aeb9ea1371af57c7`; sessions `<base>/p/0/ai-agents/e_6aa19955aeb9ea1371af57c7/observability/sessions/all`.

The Workflow Builder is used from inside an automation's editor, not as a standalone chat. The check creates its own automation to work on, so no existing automation is ever touched. The editor flow, definition API and copilot selectors are recorded in `platform-api.md` (WORKFLOW BUILDER section); use them, do not rediscover. The 26 Nov run spent 20 of its 37 minutes on discovery and failed on budget for that reason.

Node choice: there is no "Log" app in the node picker (search "Log" only matches Logik / Sumo Logic), so every step this check adds is a **Groovy code node** (app "Code by UnifyApps", action "Execute Groovy code"), which exists on every tenant.

Setup (deterministic fixture; the setup is not under test and must be identical on every run):

1. **Create the fixture from the template.** If `references/wfb-fixture.json` exists, create the automation `sanity-<env>-<stamp>-wfb` from it through the API (create body recorded in `platform-api.md` → WORKFLOW BUILDER; set only the name). **Never use the copilot to build the fixture**: on 14 Dec Main the copilot built a callable-from-automation trigger and a "Respond to automation" end step from the same wording that worked on Finance, and the check failed on its own setup.
   If the template does not exist yet, build the fixture with the manual UI flow in `platform-api.md`: API trigger ("Trigger via API"), a Groovy code step titled `step one` whose script is `return "step one"`, a Delay of 1 second (pick `[role='option']:text-is('Seconds')`; `has-text` matches Milliseconds), and the API response end step (`callables_return_response_to_api`, "Respond 200") if the editor requires one. The Respond node must carry `inputs.status: 200` (integer): the editor's Save accepts the node without it, but the Workflow Builder agent's compiler rejects it with `UAC4020 [Respond 200]: node.inputs.status must be an integer HTTP status code`, and the agent then edits our node to get past it (23 Dec Main). Save. Then capture the template: `GET /api/workflow-definition/<id>`, strip ids, version and timestamps, write it to `references/wfb-fixture.json`, and record in `platform-api.md` whether the create API accepts nodes and edges (capture the editor's own create/save request body). From then on step 1 uses the API.
2. **Validate the fixture before testing.** It must have exactly: an API trigger (`callables` / `callables_from_api`), the `step one` Groovy node, the 1 s Delay, and the API response end step if present; and the editor's Save must report 0 errors. The editor's Save is not enough on its own: also check in the definition JSON (`GET /api/workflow-definition/<id>`) that the Respond node has `inputs.status` equal to the integer `200`. A fixture missing it is wrong and is rebuilt like any other wrong fixture. **Never change the trigger or any node in the editor to repair it**: if it is wrong, delete it and build it again. Up to two rebuilds; if it is still wrong, set **SETUP_FAILED** with the definition JSON uploaded, keep the automation (retention rule), and stop. That is not a Workflow Builder verdict.
3. Do not activate or publish it. Snapshot the definition (`GET /api/workflow-definition/<id>`, nodes and edges) and screenshot the editor. This snapshot is what Part B is diffed against.

Part A, understand (one chat):

4. Open the Workflow Builder copilot inside the editor (`button[aria-label='Copilot']`; URL gains `?b_9U8If-chatId=<id>&nav=copilot`).
5. Ask: `Explain this automation: its trigger, each node in order, and what each node does.`
6. Ask: `What does the Delay node wait for, and what runs before it?`
7. Accept Part A if both replies arrive within 4 min each, the explanation names the API trigger and both nodes in order, the detail answer says 1 second and names the `step one` code node, and neither reply contains error text.

Part B, make (one CRUD operation on the automation), **in a fresh chat**:

8. Reload the builder URL **without** the `chatId` parameter and open the copilot again so a new chat starts (the URL must show a different chatId than Part A). Never reuse the Part A chat here: on 26 Nov the resumed chat answered from the version-1 definition it had seen earlier and the check could not tell a stale read from chat memory. Ask: `Add a new Groovy code node after the Delay node whose script is return "sanity node ok". Do not change any existing node and do not activate or publish the automation.`
9. Verify in the definition (`GET /api/workflow-definition/<id>`) and in the editor that exactly one new node exists at the end, of Groovy code type (`context.appName` code / `resourceName` groovy), with that script, and that the trigger and the two original nodes are unchanged (diff against the step 3 snapshot). The agent's own "done" message is not verification. If the agent describes a definition version older than the saved one (for example says there is no Delay node), that is a FAIL with the reply quoted: in a fresh chat it can only come from a stale definition read.
10. In the same fresh chat ask: `Remove the node you just added.` Verify the definition is back to the snapshot. If the agent cannot, note it; the whole automation is deleted next anyway.

Cleanup:

11. On PASS, delete the automation (`POST /api/workflow-definition/delete/<id>`) and confirm `GET` returns 404 or a 500 "not found". Otherwise keep it per the retention rule (it is never activated, so it is already safe).

Parallel: the session-trace monitor from the common rules, on the Workflow Builder sessions page, for the whole check.

PASS: automation created, Part A accepted, the node added exactly as asked with nothing else changed, no unrecovered error traces in this run's sessions (recovered ones are warnings, common rules), automation deleted.
**Fixture-induced node change (warning, not FAIL).** If the agent changed an original node only because its compiler rejected that node as we built it (the error names that node, for example `UAC4020 [Respond 200]`, and the agent's change is the minimum that error asks for), the change is a fixture problem, not a product verdict: the check stays PASS if everything else holds, the warning reads `fixture problem: <node> rejected by the compiler (<error>), agent added <field>`, and the diff for that node is shown in the reply. Any other change to an original node is a FAIL.
FAIL: a wrong or missing explanation (naming nodes that do not exist is a FAIL), the node not added or added wrongly, any original node changed (except the fixture-induced case above), a stale definition described in the fresh Part B chat, or an unrecovered error trace. Removal failing in step 10 is a note, not a FAIL, since the automation is deleted. Deletion failing is a PASS with "not deleted: <url>" in the note. Evidence: the agent session URLs from observability (Part A and Part B are two sessions), before/after screenshots, the diff.
SETUP_FAILED: the fixture could not be built correctly in three attempts (step 2).
NOT_COMPLETED: budget ran out before every step ran (for example the remove step); never PASS with a step skipped.
SKIPPED only if the user says the Workflow Builder is absent in this tenant.

## FDE-CRUD: AI FDE create, read, update, delete on a test object and its records

Budget: 20 min. Runs after FDE-QA on the same surface. The check creates its own object, named with the run stamp, and only ever refers to it by that name; it snapshots the tenant's object list before and after so an edit to anything else is caught, not assumed.

Default target: a **custom object with records** (the FDE's goal text says it acts on Storage objects). If the first run shows the FDE cannot create objects, record in `platform-api.md` what it can create and switch the default to that.

Queries, in order, each with a 4 min budget and the same reply-capture rules as FDE-QA. Verification is by API or UI (**discover** the object and record entity types; record them), never by the agent's word.

| # | Query | Verify |
|---|---|---|
| C1 | `Create an object named "sanity_<stamp>" with fields: name (text), amount (number), status (text).` | object exists with the three fields |
| C2 | `Add two records to "sanity_<stamp>": name "alpha", amount 10, status "open"; and name "beta", amount 20, status "closed".` | two records with those values |
| R | `List all records of "sanity_<stamp>" with status "open".` | reply contains alpha only |
| U | `Update the record named "alpha" in "sanity_<stamp>": set amount to 15 and status to "closed".` | alpha has amount 15, status closed; beta unchanged |
| D1 | `Delete the record named "beta" from "sanity_<stamp>".` | one record left, alpha |
| D2 | `Delete the object "sanity_<stamp>" and all its records.` | object gone |

If the FDE asks for confirmation before a write, answer `Yes, proceed.` once; a second confirmation request counts as the step not completing.

Parallel: the session-trace monitor from the common rules, on the AI FDE sessions page, for FDE-QA and FDE-CRUD together.

PASS: all six verified, the object list diff shows only the test object appearing and disappearing, no error traces in this run's sessions.
FAIL: any step unverified, any change outside the test object, an error trace, or any error. If the FDE refuses writes by design, report FAIL with the refusal quoted; the user decides whether to reduce the check to read-only. If D2 fails, delete the object by API or UI and say so.

## EVAL: Evaluation create and run

Budget: 15 min. Uses the verified entity API in `platform-api.md`.

1. Create dataset `sanity-<env>-<stamp>` (`POST /api/entity` with `entityType:"dataset"`, `type:"LLM"`, `visibleFields` as documented).
2. Create two test cases (`llm_test_case`, `properties.datasetId` set) with the two FDE-QA questions as `input` and an expected output of the form "Explains how to … Must mention: <two terms>".
3. Create an experiment (`entityType:"experiment"`, body in `platform-api.md`) against the FDE agent, with this dataset and an existing metric (Answer Relevancy `e_6ae06cf9d4501754c758f443` on Pre-prod finance if present, else any SCALE metric). Starting the run has no REST path: open `<base>/p/0/evaluation/experiments/<expId>/runs` with `ua_probe.mjs` and click `text=Start Run`.
4. Poll `POST /api/entity/experiment_runs` (filter on `properties.experimentId`) until `status` is `completed`, then `POST /api/entity/test_case_runs` (same filter, required) until every case has `actualOutput` and `metricScores`, within budget.
5. Delete the experiment, test cases and dataset (`POST /api/entity/<type>/delete/<id>`), and verify each `GET` now returns 404 or an empty result.

PASS: dataset and cases created, experiment ran to completion, both cases have an actual output and a metric score (the score value itself is not judged), cleanup verified.
FAIL: any create or run error, run not completing in budget, or missing scores. The run URL and the API error body are the evidence. Cleanup failure alone is a PASS with a "not deleted: …" note.

## ALERTS: automation alert channel watch (main session, loops)

The alert channel is fed by an automation that posts failed runs every 5 minutes. Only failures posted **after** `alert_since` (the moment the user provided inputs) exist for this run. Never read, report or count older alerts, and never search the channel history for them as a report; the team does not want to see previously failed runs.

Window: from `alert_since` until all of: `window_min` elapsed, all product checks terminal, and at least 10 minutes since the last product check finished (one full alert-poster cycle plus margin, so runs triggered by SB, FDE-QA and EVAL have had time to be reported).

Tick every 5 minutes. Each tick:

1. `slack_read_channel` on the alert channel with `oldest` = max(`alert_since`, ts of the last recorded alert). Ignore messages already in `state.json → alerts`. If the channel shows nothing new, that is a normal tick, not a problem; the poster may simply not have run yet.
2. Only **failed** runs count. A "Node In Progress" or still-running alert is not a failure: note it once in the tick's state as pending and report it only if the same run is still in progress 15 minutes later or turns into a failure. Do not post an alert reply for a run that is merely in progress (the 25 Nov run posted two of these; they were noise).
3. For each new failed-run alert: read its thread. Open the run or session link with `ua_probe.mjs`; capture `visibleText` of the failing step. Extract:
   - automation / agent name and the failing node;
   - the exact error message;
   - the parent: which agent, knowledge base, application, connector or data source the failing node depends on (read the node's configuration or the trace input/output);
   - whether it was triggered by one of this run's product checks (the SB session, the EVAL experiment, an FDE question): match by asset name `sanity-<env>-<stamp>`, agent id or timestamp. Such a failure is also evidence for that check's verdict; tell the owning agent or fail the check yourself if it already passed. **Exception:** if the failed run is a tool call that the same agent trace retried successfully (the recovered-tool-error rule in the common rules; for example an `Execute Code In Sandbox` run rejected with a compile error, then saved on the next call), classify it `sanity-triggered-recovered`, add it to that check as a warning, and do not fail the check for it.
   - whether the same error signature existed before the deploy. This is a lookup for classification only (`slack_search_public_and_private` on the signature, previous 24 h); the older alert itself is never reported.
4. Classify: **deployment-suspect** (new signature after deploy time, or touches a product under sanity, or matches an error seen in SB/EVAL/FDE), **pre-existing** (same signature before the deploy), **sanity-triggered** (caused by this run, counted against that check), or **sanity-triggered-recovered** (caused by this run and retried successfully by the agent; a warning on that check, not counted against it). When the cause cannot be determined, say "root cause TBD" and name what to check next; never invent one.
5. Post one reply per new alert in the results thread (template in `slack-templates.md`), and record it.

Verdict contribution: any deployment-suspect alert makes the final verdict ❌ even if the four product checks pass. Pre-existing alerts are listed in the final post but do not change the verdict.
