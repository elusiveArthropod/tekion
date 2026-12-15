import re, os, html
D = os.path.dirname(os.path.abspath(__file__))

def icon(name, cls='ic'):
    s = open(f'{D}/icons/{name}.svg').read()
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'class="[^"]*"', '', s)
    s = s.replace('stroke-width="2"', 'stroke-width="1.75"')
    s = s.replace('width="24"', '').replace('height="24"', '')
    return s.replace('<svg', f'<svg class="{cls}"', 1)

# ---------- timeline (seconds) ----------
VO = [  # (start, duration, caption)
 (0.8, 3.37, 'Meet <b>P2P Genie</b>, now live for Tekion Finance.'),
 (5.4, 6.55, 'The AP Helpdesk receives ~23 new tickets a day. That’s roughly 500 a month.'),
 (12.6, 10.88, 'Many are routine: invoice status, PO status, payments and approvals. Each one is a manual lookup.'),
 (24.3, 3.78, 'Now, employees simply ask <b>P2P Genie</b>, right in Slack.'),
 (28.6, 9.13, 'Within seconds: each bill’s amount, status, due date and payment hold.'),
 (38.8, 3.82, 'Genie writes a fresh query for every question.'),
 (43.1, 8.00, 'Role-based access is applied before it runs: everyone sees only what they’re permitted to see.'),
 (52.0, 8.47, 'Not helpful? Continue with Genie, or raise it to Finance in one click.'),
 (61.2, 7.70, 'The escalation tags the AP team and attaches the full conversation.'),
 (69.8, 7.57, '180+ approvers and PO owners can self-serve. AP gets its time back.'),
 (78.4, 2.09, 'Ask <b>P2P Genie</b> first.'),
]
SC = {  # scene windows
 's1': (0, 5.0), 's2': (5.0, 24.2), 's3': (24.0, 38.4), 's4': (38.2, 51.7),
 's5': (51.5, 60.9), 's6': (60.7, 69.5), 's7': (69.3, 78.1), 's8': (77.9, 84.0)}
DUR = 84.0

def caps():
    out = []
    for s, d, t in VO:
        out.append(f'<div class="cap" data-t0="{s-0.15:.2f}" data-t1="{s+d+0.35:.2f}" data-a="cap"><span class="bar"></span><span>{t}</span></div>')
    return '\n'.join(out)

GENIE = '<img class="av genie" src="genie.png">'
JR = '<div class="av init">JR</div>'

def topbar():
    return f'''<div class="top"><img src="genie.png" class="tlogo"><span class="tname">P2P Genie</span><span class="tsep"></span><span class="tsub">Tekion Finance</span><span class="tright">Built on UnifyApps</span></div>'''

def sidebar(active):
    def row(label, key, ic='hash', extra=''):
        a = ' on' if key == active else ''
        return f'<div class="sbrow{a}">{extra or icon(ic,"sic")}<span>{label}</span></div>'
    return f'''<div class="sb">
  <div class="ws">Tekion <span class="chev">&#8964;</span></div>
  <div class="sbh">Channels</div>
  {row('general','general')}{row('finance-ops','fin')}{row('p2p-ap-team-feedback','ap','lock')}
  <div class="sbh">Direct messages</div>
  {row('P2P Genie','genie',extra='<img src="genie.png" class="sbav">')}
  {row('Ambarish C','amb',extra='<span class="sbav sbi">A</span>')}
  {row('Pushpender Dixit','pd',extra='<span class="sbav sbi">P</span>')}
</div>'''

def msg(av, name, time, body, app=False, cls='', t0=None):
    tag = '<span class="app">APP</span>' if app else ''
    da = f' data-t0="{t0}" data-a="up"' if t0 is not None else ''
    return f'''<div class="msg {cls}"{da}>{av}<div class="mb"><div class="mh"><b>{name}</b>{tag}<span class="mt">{time}</span></div><div class="mtx">{body}</div></div></div>'''

def fb(t0, pressed_no=None):
    no = f' data-press="{pressed_no}"' if pressed_no else ''
    return f'''<div class="fb" data-t0="{t0}" data-a="up"><div class="fbq">&#128075; Was this answer helpful? Are you satisfied with agent output?</div>
<div class="btns"><span class="btn yes">Yes</span><span class="btn no"{no}>No</span></div></div>'''

def hl(text, t0, t1):
    return f'<span class="hl" data-h0="{t0}" data-h1="{t1}">{text}</span>'

# Twilio answer (real PROD-format answer, renamed bot)
L5 = 28.6
tw = f'''Here are the last 3 invoices processed for <b>US0245: Twilio Inc.</b>:
<div class="bill" data-t0="29.9" data-a="up"><div><b>1. XDOSMV-2026-10</b> &mdash; {hl('USD 360,941.75',L5+5.2,L5+9.6)} | {hl('&#128993; Open',L5+6.1,L5+9.6)}</div>
<div>&bull; <b>Invoice Date:</b> 2026-10-31 | <b>Posting Date:</b> 2026-11-11</div>
<div>&bull; {hl('<b>Due Date:</b> 2026-12-15 &mdash; Due in 9 days',L5+7.0,L5+9.6)}</div>
<div>&bull; {hl('<b>Payment Hold:</b> No',L5+8.1,L5+9.6)}</div></div>
<div class="bill" data-t0="30.6" data-a="up"><div><b>2. XDOSMV-2026-09</b> &mdash; USD 340,904.09 | &#9989; Paid In Full</div>
<div>&bull; <b>Invoice Date:</b> 2026-09-30 | <b>Posting Date:</b> 2026-10-07</div>
<div>&bull; <b>Due Date:</b> 2026-11-14 &mdash; Paid</div><div>&bull; <b>Payment Hold:</b> No</div></div>
<div class="bill" data-t0="31.3" data-a="up"><div><b>3. XDOSMV-2022-10</b> &mdash; USD 1,751.17 | &#9989; Paid In Full</div>
<div>&bull; <b>Invoice Date:</b> &mdash; | <b>Posting Date:</b> 2022-10-31</div>
<div>&bull; <b>Due Date:</b> 2022-11-30 &mdash; Paid</div><div>&bull; <b>Payment Hold:</b> No</div></div>
<div class="bill" data-t0="32.0" data-a="up">The most recent open bill (<b>XDOSMV-2026-10</b> for USD 360,941.75) is due in 9 days on Dec 15, 2026 &mdash; no payment hold on it. Want me to check its approval status or look up payment details for the paid invoices?</div>'''

Q_TW = 'Can you share the latest invoices processed for Twilio may be last three'
Q_MO = 'what was last payment to moana roundhouse operation copany'
mo_ans = '''The last payment to <b>Moana Roundhouse Operating Company LLC</b> was made on <b>February 3, 2026</b> via ACH.
<div class="kv"><b>Payment:</b> #1800553 via ACH<br><b>Date:</b> 2026-02-03<br><b>Amount:</b> USD 58,476.26</div>
The prior payment before that was USD 11,550.00 on 2025-10-23 (payment #1516078 via ACH).'''

SQL = [
 ('SELECT vb.tranid AS bill_number,', 0),
 ('       BUILTIN.DF(vb.entity) AS vendor_name,', 0),
 ('       ABS(vb.total) AS amount,', 0),
 ('       BUILTIN.DF(vb.status) AS bill_status,', 0),
 ('       vb.duedate, vb.paymenthold', 0),
 ('FROM   vendorbill vb', 0),
 ("WHERE  UPPER(BUILTIN.DF(vb.entity)) LIKE '%TWILIO%'", 0),
 ('  AND  /* access scope of the signed-in user */', 1),
 ('ORDER  BY vb.trandate DESC', 0),
 ('FETCH  FIRST 3 ROWS ONLY', 0),
]
def sql():
    out, t = [], 39.6
    for line, rb in SQL:
        if rb:
            out.append(f'<div class="sl rb" data-t0="45.2" data-a="rb">{html.escape(line)}<span class="rbtag">{icon("shield-check","tic")}Added by access control</span></div>')
        else:
            out.append(f'<div class="sl" data-type="{html.escape(line, quote=True)}" data-t0="{t:.2f}" data-t1="{t+0.32:.2f}"></div>')
            t += 0.34
    return '\n'.join(out)

page = f'''<!doctype html><html><head><meta charset="utf-8"><style>
:root{{--bg:#F6F7FB;--ink:#0F172A;--tx:#334155;--mu:#64748B;--ln:#E2E8F0;--card:#fff;--ac:#4F46E5;--acs:#EEF2FF;--ok:#16A34A;
--f:'Inter',system-ui,'Noto Color Emoji',sans-serif;--fd:'Inter Display','Inter',sans-serif;--mono:'JetBrains Mono',monospace}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1920px;height:1080px;overflow:hidden;background:var(--bg);font-family:var(--f);color:var(--tx);-webkit-font-smoothing:antialiased}}
#stage{{position:relative;width:1920px;height:1080px;overflow:hidden;
 background:radial-gradient(1200px 700px at 85% -10%,#E9ECFF 0,rgba(233,236,255,0) 60%),var(--bg)}}
.scene{{position:absolute;inset:0;opacity:0}}
.top{{position:absolute;left:64px;right:64px;top:44px;display:flex;align-items:center;gap:12px;font-size:20px;color:var(--mu);font-weight:500}}
.tlogo{{width:32px;height:32px;border-radius:8px}} .tname{{color:var(--ink);font-weight:600}}
.tsep{{width:1px;height:20px;background:var(--ln)}} .tright{{margin-left:auto;font-size:18px}}
.ic{{width:28px;height:28px;color:var(--ac);flex:none}}
.h1{{font-family:var(--fd);font-weight:700;color:var(--ink);letter-spacing:-0.025em}}
.eyebrow{{font-size:20px;font-weight:600;color:var(--ac);letter-spacing:.08em;text-transform:uppercase}}
.pill{{display:inline-flex;align-items:center;gap:10px;padding:10px 20px;border-radius:999px;background:var(--acs);color:var(--ac);font-weight:600;font-size:22px}}
.dot{{width:10px;height:10px;border-radius:50%;background:var(--ok);box-shadow:0 0 0 4px rgba(22,163,74,.15)}}
.card{{background:var(--card);border:1px solid var(--ln);border-radius:16px;box-shadow:0 1px 2px rgba(15,23,42,.04),0 8px 24px rgba(15,23,42,.06)}}
/* captions */
.cap{{position:absolute;left:50%;bottom:56px;transform:translateX(-50%);display:flex;align-items:center;gap:18px;max-width:1500px;width:max-content;
 background:#fff;border:1px solid var(--ln);border-radius:14px;padding:18px 30px 18px 22px;font-size:30px;font-weight:500;color:var(--ink);opacity:0;
 box-shadow:0 10px 30px rgba(15,23,42,.10)}}
.cap .bar{{width:4px;align-self:stretch;border-radius:4px;background:var(--ac)}} .cap b{{color:var(--ac);font-weight:600}}
/* s1 */
#s1 .c{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:28px;padding-bottom:90px}}
#s1 .logo{{width:120px;height:120px;border-radius:28px;box-shadow:0 18px 40px rgba(79,70,229,.25)}}
#s1 .h1{{font-size:136px;line-height:1}} #s1 .sub{{font-size:38px;color:var(--mu);font-weight:500}}
/* s2 */
#s2 .wrap{{position:absolute;left:120px;right:120px;top:170px;display:grid;grid-template-columns:560px 1fr;gap:56px}}
.stat{{padding:40px 44px}} .stat .n{{font-family:var(--fd);font-size:132px;font-weight:700;color:var(--ink);letter-spacing:-.03em;line-height:1;font-variant-numeric:tabular-nums}}
.stat .l{{font-size:30px;font-weight:600;color:var(--ink);margin-top:14px}} .stat .s{{font-size:22px;color:var(--mu);margin-top:6px}}
.stack{{display:flex;flex-direction:column;gap:24px}}
.qrow{{display:flex;align-items:center;gap:20px;padding:22px 28px;font-size:28px;font-weight:500;color:var(--ink)}}
.qrow .ib{{width:56px;height:56px;border-radius:14px;background:var(--acs);display:flex;align-items:center;justify-content:center}}
.qrow .q{{margin-left:auto;font-size:22px;color:var(--mu);font-weight:400;font-style:italic}}
.sys{{display:flex;align-items:center;gap:16px;margin-top:8px;font-size:22px;color:var(--mu);font-weight:500}}
.chip{{display:inline-flex;align-items:center;gap:10px;padding:10px 18px;border-radius:10px;background:#fff;border:1px solid var(--ln);color:var(--ink);font-weight:600;font-size:22px}}
.chip .ic{{width:22px;height:22px}}
/* slack */
.win{{position:absolute;left:150px;right:150px;top:96px;height:846px;display:flex;border-radius:14px;overflow:hidden;background:#fff;border:1px solid #D9DCE3;box-shadow:0 30px 60px rgba(15,23,42,.18)}}
.sb{{width:300px;background:#3F0E40;color:#CFC3CF;padding:18px 0;font-size:18px;flex:none}}
.ws{{color:#fff;font-weight:700;font-size:22px;padding:0 20px 18px;border-bottom:1px solid rgba(255,255,255,.12)}} .chev{{font-size:16px;opacity:.7}}
.sbh{{padding:18px 20px 8px;font-size:16px;font-weight:600;opacity:.8}}
.sbrow{{display:flex;align-items:center;gap:10px;padding:6px 20px;margin:0 8px;border-radius:6px}}
.sbrow.on{{background:#1164A3;color:#fff;font-weight:600}}
.sic{{width:17px;height:17px;opacity:.85}} .sbav{{width:20px;height:20px;border-radius:5px}}
.sbi{{display:inline-flex;align-items:center;justify-content:center;background:#7C6A7D;color:#fff;font-size:12px;font-weight:700}}
.main{{flex:1;display:flex;flex-direction:column;min-width:0;position:relative}}
.chh{{height:64px;border-bottom:1px solid #E5E5E5;display:flex;align-items:center;gap:10px;padding:0 24px;font-size:22px;font-weight:700;color:#1D1C1D;flex:none}}
.chh .sbav{{width:26px;height:26px}} .chh .ic{{width:20px;height:20px;color:#1D1C1D}}
.feed{{flex:1;padding:20px 26px;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;gap:14px}}
.msg{{display:flex;gap:14px;font-size:18px;line-height:1.45;color:#1D1C1D}}
.av{{width:44px;height:44px;border-radius:8px;flex:none}} .init{{background:#5B3A5E;color:#fff;font-weight:700;font-size:17px;display:flex;align-items:center;justify-content:center}}
.mh{{display:flex;align-items:center;gap:8px}} .mh b{{font-weight:800}} .mt{{color:#616061;font-size:15px}}
.app{{font-size:11px;font-weight:700;color:#616061;background:#E8E8E8;border-radius:3px;padding:1px 4px}}
.mtx b{{font-weight:700}} .bill{{margin-top:8px}} .kv{{margin:6px 0}}
.compose{{margin:0 26px 22px;border:1px solid #BBBABB;border-radius:10px;padding:14px 16px;font-size:19px;color:#1D1C1D;min-height:56px;display:flex;align-items:center;gap:8px;flex:none}}
.compose .ph{{color:#8B8A8B}} .caret{{width:2px;height:24px;background:#1D1C1D}}
.compose .send{{margin-left:auto;width:36px;height:32px;border-radius:6px;background:#007A5A;display:flex;align-items:center;justify-content:center}}
.compose .send svg{{width:18px;height:18px;color:#fff}}
.typing{{font-size:15px;color:#616061;padding-left:58px}}
.fb{{margin-left:58px;border-left:4px solid #2EB67D;padding:4px 0 4px 14px;font-size:18px;color:#1D1C1D}}
.btns{{display:flex;gap:10px;margin-top:10px}}
.btn{{padding:8px 18px;border-radius:6px;font-weight:700;font-size:16px;border:1px solid #BBBABB;background:#fff;color:#1D1C1D}}
.btn.yes{{background:#007A5A;color:#fff;border-color:#007A5A}} .btn.no{{background:#E01E5A;color:#fff;border-color:#E01E5A}}
.btn.pressed{{filter:brightness(.82);transform:scale(.96)}}
.hl{{border-radius:4px;transition:none}} .hl.on{{background:#FFF3C4;box-shadow:0 0 0 3px #FFF3C4}}
.mention{{background:#E8F5FA;color:#1264A3;border-radius:3px;padding:0 2px;font-weight:600}} .mention.y{{background:#FFF3C4;color:#7A5B00}}
.thread{{position:absolute;top:0;right:0;bottom:0;width:560px;background:#fff;border-left:1px solid #E5E5E5;display:flex;flex-direction:column}}
.thread .feed{{justify-content:flex-start}}
.cursor{{position:absolute;width:30px;height:30px;z-index:20;opacity:0;pointer-events:none}}
.ring{{position:absolute;width:60px;height:60px;border-radius:50%;border:3px solid var(--ac);opacity:0;z-index:19}}
.tagc{{position:absolute;right:170px;top:70px;font-size:18px;font-weight:600;color:var(--mu);display:flex;align-items:center;gap:8px}}
/* s4 */
#s4 .head{{position:absolute;left:120px;top:150px}} #s4 .head .h1{{font-size:64px;margin-top:10px}}
#s4 .flow{{position:absolute;left:120px;right:120px;top:310px;display:grid;grid-template-columns:460px 1fr;gap:36px;align-items:start}} #s4 .lcol{{display:flex;flex-direction:column;gap:24px}}
.qcard{{padding:30px}} .qcard .lbl,.sqlc .lbl{{font-size:18px;font-weight:600;color:var(--mu);letter-spacing:.06em;text-transform:uppercase;display:flex;align-items:center;gap:10px}}
.qcard .qq{{font-size:26px;color:var(--ink);font-weight:500;margin-top:16px;line-height:1.4}}
.srcs{{display:flex;gap:10px;margin-top:26px;flex-wrap:wrap}}
.sqlc{{padding:30px 34px}} .code{{margin-top:16px;font-family:var(--mono);font-size:21px;line-height:1.6;color:#1E293B}}
.sl{{min-height:34px;white-space:pre}} .sl.rb{{color:var(--ac);background:var(--acs);margin:0 -14px;padding:0 14px;border-radius:8px;display:flex;align-items:center}}
.rbtag{{margin-left:auto;font-family:var(--f);font-size:17px;font-weight:600;display:flex;align-items:center;gap:6px}} .tic{{width:20px;height:20px}}
.rules{{padding:26px 30px}} .role{{padding:12px 0;font-size:21px;color:var(--ink);font-weight:500;display:flex;gap:14px;align-items:center;border-top:1px solid var(--ln)}} .role:first-of-type{{border-top:0}}
.role .ic{{width:24px;height:24px}}
/* s7 */
#s7 .head{{position:absolute;left:120px;top:170px}} #s7 .head .h1{{font-size:64px;margin-top:10px}}
#s7 .grid{{position:absolute;left:120px;right:120px;top:360px;display:grid;grid-template-columns:repeat(4,1fr);gap:28px}}
.ic-box{{width:60px;height:60px;border-radius:14px;background:var(--acs);display:flex;align-items:center;justify-content:center}}
.kpi{{padding:34px 32px;min-height:330px}} .kpi .n{{white-space:nowrap;font-family:var(--fd);font-size:68px;font-weight:700;color:var(--ink);letter-spacing:-.03em;margin-top:26px;line-height:1}}
.kpi .l{{font-size:26px;font-weight:600;color:var(--ink);margin-top:14px}} .kpi .s{{font-size:20px;color:var(--mu);margin-top:8px;line-height:1.4}}
/* s8 */
#s8 .c{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:30px;padding-bottom:60px}}
#s8 .h1{{font-size:120px}} #s8 .logo{{width:96px;height:96px;border-radius:24px}}
#s8 .by{{font-size:26px;color:var(--mu);font-weight:500}}
</style></head><body><div id="stage">

<section class="scene" id="s1" data-s0="{SC['s1'][0]}" data-s1="{SC['s1'][1]}">
 <div class="c">
  <img class="logo" src="genie.png" data-t0="0.2" data-a="pop">
  <div class="h1" data-t0="0.5" data-a="up">P2P Genie</div>
  <div class="sub" data-t0="0.9" data-a="up">Your AP Helpdesk, answering in Slack</div>
  <div class="pill" data-t0="1.4" data-a="up"><span class="dot"></span>Live in PROD &middot; Tekion Finance</div>
 </div>
</section>

<section class="scene" id="s2" data-s0="{SC['s2'][0]}" data-s1="{SC['s2'][1]}">
 {topbar()}
 <div class="wrap">
  <div class="stack">
   <div class="card stat" data-t0="5.4" data-a="up"><div class="n" data-count="23" data-c0="5.6" data-c1="7.0">0</div><div class="l">new AP Helpdesk tickets a day</div><div class="s">Average over the last 3 months</div></div>
   <div class="card stat" data-t0="9.2" data-a="up"><div class="n" data-count="500" data-c0="9.4" data-c1="10.9" data-pre="~">~0</div><div class="l">tickets a month</div><div class="s">~1,500 over the last 3 months</div></div>
  </div>
  <div class="stack">
   <div class="eyebrow" data-t0="12.6" data-a="up">Routine questions</div>
   <div class="card qrow" data-t0="13.4" data-a="up"><span class="ib">{icon('file-text')}</span>Invoice status<span class="q">&ldquo;Is my invoice paid?&rdquo;</span></div>
   <div class="card qrow" data-t0="14.1" data-a="up"><span class="ib">{icon('package')}</span>PO status<span class="q">&ldquo;How much is unbilled on my PO?&rdquo;</span></div>
   <div class="card qrow" data-t0="14.8" data-a="up"><span class="ib">{icon('credit-card')}</span>Payments<span class="q">&ldquo;When was the vendor last paid?&rdquo;</span></div>
   <div class="card qrow" data-t0="15.5" data-a="up"><span class="ib">{icon('badge-check')}</span>Approvals<span class="q">&ldquo;Whose approval is it waiting on?&rdquo;</span></div>
   <div class="sys" data-t0="18.6" data-a="up">Each one is a manual lookup in
     <span class="chip" data-t0="19.6" data-a="pop">{icon('database')}NetSuite</span>
     <span class="chip" data-t0="20.2" data-a="pop">{icon('layers')}Zip</span>
     <span class="chip" data-t0="20.8" data-a="pop">{icon('book-open')}Confluence</span></div>
  </div>
 </div>
</section>

<section class="scene" id="s3" data-s0="{SC['s3'][0]}" data-s1="{SC['s3'][1]}">
 <div class="win" data-t0="24.0" data-a="win">
  {sidebar('genie')}
  <div class="main">
   <div class="chh"><img src="genie.png" class="sbav">P2P Genie<span class="app">APP</span></div>
   <div class="feed">
    {msg(JR,'Jay Rathod','10:32 AM',Q_TW,t0=27.9)}
    <div class="typing" data-t0="28.1" data-t1="29.5" data-a="fade">P2P Genie is typing&hellip;</div>
    {msg(GENIE,'P2P Genie','10:32 AM',tw,app=True,t0=29.5)}
    {fb(33.2)}
   </div>
   <div class="compose"><span class="typed" data-type="{Q_TW}" data-t0="24.9" data-t1="27.5" data-clear="27.9"></span><span class="caret"></span><span class="ph" data-t1="24.9" data-a="none">Message P2P Genie</span><span class="send">{icon('send')}</span></div>
  </div>
 </div>
</section>

<section class="scene" id="s4" data-s0="{SC['s4'][0]}" data-s1="{SC['s4'][1]}">
 {topbar()}
 <div class="head"><div class="eyebrow" data-t0="38.4" data-a="up">Under the hood</div><div class="h1" data-t0="38.6" data-a="up">Text2SQL with role-based access</div></div>
 <div class="flow">
  <div class="lcol">
   <div class="card qcard" data-t0="38.9" data-a="up"><div class="lbl">{icon('message-square','tic')}Question</div>
    <div class="qq">&ldquo;Latest invoices processed for Twilio, maybe last three&rdquo;</div>
    <div class="srcs"><span class="chip">{icon('database')}NetSuite</span><span class="chip">{icon('layers')}Zip</span></div></div>
   <div class="card rules" data-t0="46.6" data-a="up"><div class="lbl" style="font-size:18px;font-weight:600;color:var(--mu);letter-spacing:.06em;text-transform:uppercase;display:flex;align-items:center;gap:10px;margin-bottom:8px">{icon('shield-check','tic')}Access rules</div>
    <div class="role" data-t0="47.0" data-a="up">{icon('shield-check')}Admins: full view</div>
    <div class="role" data-t0="47.5" data-a="up">{icon('users')}Managers: their reporting line</div>
    <div class="role" data-t0="48.0" data-a="up">{icon('lock')}Everyone else: their own records</div></div>
  </div>
  <div class="card sqlc" data-t0="39.2" data-a="up"><div class="lbl">{icon('zap','tic')}Query written for this question</div>
   <div class="code">{sql()}</div></div>
 </div>
</section>

<section class="scene" id="s5" data-s0="{SC['s5'][0]}" data-s1="{SC['s5'][1]}">
 <div class="win">
  {sidebar('genie')}
  <div class="main">
   <div class="chh"><img src="genie.png" class="sbav">P2P Genie<span class="app">APP</span></div>
   <div class="feed">
    {msg(JR,'Jay Rathod','11:04 AM',Q_MO)}
    {msg(GENIE,'P2P Genie','11:04 AM',mo_ans,app=True)}
    <div class="fb"><div class="fbq">&#128075; Was this answer helpful? Are you satisfied with agent output?</div>
     <div class="btns"><span class="btn yes">Yes</span><span class="btn no" id="noBtn" data-p0="54.6" data-p1="55.0">No</span></div></div>
    <div class="fb" data-t0="55.6" data-a="up"><div class="btns"><span class="btn">Continue with P2P Agent</span><span class="btn no" id="raiseBtn" data-p0="57.9" data-p1="58.3">Raise To Finance Team</span></div></div>
   </div>
   <div class="compose"><span class="ph">Message P2P Genie</span><span class="send">{icon('send')}</span></div>
  </div>
 </div>
 <svg class="cursor" id="cur" viewBox="0 0 24 24"><path d="M4 2l16 9-7 2-3 7z" fill="#0F172A" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/></svg>
 <div class="ring" id="ring"></div>
</section>

<section class="scene" id="s6" data-s0="{SC['s6'][0]}" data-s1="{SC['s6'][1]}">
 <div class="win">
  {sidebar('ap')}
  <div class="main">
   <div class="chh">{icon('lock')}p2p-ap-team-feedback</div>
   <div class="feed" style="padding-right:590px">
    {msg(GENIE,'P2P Genie','11:05 AM','''<b>&#8265;&#65039; Escalated from P2P Genie</b><br><b>Raised by:</b> <span class="mention y">@Jay Rathod</span> (Jay Rathod, <span style="color:#1264A3">jrathod@tekion.com</span>)<br><b>Question:</b> what was last payment to moana roundhouse operation copany
<div style="margin-top:10px"><span class="mention hlm" data-h0="63.4" data-h1="66.0">@Ambarish C</span> <span class="mention hlm" data-h0="63.4" data-h1="66.0">@Pushpender Dixit</span> please review. The full conversation is in the thread below. The user asked in a direct message with P2P Genie, so please reply to them directly.</div>
<div style="margin-top:10px;color:#1264A3;font-weight:700;font-size:16px">2 replies</div>''',app=True,t0=61.1)}
   </div>
   <div class="compose" style="margin-right:586px"><span class="ph">Message #p2p-ap-team-feedback</span><span class="send">{icon('send')}</span></div>
   <div class="thread" data-t0="64.3" data-a="slide">
    <div class="chh">Thread <span style="font-weight:400;color:#616061;font-size:17px">#p2p-ap-team-feedback</span></div>
    <div class="feed">{msg(GENIE,'P2P Genie','11:05 AM','<b>Conversation with P2P Genie</b><div style="margin-top:10px"><b>User:</b> '+Q_MO+'</div><div style="margin-top:10px"><b>P2P Genie:</b><br>'+mo_ans+'</div>',app=True)}</div>
   </div>
  </div>
 </div>
</section>

<section class="scene" id="s7" data-s0="{SC['s7'][0]}" data-s1="{SC['s7'][1]}">
 {topbar()}
 <div class="head"><div class="eyebrow" data-t0="69.5" data-a="up">The impact</div><div class="h1" data-t0="69.7" data-a="up">Self-service for P2P questions</div></div>
 <div class="grid">
  <div class="card kpi" data-t0="70.2" data-a="up"><div class="ic-box">{icon('users')}</div><div class="n">180+</div><div class="l">Approvers &amp; PO owners</div><div class="s">can now self-serve in Slack</div></div>
  <div class="card kpi" data-t0="70.7" data-a="up"><div class="ic-box">{icon('message-square')}</div><div class="n">~500</div><div class="l">Tickets a month</div><div class="s">to the AP Helpdesk today; Genie takes the routine ones</div></div>
  <div class="card kpi" data-t0="71.2" data-a="up"><div class="ic-box">{icon('timer')}</div><div class="n">Seconds</div><div class="l">To an answer</div><div class="s">instead of a ticket and a wait</div></div>
  <div class="card kpi" data-t0="71.7" data-a="up"><div class="ic-box">{icon('clock')}</div><div class="n">Time back</div><div class="l">For the AP team</div><div class="s">fewer manual lookups as adoption grows</div></div>
 </div>
</section>

<section class="scene" id="s8" data-s0="{SC['s8'][0]}" data-s1="{SC['s8'][1]}">
 <div class="c">
  <img class="logo" src="genie.png" data-t0="78.1" data-a="pop">
  <div class="h1" data-t0="78.3" data-a="up">Ask P2P Genie first.</div>
  <div class="pill" data-t0="78.8" data-a="up"><span class="dot"></span>Live in PROD &middot; Tekion Finance</div>
  <div class="by" data-t0="79.3" data-a="up">Built on UnifyApps</div>
 </div>
</section>

{caps()}
</div>
<script>
const E=x=>1-Math.pow(1-x,3), C=(x)=>Math.max(0,Math.min(1,x));
const CUR=[[51.5,1500,900],[53.6,1500,900],[54.5,{{el:'noBtn'}}],[56.6,{{el:'noBtn'}}],[57.8,{{el:'raiseBtn'}}],[60.9,{{el:'raiseBtn'}}]];
function pos(id){{const r=document.getElementById(id).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];}}
window.seek=function(t){{
 document.querySelectorAll('.scene').forEach(s=>{{const a=+s.dataset.s0,b=+s.dataset.s1;let o=C((t-a)/0.5)*C((b-t)/0.5);if(a===0)o=C((b-t)/0.5);s.style.opacity=o;s.style.display=o>0?'block':'none';}});
 document.querySelectorAll('[data-a]').forEach(el=>{{
  const t0=el.dataset.t0!==undefined?+el.dataset.t0:-1e9, t1=el.dataset.t1!==undefined?+el.dataset.t1:1e9, a=el.dataset.a;
  if(a==='none'){{el.style.display=t<t1?'':'none';return;}}
  const pin=E(C((t-t0)/(a==='cap'?0.35:0.6))), pout=C((t1-t)/0.3); const o=Math.min(pin,pout);
  let tr='';
  if(a==='up')tr=`translateY(${{(1-pin)*24}}px)`; if(a==='pop')tr=`scale(${{0.85+0.15*pin}})`;
  if(a==='cap')tr=`translateX(-50%) translateY(${{(1-pin)*14}}px)`; if(a==='win')tr=`translateY(${{(1-pin)*40}}px) scale(${{0.98+0.02*pin}})`;
  if(a==='slide')tr=`translateX(${{(1-pin)*560}}px)`;
  if(a==='rb'){{el.style.maxHeight=(pin*40)+'px';el.style.overflow='hidden';}}
  el.style.opacity=o; el.style.transform=tr;
  if(a==='up'&&el.classList.contains('msg')||el.classList.contains('fb')||el.classList.contains('typing'))el.style.display=(t<t0||t>t1)?'none':'';
 }});
 document.querySelectorAll('[data-type]').forEach(el=>{{const s=el.dataset.type,t0=+el.dataset.t0,t1=+el.dataset.t1;const n=Math.round(s.length*C((t-t0)/(t1-t0)));
  el.textContent=s.slice(0,n); if(el.dataset.clear&&t>=+el.dataset.clear)el.textContent='';}});
 document.querySelectorAll('[data-count]').forEach(el=>{{const v=+el.dataset.count,p=E(C((t-+el.dataset.c0)/(+el.dataset.c1-+el.dataset.c0)));el.textContent=(el.dataset.pre||'')+Math.round(v*p).toLocaleString();}});
 document.querySelectorAll('[data-h0]').forEach(el=>{{const on=t>=+el.dataset.h0&&t<=+el.dataset.h1;el.classList.toggle('on',on);
   if(el.classList.contains('hlm'))el.style.boxShadow=on?'0 0 0 3px #CDE7F5':'none';}});
 document.querySelectorAll('[data-p0]').forEach(el=>el.classList.toggle('pressed',t>=+el.dataset.p0&&t<=+el.dataset.p1));
 // cursor in s5
 const cur=document.getElementById('cur'),ring=document.getElementById('ring');
 if(t>=51.5&&t<=60.9){{let k=0;while(k<CUR.length-2&&t>CUR[k+1][0])k++;const A=CUR[k],B=CUR[k+1];
  const pa=A[1].el?pos(A[1].el):[A[1],A[2]], pb=B[1].el?pos(B[1].el):[B[1],B[2]]; const p=E(C((t-A[0])/Math.max(0.01,B[0]-A[0])));
  const x=pa[0]+(pb[0]-pa[0])*p,y=pa[1]+(pb[1]-pa[1])*p; cur.style.left=(x-4)+'px';cur.style.top=(y-2)+'px';cur.style.opacity=C((t-52.4)/0.4);
  const cl=[54.6,57.9].find(c=>t>=c&&t<c+0.5); if(cl){{const q=(t-cl)/0.5;ring.style.opacity=1-q;ring.style.left=(x-30)+'px';ring.style.top=(y-30)+'px';ring.style.transform=`scale(${{0.4+q}})`;}}else ring.style.opacity=0;}}
 else{{cur.style.opacity=0;ring.style.opacity=0;}}
}};
window.DUR={DUR};
</script></body></html>'''
open(f'{D}/p2p-v3.html', 'w').write(page)
print('ok', len(page))
