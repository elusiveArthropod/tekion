# Raising a Sentinel RCA in #tekion-delivery (C0A1EPNSLJ1)

Draft-only. The diagnoser writes the draft into the Issue thread; nothing reaches #tekion-delivery until a person approves it there.

Learned from how the team raises issues in the channel (Nov–Dec 2026 posts by Ankit, Jaimin, Jay, Meet).

## When to draft
Only when the diagnosis outcome is **needs action** AND the root cause is a bug or a platform/service fault the devs must fix,
with confidence high and evidence attached. Never for expected, needs-info, credentials the product team can fix, or client data problems.

## Shape (keep this order, Slack mrkdwn)

```
`<Env> | <Area> | <short title>`  [:alert: only if critical: prod down, client-raised, or no success in N days]
<dev group tag> <one polite ask: "Can you please check / investigate …"> <1–3 sentences: what fails, where (automation + node), since when, how often, impact>
<the specific question for devs: e.g. "Please confirm the expected input format and advise on the safest fix.">

Automation : <automation link|automation name>
Failed run : <run link with activeStep=<nodeId>|Link>
<Parent run / chain : <link|parent name> → <link|child name>   only when the chain matters>
<Normal run : <link|last successful run>   when a good-vs-bad comparison exists>
```{ trimmed error JSON: errorCode, errorId, message, rootCauseMessage. Max ~15 lines, no stack traces }```
Root cause (Sentinel): <one or two sentences, the broken point and the evidence>
cc <leads>
```

Examples of the title line seen in the channel: `Pre-Prod env`, `Prod | Automation failure`,
`Critical | Prod Env | Convert HTML to PDF Node failure`, `Raised by Client | Prod env | Storage node took more time`.

## Include
- Env (Pre-Prod / Prod / UAT), automation name, failing node name, run link with `activeStep`.
- Frequency and since when ("consistently failing", "no runs succeeded in the last 30 days", "N failures since 03 Dec").
- The trimmed error block and the one-line root cause with the evidence (value that was wrong, which step produced it).
- A good-vs-bad run pair when the diagnosis found one.
- The exact ask to devs.

## Never include
- Secrets, tokens, cookies, connection credentials, full request headers.
- Client personal data from node inputs (names, emails, amounts); describe the shape instead ("metadata arrived as a string").
- Full stack traces or whole payloads; trim to the lines that show the cause.
- Speculation stated as fact; if confidence is not high, do not draft.

## Approval
- The draft is posted in the Issue thread with buttons: **Post to #tekion-delivery**, **Edit**, **Cancel**.
- Only a person's click on **Post** sends it. Edit = the person replies `@Sentinel edit: …` with changes, Sentinel re-drafts.
- After posting: the delivery link goes into the Issue thread and on the Issue record; state stays `tracked`.

## Open (to confirm with the user)
- Which dev group to tag per area (the channel uses several: S0C5FJH9NS1, S0C608TBC58, S0C5UE20D7H, S0C6DG63XB6, S082AN66QV6, S0BJN249T44, S06SV01F99B, S0C5HK06GJF, S0C6UMTT6UQ, S0C14HFNQRG).
- Who is cc'd by default (the channel usually cc's Shikha, Harsh Bansal, Vaibhav Dhand).
- Who may approve the post.
