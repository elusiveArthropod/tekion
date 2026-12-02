s = open('p2p.html').read()
style = s[s.index('<style>') + 7:s.index('</style>')]
extra = '''
@keyframes wipe{from{clip-path:inset(0 0 100% 0)}to{clip-path:inset(0 0 0 0)}}
@keyframes hl{0%{opacity:0;transform:scale(1.06)}100%{opacity:1;transform:scale(1)}}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:24px;padding:34px 40px;width:640px}
.stat .v{font-family:'Inter Display',Inter;font-weight:800;font-size:130px;line-height:1;color:var(--warn)}
.stat .k{font-size:30px;font-weight:600;margin-top:14px}
.stat .d{font-size:24px;color:var(--mut);margin-top:8px}
.real{position:absolute;top:44px;right:60px;font-size:22px;font-weight:700;color:var(--ok);border:1px solid rgba(34,197,94,.5);background:rgba(34,197,94,.1);padding:8px 16px;border-radius:999px}
.swin{position:absolute;left:80px;top:96px;width:1760px;border-radius:20px;background:#1B1D21;border:1px solid #33363b;overflow:hidden;box-shadow:0 40px 120px rgba(0,0,0,.5)}
.simg{display:block;width:1730px;margin-left:10px}
@keyframes pan{from{transform:translateY(0)}to{transform:translateY(-190px)}}
.hlbox{position:absolute;border:3px solid var(--warn);border-radius:10px;box-shadow:0 0 30px rgba(245,158,11,.45)}
'''


def T(a, b):
    return f'animation:show .5s {a}s both,hide .5s {b}s forwards'


k = 1.25
body = f'''<body>
<div class="bgglow"></div>
<div class="brand"><div class="logo">G</div>P2P Genie · Tekion Finance</div>

<div class="scene a" style="{T(0, 4.4)}">
  <div class="title">
    <div class="pill a" style="animation:pop .7s .3s both">Live in PROD</div>
    <h1 class="a" style="animation:up .9s .5s both">P2P Genie</h1>
    <p class="a" style="animation:up .9s 1.1s both">Your AP helpdesk, answering in Slack</p>
  </div>
</div>

<div class="scene a" style="{T(4.6, 18.3)}">
  <div style="position:absolute;left:150px;top:190px;display:flex;flex-direction:column;gap:30px">
    <div class="stat a" style="animation:up .7s 5.2s both"><div class="v">23</div><div class="k">new AP Helpdesk tickets a day</div><div class="d">Average over the last 3 months</div></div>
    <div class="stat a" style="animation:up .7s 8.6s both"><div class="v" style="color:var(--acc2)">~500</div><div class="k">tickets a month</div><div class="d">~1,500 in the last 3 months</div></div>
  </div>
  <div style="position:absolute;left:1000px;top:200px;display:flex;flex-direction:column;gap:22px">
    <div class="q a" style="animation:up .6s 11.5s both"><span>Invoice approver</span>"What's the payment status of my invoice?"</div>
    <div class="q a" style="animation:up .6s 12.8s both"><span>PO owner</span>"How much is still unbilled on my PO?"</div>
    <div class="q a" style="animation:up .6s 14.0s both"><span>Requester</span>"Is my Zip request approved yet?"</div>
    <div class="a" style="animation:up .6s 15.8s both;font-size:24px;color:var(--mut);margin-top:10px">Each one = a manual lookup in
      <div class="chips" style="margin-top:12px"><div class="chip">NetSuite</div><div class="chip">Zip</div><div class="chip">Confluence</div></div></div>
  </div>
</div>

<div class="scene a" style="{T(18.4, 29.9)}">
  <div class="real a" style="animation:pop .5s 18.8s both">Real answer · PROD</div>
  <div class="swin a" style="animation:pop .7s 18.4s both">
    <div class="wbar" style="height:56px;font-size:22px"><div class="dot"></div>P2P Genie <span class="tag">APP</span></div>
    <div style="height:760px;overflow:hidden"><div class="a" style="padding:16px 0 18px;position:relative;animation:pan 2.2s ease-in-out 23.8s both">
      <img class="simg a" src="slack_q.png" style="animation:up .6s 19.0s both">
      <div style="height:14px"></div>
      <div style="position:relative">
        <img class="simg a" src="slack_a.png" style="animation:wipe 3.6s linear 21.9s both">
        <div class="hlbox a" style="left:{10 + 254 * k:.0f}px;top:{96 * k:.0f}px;width:{172 * k:.0f}px;height:{34 * k:.0f}px;animation:hl .4s 26.0s both"></div>
        <div class="hlbox a" style="left:{10 + 66 * k:.0f}px;top:{382 * k:.0f}px;width:{1298 * k:.0f}px;height:{90 * k:.0f}px;animation:hl .4s 27.2s both"></div>
      </div>
    </div></div>
  </div>
</div>

<div class="scene a" style="{T(30.0, 42.9)}">
  <div class="hood">
    <h2 class="a" style="animation:up .7s 30.3s both">Under the hood: <span style="color:var(--acc2)">Text2SQL</span> + <span style="color:var(--ok)">RBAC</span></h2>
    <div class="flow">
      <div class="card a" style="animation:up .6s 30.7s both">
        <div class="lab">1 · Question</div>
        <div style="font-size:32px;line-height:1.4">"What is the payment status of invoice 562946698?"</div>
        <div class="lab" style="margin-top:34px">Data sources</div>
        <div class="srcs" style="flex-wrap:wrap"><div class="src">NetSuite</div><div class="src">Databricks</div><div class="src">Confluence</div></div>
      </div>
      <div class="card a" style="animation:up .6s 31.1s both">
        <div class="lab">2 · SQL written live for this question</div>
        <div class="sql">
          <span class="sqll a" style="--w:900px;animation:type 1s steps(30) 31.6s both"><span class="kw">SELECT</span> <span class="fld">status, total, duedate</span></span>
          <span class="sqll a" style="--w:900px;animation:type .8s steps(20) 32.7s both"><span class="kw">FROM</span> <span class="fld">vendorbill</span></span>
          <span class="sqll a" style="--w:900px;animation:type 1s steps(30) 33.6s both"><span class="kw">WHERE</span> <span class="fld">tranid</span> = <span class="str">'562946698'</span></span>
          <span class="sqll a" style="--w:1000px;animation:type 1.2s steps(40) 36.6s both"><span class="rbac a" style="animation:glow .6s 37.9s both"><span class="kw">AND</span> <span class="fld">approver</span> <span class="kw">IN</span> (<span class="str">you</span>, <span class="str">your reports</span>)</span></span>
        </div>
        <div class="badge a" style="animation:pop .5s 38.4s both">3 · RBAC added for the person asking · enforced before the query runs</div>
      </div>
    </div>
  </div>
</div>

<div class="scene a" style="{T(43.0, 51.4)}">
  <div class="demo">Illustration</div>
  <div class="mini a" style="animation:up .6s 43.2s both">
    <div class="wbar"><div class="dot"></div>P2P Genie <span class="tag">APP</span></div>
    <div class="esc">
      <div>Answer not what you needed?</div>
      <div class="btns"><div class="btn">Good</div><div class="btn a" style="animation:press .5s 44.4s both">Bad</div></div>
      <div class="btns a" style="animation:up .5s 45.0s both"><div class="btn">Continue with Genie</div><div class="btn a" style="animation:press .5s 46.2s both;border-color:var(--acc);color:#fff">Raise to Finance team</div></div>
      <div class="a" style="animation:show .5s 48.6s both;margin-top:18px;color:#2BAC76;font-weight:600">Escalated to Finance with this conversation.</div>
    </div>
  </div>
  <div class="ap a" style="animation:slide .7s 47.3s both">
    <div class="wbar"># ap-helpdesk</div>
    <div class="esc">
      <div class="t">Escalated from P2P Genie</div>
      <div><b>Raised by:</b> <span class="mention">@user</span></div>
      <div><b>Question:</b> Which of my POs are still pending bill?</div>
      <div style="margin-top:8px"><span class="mention">@Finance team</span> please review and reply to them directly.</div>
      <div class="thread">4 replies · full conversation</div>
    </div>
  </div>
</div>

<div class="scene a" style="{T(51.6, 59.6)}">
  <div class="imp">
    <h2 class="a" style="animation:up .7s 51.8s both">The impact</h2>
    <div class="tiles">
      <div class="tile a" style="animation:up .6s 52.2s both"><div class="v">~500</div><div class="k">Tickets a month</div><div class="d">AP Helpdesk intake today (avg. 23 a day)</div><div class="bar a" style="animation:grow 1s 52.8s both"></div></div>
      <div class="tile a" style="animation:up .6s 53.0s both"><div class="v">180+</div><div class="k">Users</div><div class="d">Invoice approvers and PO owners can self-serve</div><div class="bar a" style="animation:grow 1s 53.6s both"></div></div>
      <div class="tile a" style="animation:up .6s 53.8s both"><div class="v">Seconds</div><div class="k">To an answer</div><div class="d">Not a ticket and a wait</div><div class="bar a" style="animation:grow 1s 54.4s both"></div></div>
      <div class="tile a" style="animation:up .6s 54.6s both"><div class="v">AP</div><div class="k">Gets time back</div><div class="d">Fewer routine tickets as adoption grows</div><div class="bar a" style="animation:grow 1s 55.2s both"></div></div>
    </div>
  </div>
</div>

<div class="scene a" style="animation:show .6s 59.8s both">
  <div class="out">
    <div class="pill a" style="animation:pop .6s 60.0s both">Live in PROD · Tekion Finance</div>
    <h1 class="a" style="animation:up .8s 60.2s both">Ask P2P Genie first.</h1>
    <p class="a" style="animation:up .8s 60.8s both">Built on UnifyApps</p>
  </div>
</div>
'''
C = [(.6, 4.2, 'Meet <b>P2P Genie</b>, now live for Tekion Finance.'),
     (5.0, 10.9, "The AP Helpdesk gets ~23 new tickets a day. That's ~500 a month."),
     (11.1, 18.3, 'Many are routine: invoice status, PO status, Zip approvals. Each one, a manual lookup.'),
     (18.6, 21.8, 'Now you just ask <b>P2P Genie</b>, right in Slack.'),
     (22.0, 29.6, "In seconds: status, amount, due date, and whose approval it's waiting on."),
     (30.5, 35.6, 'Genie writes the query live for every question. No fixed reports.'),
     (35.8, 42.7, "Before it runs, <b>RBAC</b> adds filters, so each person sees only the data they're allowed to."),
     (43.4, 47.2, 'Not the answer you needed? One click raises it to Finance…'),
     (47.4, 51.2, '…with the full conversation attached. No back and forth.'),
     (52.0, 59.4, '180+ approvers and PO owners can self-serve, and AP gets its time back.')]
caps = '\n'.join(f'<div class="cap a" style="animation:show .4s {x}s both,hide .3s {y}s forwards">{t}</div>' for x, y, t in C)
html = '<!doctype html>\n<html><head><meta charset="utf-8">\n<style>' + style + extra + '</style></head>\n' + body + caps + '\n</body></html>\n'
open('p2p3.html', 'w').write(html)
print('ok', len(html))
