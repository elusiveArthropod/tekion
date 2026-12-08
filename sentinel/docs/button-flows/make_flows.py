import json, html
F = [
 ("01-expected","Expected","row1",[
   "Issue → suppressed (expected)\nKnown-issue record saved",
   "Thread: \"marked expected, I will stay silent\"  ·  ✅ on alert",
   "Knowledge capture reads the thread",
   {"split":["Reason found\n→ entry posted with Approve / Reject\n(auto-approve after 1 h)","No reason\n→ asks the thread for it"]},
   "Later failures: no posts, only counted\n(\"not expected\" undoes it)"]),
 ("02-known-tracked","Known · tracked","row1",[
   "Issue → tracked\nKnown-issue record saved",
   "Thread: \"tag @Sentinel with the Atlas link\"  ·  👀 on alert",
   "Later failures: \"seen again\" reply in thread",
   "5 failures since this answer\n→ new ⚠️ \"Still failing, no answer\" post (escalated)"]),
 ("03-being-worked-on","Being worked on","row1",[
   "Issue → suppressed until a date\n(3 days if none given)\nKnown-issue record saved",
   "Thread confirms the date  ·  🚀 on alert\n(tag @Sentinel with a date to change it)",
   {"split":["Fails before the date\n→ no posts","Fails after the date\n→ new ⚠️ post, back to triage"]}]),
 ("04-fixed","Fixed","row1",[
   "Issue → resolved",
   "Thread: \"marked fixed\"  ·  🎉 on alert",
   "Knowledge capture: asks for root cause + fix\nif the thread doesn't have them",
   "Same failure again\n→ new 🚨 \"Back after being fixed\" post (reopened)"]),
 ("05-debug","🔍 Debug","row2",[
   {"split":["Already running\n→ \"debug in progress\"","Nothing new since last debug\n→ links earlier diagnosis\n(\"@Sentinel debug again\" forces one)"]},
   "Otherwise: 👀 on alert + \"Debugging…\"",
   "Diagnoser reads run data, automation, knowledge\n(read-only, 1–3 min)",
   "Short diagnosis posted  ·  ✅ on alert\nlooks expected / needs action / could not finish",
   {"split":["Needs action\n→ tags the owners\n(else @tekion-product)","Platform bug\n→ proposes dev group,\nyou confirm group + cc"]},
   "Confirmed / Likely cause → pending knowledge\nApprove / Reject (auto-approve after 1 h)",
   "\"@Sentinel details\" → full evidence"]),
 ("06-needs-devs","Needs devs","row2",[
   "Issue → tracked (escalated once)",
   "Thread: \"share the Atlas link\"  ·  🔥 on alert",
   "Later failures: \"seen again\" replies\n5 more → ⚠️ escalation",
   "Delivery draft is separate:\n\"@Sentinel tag @group and cc @… give me draft message\""]),
 ("07-not-sure","Not sure","row2",[
   "Nothing changes on the Issue\n(only logged, counter not reset)",
   "Thread tags @tekion-product:\n\"can someone else answer?\"  ·  🤔 on alert",
   "Later failures: \"seen again\" replies\n5 without an answer → ⚠️ escalation"]),
 ("08-approve-reject","Approve / Reject","msg",[
   "Shown on a knowledge entry or a diagnosis",
   {"split":["Approve\n→ entry active, used next\ntime this automation fails","Reject\n→ entry discarded"]},
   "No answer in 1 hour → auto-approved"]),
 ("09-post-cancel","Post to #tekion-delivery / Cancel","msg",[
   "Shown on a delivery draft  ·  first click counts",
   {"split":["Post\n→ testing mode: approval recorded,\n\"NOT posted to #tekion-delivery\"","Cancel\n→ draft dropped"]},
   "Second click → \"already handled\""]),
]
SUB={"row1":"Row 1 · Want to close or track this alert?","row2":"Row 2 · Need next actions?","msg":"On Sentinel's own messages"}
def box(t, cls="box"): return f'<div class="{cls}">'+html.escape(t).replace("\n","<br>")+'</div>'
CSS="""*{box-sizing:border-box}body{margin:0;background:#fff;font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#1d1c1d}
.card{width:560px;padding:28px 28px 30px;background:#fff}
.sub{font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:#616061;margin-bottom:10px}
.btn{display:inline-block;padding:8px 16px;border:1px solid #c9c9c9;border-radius:6px;font-weight:700;font-size:17px;background:#fff}
.btn.pri{background:#007a5a;color:#fff;border-color:#007a5a}
.arrow{width:2px;height:22px;background:#9a9a9a;margin:0 auto;position:relative}
.arrow:after{content:"";position:absolute;bottom:-1px;left:-5px;border:6px solid transparent;border-top-color:#9a9a9a;border-bottom:0}
.box{border:1px solid #d6d6d6;background:#f6f6f6;border-radius:8px;padding:11px 14px;font-size:14px;line-height:1.45;text-align:center}
.split{display:flex;gap:12px}.split .box{flex:1;background:#fff;border-style:dashed}
.head{text-align:center;margin-bottom:4px}"""
for fid,title,row,steps in F:
  parts=[]
  for s in steps:
    parts.append('<div class="arrow"></div>')
    parts.append('<div class="split">'+''.join(box(x) for x in s["split"])+'</div>' if isinstance(s,dict) else box(s))
  pri=" pri" if fid=="05-debug" else ""
  h=f'<!doctype html><meta charset=utf-8><style>{CSS}</style><div class="card"><div class="head"><div class="sub">{SUB[row]}</div><span class="btn{pri}">{html.escape(title)}</span></div>{"".join(parts)}</div>'
  open(f"/tmp/claude-0/-home-user-tekion/a976b69a-3bd4-5bad-99e6-5d6939b79cc5/scratchpad/flow-{fid}.html","w").write(h)
print(" ".join(f[0] for f in F))
