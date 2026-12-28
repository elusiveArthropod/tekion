#!/usr/bin/env python3
"""Run-state tracker for a Tekion sanity run. One JSON file per run, rendered for Slack.

  sanity_state.py <state.json> init --env PRE-PROD --base-url URL --checks "SB,SB-APP,WFB,FDE-UI,FDE-QA,FDE-CRUD,EVAL,ALERTS" [--window-min 60]
  sanity_state.py <state.json> set  <check> <status> ["note"] [--evidence URL]   status: PENDING RUNNING PASS FAIL AUTH_EXPIRED SKIPPED NOT_COMPLETED BLOCKED SETUP_FAILED  (times render in IST)
  sanity_state.py <state.json> warn <check> "<text>"   add a warning (recovered tool error, fixture problem); the check keeps its status
  sanity_state.py <state.json> slack-ts <ts>          remember the Slack root post ts
  sanity_state.py <state.json> render [--plan|--progress|--final] [--max-chars 1500]
        print a Slack-formatted message; over --max-chars it is split on line boundaries into parts
        separated by a "=====PART n/N" line, each to be sent as its own reply, in order
  sanity_state.py <state.json> remaining                print checks not yet in a terminal state
  sanity_state.py <state.json> alert-since              print the Slack ts to use as `oldest` for the alert channel
  sanity_state.py <state.json> retain <check> <kind> <id> <url>   keep an asset for debugging (72 h Pre-prod, 24 h Prod)
  sanity_state.py <state.json> export-history <dir>      write the run record history/<env>-<stamp>.json
"""
import json, sys, argparse, datetime as dt

TERMINAL = {"PASS", "FAIL", "SKIPPED", "NOT_COMPLETED", "BLOCKED", "SETUP_FAILED"}
ICON = {"PENDING": "⬜", "RUNNING": "⏳", "PASS": "✅", "FAIL": "❌", "AUTH_EXPIRED": "⚠️", "SKIPPED": "⏭️",
        "NOT_COMPLETED": "⏱️", "BLOCKED": "🚫", "SETUP_FAILED": "🛠️"}
LABEL = {
    "SB": "Solution Builder — new solution from the Solutions page, agent traces clean, 8 functional checks in the solution",
    "SB-APP": "Solution app — publish, create an application user, log in through the app URL, app works",
    "WFB": "Workflow Builder agent — on a throwaway automation: explain it, add one node, remove it, traces clean",
    "FDE-UI": "AI FDE — copilot panel opens with conversation starters",
    "FDE-QA": "AI FDE — two platform how-to questions answered, traces clean",
    "FDE-CRUD": "AI FDE — create a test object, add/update/delete records, delete it, traces clean",
    "EVAL": "Evaluation — dataset + cases created, experiment run, scores present",
    "ALERTS": "Alert channel — new failed runs since start, each with root cause",
}
IST = dt.timezone(dt.timedelta(hours=5, minutes=30), "IST")

def now():
    return dt.datetime.now(IST).strftime("%d %b %Y, %H:%M IST")

def hhmm(iso):
    try:
        return dt.datetime.fromisoformat(iso).astimezone(IST).strftime("%H:%M IST")
    except Exception:
        return iso

PART_SEP = "=====PART"

def split_parts(lines, max_chars):
    """Split rendered lines into chunks under max_chars, on line boundaries only.
    A continuation chunk starts with "(continued)" so it reads correctly as its own reply.
    A single line longer than max_chars is truncated with an ellipsis; it should never happen with
    the note length rule, but a truncated line is better than a Slack rejection at midnight."""
    parts, cur = [], []
    for line in lines:
        if len(line) > max_chars - 1:
            line = line[: max_chars - 2] + "…"
        candidate = "\n".join(cur + [line])
        if cur and len(candidate) > max_chars:
            parts.append("\n".join(cur))
            cur = ["_(continued)_", line]
        else:
            cur.append(line)
    if cur: parts.append("\n".join(cur))
    return parts

def load(p):
    with open(p) as f:
        return json.load(f)

def save(p, s):
    with open(p, "w") as f:
        json.dump(s, f, indent=2)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("state"); ap.add_argument("cmd"); ap.add_argument("rest", nargs="*")
    ap.add_argument("--env"); ap.add_argument("--base-url"); ap.add_argument("--checks")
    ap.add_argument("--window-min", type=int, default=60); ap.add_argument("--evidence")
    ap.add_argument("--max-chars", type=int, default=1500, help="split rendered posts over this size on line boundaries")
    ap.add_argument("--plan", action="store_true"); ap.add_argument("--progress", action="store_true"); ap.add_argument("--final", action="store_true")
    a = ap.parse_args()

    if a.cmd == "init":
        checks = [c.strip() for c in (a.checks or "SB,SB-APP,WFB,FDE-UI,FDE-QA,FDE-CRUD,EVAL,ALERTS").split(",") if c.strip()]
        started_iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        s = {"env": a.env, "base_url": a.base_url, "started": now(), "started_iso": started_iso,
             "alert_since": started_iso, "alert_since_slack_ts": f"{dt.datetime.now(dt.timezone.utc).timestamp():.6f}",
             "window_min": a.window_min, "slack_ts": None,
             "checks": {c: {"status": "PENDING", "note": "", "evidence": [], "updated": now()} for c in checks},
             "alerts": [], "retained": []}
        save(a.state, s); print(f"initialised {len(checks)} checks"); return

    s = load(a.state)
    if a.cmd == "set":
        check, status = a.rest[0], a.rest[1].upper()
        note = a.rest[2] if len(a.rest) > 2 else ""
        c = s["checks"].setdefault(check, {"status": "PENDING", "note": "", "evidence": []})
        c["status"] = status; c["updated"] = now()
        if note: c["note"] = note
        if a.evidence: c["evidence"].append(a.evidence)
        save(a.state, s); print(f"{check} -> {status}"); return
    if a.cmd == "warn":
        check, text = a.rest[0], a.rest[1]
        c = s["checks"].setdefault(check, {"status": "PENDING", "note": "", "evidence": []})
        c.setdefault("warnings", []).append(text); c["updated"] = now()
        save(a.state, s); print(f"{check} warning {len(c['warnings'])}"); return
    if a.cmd == "slack-ts":
        s["slack_ts"] = a.rest[0]; save(a.state, s); return
    if a.cmd == "retain":
        # retain <check> <kind> <id> <url>   kind: solution, interface, automation, object, dataset, experiment, ...
        check, kind, rid, url = a.rest[0], a.rest[1], a.rest[2], a.rest[3]
        hours = 24 if "PROD" in (s.get("env") or "").upper().replace("PRE-PROD", "").replace("PREPROD", "") else 72
        exp = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=hours)).isoformat(timespec="seconds")
        s.setdefault("retained", []).append({"check": check, "kind": kind, "id": rid, "url": url,
                                             "retained_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                             "expires": exp, "deleted": None})
        save(a.state, s); print(f"retained {kind} {rid} until {exp}"); return
    if a.cmd == "export-history":
        import os, re as _re
        outdir = a.rest[0]; os.makedirs(outdir, exist_ok=True)
        env_slug = _re.sub(r"[^a-z0-9]+", "-", (s.get("env") or "env").lower()).strip("-")
        stamp = dt.datetime.fromisoformat(s["started_iso"]).astimezone(IST).strftime("%Y%m%d-%H%M")
        path = os.path.join(outdir, f"{env_slug}-{stamp}.json")
        rec = {"env": s.get("env"), "base_url": s.get("base_url"), "started": s.get("started_iso"),
               "thread_ts": s.get("slack_ts"), "checks": s["checks"], "alerts": s.get("alerts", []),
               "retained": s.get("retained", [])}
        with open(path, "w") as f: json.dump(rec, f, indent=2)
        print(path); return
    if a.cmd == "alert-since":
        last = max([x.get("ts", "0") for x in s["alerts"]] + [s["alert_since_slack_ts"]]); print(last); return
    if a.cmd == "remaining":
        print("\n".join(k for k, v in s["checks"].items() if v["status"] not in TERMINAL)); return
    if a.cmd == "render":
        # Standard markdown: the slack_send_message tool converts **bold**, _italic_, [label](url),
        # > quotes and a `---` horizontal rule. Slack mrkdwn (*bold*, <url|label>) is NOT converted.
        checks = s["checks"]
        lines = []
        def check_line(k, v, with_status):
            line = f"{ICON[v['status']]}  `{k}`"
            if with_status:
                n = len(v.get("warnings", []))
                line += f"  **{v['status']}**" + (f" ({n} warning{'s' if n > 1 else ''})" if n else "")
            else: line += f"  {LABEL.get(k, k)}"
            if with_status and v["note"]: line += f" — {v['note']}"
            if with_status and v["evidence"]: line += f" · [evidence]({v['evidence'][-1]})"
            return line
        if a.plan:
            lines += [f"🧪 **Tekion Platform Sanity — {s['env']}**",
                      f"_Started {s['started']}_", "",
                      f"**Target** {s['base_url']}",
                      f"**Alert watch** from now · every 5 min · at least {s['window_min']} min, and 10 min past the last check", "",
                      f"**Checks running in parallel ({len(checks)})**", ""]
            lines += [check_line(k, v, False) for k, v in checks.items()]
            lines += ["", "> Each check posts its result in this thread the moment it finishes.",
                      "> If a credential expires mid-run, the affected check posts ⚠️ with what is still left."]
        else:
            done = sum(1 for v in checks.values() if v["status"] in TERMINAL)
            fails = [k for k, v in checks.items() if v["status"] == "FAIL"]
            incomplete = [k for k, v in checks.items() if v["status"] in ("NOT_COMPLETED", "BLOCKED", "SETUP_FAILED")]
            if fails: head = "❌ **SANITY FAILED"
            elif done == len(checks) and incomplete: head = "⏱️ **SANITY INCOMPLETE"
            elif done == len(checks): head = "✅ **SANITY PASSED"
            else: head = "⏳ **SANITY IN PROGRESS"
            nw = sum(len(v.get("warnings", [])) for v in checks.values())
            lines += [f"{head} — {s['env']}**" + (f" · {nw} warning{'s' if nw > 1 else ''}" if nw else ""), f"_{done}/{len(checks)} checks finished · {now()}_", ""]
            lines += [check_line(k, v, True) for k, v in checks.items()]
            if a.final:
                rem = [k for k, v in checks.items() if v["status"] not in TERMINAL]
                sus = [x for x in s["alerts"] if x.get("classification") == "deployment-suspect"]
                rec = [x for x in s["alerts"] if x.get("classification") == "sanity-triggered-recovered"]
                lines += ["", f"**Alert watch** {hhmm(s['alert_since'])} → {now()[-9:]} · {len(s['alerts'])} new failed run(s), {len(sus)} deployment-suspect" + (f", {len(rec)} recovered by the agent" if rec else ""),
                          "_Alerts from before this run were intentionally not read._"]
                warns = [(k, w) for k, v in checks.items() for w in v.get("warnings", [])]
                if warns:
                    lines += ["", f"**Warnings** {len(warns)} · recovered or fixture-related, not counted as failures"]
                    lines += [f"• `{k}` {w}" for k, w in warns[:8]]
                if rem: lines += ["", f"**Still open** {', '.join(rem)}"]
                if incomplete: lines += [f"**Not completed, blocked or setup failed** {', '.join(incomplete)} — see their replies above for the reason"]
                live = [r for r in s.get("retained", []) if not r.get("deleted")]
                if live:
                    lines += ["", f"**Retained for debugging** {len(live)} asset(s), expire {hhmm(live[0]['expires'])} {dt.datetime.fromisoformat(live[0]['expires']).astimezone(IST).strftime('%d %b')} · reply `cleanup` here to delete sooner"]
                    for r in live[:8]:
                        lines.append(f"• `{r['check']}` {r['kind']} [{r['id']}]({r['url']})")
        lines += ["", "---"]
        parts = split_parts(lines, a.max_chars)
        if len(parts) == 1:
            print(parts[0])
        else:
            for i, part in enumerate(parts, 1):
                if i > 1: print(f"\n{PART_SEP} {i}/{len(parts)}\n")
                print(part)
        return
    sys.exit(f"unknown cmd {a.cmd}")

if __name__ == "__main__":
    main()
