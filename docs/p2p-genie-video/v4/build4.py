# P2P Genie go-live video v4: editorial "paper" theme (warm paper, ink, one yellow accent,
# condensed headlines, hard-shadow line art, karaoke captions). Timeline is driven by the
# voice-over: line starts are computed from the TTS durations, and on-screen events are keyed
# to the moment a word is spoken (W(line, word)).
import re, os, html, json, sys, math
D = os.path.dirname(os.path.abspath(__file__))
VODIR = sys.argv[1] if len(sys.argv) > 1 else 'vo_m'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'p2p-v4.html'
meta = json.load(open(f'{D}/{VODIR}/meta.json'))

def icon(name, cls='ic'):
    s = open(f'{D}/icons/{name}.svg').read()
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'class="[^"]*"', '', s)
    s = s.replace('width="24"', '').replace('height="24"', '')
    return s.replace('<svg', f'<svg class="{cls}"', 1)

# caption text (what viewers read) for each spoken line
CAP = [
 'Meet P2P Genie. Now live for Tekion Finance.',
 'Every day, the AP Helpdesk gets around 23 new tickets. That’s roughly 500 a month.',
 'Most are routine questions about invoices, POs, payments and approvals. And each one means a manual lookup across NetSuite, Zip and Confluence.',
 'Now, employees simply ask P2P Genie, right in Slack.',
 'Ask for the latest invoices from Twilio, and in seconds Genie returns each bill with its amount, status, due date and any payment hold.',
 'Behind the scenes, Genie writes a fresh query for every question.',
 'And before it runs, role-based access is applied automatically, so people only see the data they’re allowed to see.',
 'Every answer asks for feedback. If it didn’t help, the user can keep going with Genie, or raise it to the Finance team in one click.',
 'The escalation lands in the AP channel, tags the team, and carries the full conversation. No back and forth.',
 'More than 180 approvers and PO owners can now self-serve. And the AP team gets its time back.',
 'P2P Genie. Ask it first.',
]
ACCENT = {'P2P', 'Genie', 'Genie.', 'Genie,', '23', '500', 'manual', 'lookup', 'Slack.', 'Twilio,', 'seconds', 'fresh', 'query',
          'role-based', 'access', 'feedback.', 'raise', 'one', 'click.', 'tags', 'full', 'conversation.', '180', 'self-serve.', 'time', 'back.', 'first.'}
SCENE_OF = [1, 2, 2, 3, 3, 4, 4, 5, 6, 7, 8]
GAP_SAME, GAP_NEW = 0.45, 1.05
EXTRA = {4: 0.7}   # extra breath before line index 4 (Twilio answer) so the message lands first

starts, t = [], 0.7
for i, m in enumerate(meta):
    if i:
        t += GAP_SAME if SCENE_OF[i] == SCENE_OF[i-1] else GAP_NEW
        t += EXTRA.get(i, 0)
    starts.append(round(t, 3)); t += m['dur']
DUR = round(t + 2.2, 2)

# ---- word timings: distribute caption words over the voiced segments of each line ----
def phrases(text):
    return [p for p in re.split(r'(?<=[,.?!:])\s+', text) if p]
WORDS = []   # per line: list of (word, t0, t1)
for i, m in enumerate(meta):
    segs = [(starts[i]+a, starts[i]+b) for a, b in m['segs']]
    ph = phrases(CAP[i])
    if len(ph) != len(segs):           # fall back: one span for the whole line
        ph, segs = [CAP[i]], [(segs[0][0], segs[-1][1])]
    ws = []
    for p, (a, b) in zip(ph, segs):
        words = p.split(); wt = [len(w) + 2 for w in words]; tot = sum(wt); c = a
        for w, k in zip(words, wt):
            d = (b - a) * k / tot; ws.append((w, round(c, 3), round(c + d, 3))); c += d
    WORDS.append(ws)

def W(line, word, end=False):
    """time the given word (substring match, first hit) is spoken in line (1-based)."""
    for w, a, b in WORDS[line-1]:
        if word.lower() in w.lower(): return b if end else a
    raise KeyError((line, word))
def L0(i): return starts[i-1]
def L1(i): return starts[i-1] + meta[i-1]['dur']

SC = {}
for s in range(1, 9):
    ls = [i+1 for i, x in enumerate(SCENE_OF) if x == s]
    SC[s] = (max(0, L0(ls[0]) - 0.65), L1(ls[-1]) + 0.55)
SC[1] = (0, SC[1][1]); SC[8] = (SC[8][0], DUR)
SC[3] = (SC[3][0] - 0.3, SC[3][1])

def caps():
    out = []
    for li, ws in enumerate(WORDS):
        chunks, cur = [], []
        for k, w in enumerate(ws):
            cur.append(w)
            end_phrase = w[0][-1] in ',.?!:'
            if len(cur) >= 6 or (end_phrase and len(cur) >= 3) or k == len(ws)-1:
                chunks.append(cur); cur = []
        if cur: chunks.append(cur)
        for ci, ch in enumerate(chunks):
            t0 = ch[0][1] - 0.08
            t1 = chunks[ci+1][0][1] - 0.08 if ci + 1 < len(chunks) else ch[-1][2] + 0.35
            spans = ''.join(f'<span class="w{" ac" if w.strip("’") in ACCENT else ""}" data-w0="{a}" data-w1="{b}">{html.escape(w)}</span> ' for w, a, b in ch)
            out.append(f'<div class="cap" data-t0="{t0:.2f}" data-t1="{t1:.2f}" data-a="cap">{spans.strip()}</div>')
    return '\n'.join(out)

# halftone spiral (decorative, as in the reference)
def spiral(n=260, R=150):
    dots = []
    for k in range(n):
        r = R * math.sqrt(k / n); a = k * 2.39996
        s = 1.2 + 4.2 * (1 - k / n) ** 0.7 if k > 6 else 0
        if s: dots.append(f'<circle cx="{R + r*math.cos(a):.1f}" cy="{R + r*math.sin(a):.1f}" r="{s:.2f}"/>')
    return f'<svg class="spiral" viewBox="0 0 {2*R} {2*R}"><g fill="currentColor">{"".join(dots)}</g></svg>'

GENIE = '<img class="av genie" src="genie.png">'
JR = '<div class="av init">JR</div>'
def sidebar(active):
    def row(label, key, ic='hash', extra=''):
        a = ' on' if key == active else ''
        return f'<div class="sbrow{a}">{extra or icon(ic,"sic")}<span>{label}</span></div>'
    return f'''<div class="sb"><div class="ws">Tekion</div>
  <div class="sbh">Channels</div>{row('general','general')}{row('finance-ops','fin')}{row('p2p-ap-team-feedback','ap','lock')}
  <div class="sbh">Direct messages</div>{row('P2P Genie','genie',extra='<img src="genie.png" class="sbav">')}
  {row('Ambarish C','amb',extra='<span class="sbav sbi">A</span>')}{row('Pushpender Dixit','pd',extra='<span class="sbav sbi">P</span>')}</div>'''
def msg(av, name, time, body, app=False, t0=None, cls=''):
    tag = '<span class="app">APP</span>' if app else ''
    da = f' data-t0="{t0:.2f}" data-a="msg"' if t0 is not None else ''
    return f'<div class="msg {cls}"{da}>{av}<div class="mb"><div class="mh"><b>{name}</b>{tag}<span class="mt">{time}</span></div><div class="mtx">{body}</div></div></div>'
def hl(text, t0, t1): return f'<span class="hl" data-h0="{t0:.2f}" data-h1="{t1:.2f}">{text}</span>'
def tagl(s): return f'<span class="tag">{s}</span>'

# ---------- Twilio answer (PROD answer format) ----------
h_end = L1(5) + 0.4
tw = f'''Here are the last 3 invoices processed for <b>US0245: Twilio Inc.</b>:
<div class="bill" data-t0="{W(5,'seconds')-0.2:.2f}" data-a="msg"><div><b>1. XDOSMV-2026-10</b> &mdash; {hl('USD 360,941.75',W(5,'amount'),h_end)} | {hl('Open',W(5,'status'),h_end)}</div>
<div>&bull; <b>Invoice Date:</b> 2026-10-31 | <b>Posting Date:</b> 2026-11-11</div>
<div>&bull; {hl('<b>Due Date:</b> 2026-12-15 &mdash; due in 9 days',W(5,'due'),h_end)}</div>
<div>&bull; {hl('<b>Payment Hold:</b> No',W(5,'hold'),h_end)}</div></div>
<div class="bill" data-t0="{W(5,'seconds')+0.4:.2f}" data-a="msg"><div><b>2. XDOSMV-2026-09</b> &mdash; USD 340,904.09 | Paid In Full</div>
<div>&bull; <b>Due Date:</b> 2026-11-14 &mdash; Paid &nbsp;&bull; <b>Payment Hold:</b> No</div></div>
<div class="bill" data-t0="{W(5,'seconds')+0.9:.2f}" data-a="msg"><div><b>3. XDOSMV-2022-10</b> &mdash; USD 1,751.17 | Paid In Full</div>
<div>&bull; <b>Due Date:</b> 2022-11-30 &mdash; Paid &nbsp;&bull; <b>Payment Hold:</b> No</div></div>
<div class="bill" data-t0="{W(5,'seconds')+1.4:.2f}" data-a="msg">The most recent open bill is due in 9 days, with no payment hold. Want me to check its approval status?</div>'''
Q_TW = 'Can you share the latest invoices processed for Twilio may be last three'
Q_MO = 'what was last payment to moana roundhouse operation copany'
mo_ans = '''The last payment to <b>Moana Roundhouse Operating Company LLC</b> was made on <b>February 3, 2026</b> via ACH.
<div class="kv"><b>Payment:</b> #1800553 via ACH &nbsp;&bull; <b>Amount:</b> USD 58,476.26</div>The prior payment was USD 11,550.00 on 2025-10-23.'''

t_type0, t_type1 = L0(4) + 0.3, L1(4) - 0.3
t_sent = L1(4) + 0.05
t_noclick = W(8, 'didn') - 0.15
t_raise = W(8, 'raise')
t_tags = W(9, 'tags'); t_thread = W(9, 'carries') - 0.2

# lane diagram (scene 4) timings
q0 = L0(6) + 0.2; qwrite = W(6, 'writes'); qfresh = W(6, 'fresh')
racc = W(7, 'role'); rsee = W(7, 'people'); rans = L1(7) - 1.2

page = f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:'Barlow Condensed';font-weight:500;src:url(BarlowCondensed-Medium.ttf)}}
@font-face{{font-family:'Barlow Condensed';font-weight:600;src:url(BarlowCondensed-SemiBold.ttf)}}
@font-face{{font-family:'Barlow Condensed';font-weight:700;src:url(BarlowCondensed-Bold.ttf)}}
:root{{--paper:#ECE8E1;--paper2:#F4F1EB;--ink:#141414;--tx:#2A2926;--mu:#77736B;--ln:#CFCAC1;--y:#F5C400;--ys:#FBE48A;
--f:'Inter',system-ui,'Noto Color Emoji',sans-serif;--fd:'Barlow Condensed','Inter',sans-serif;--mono:'JetBrains Mono',monospace}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1920px;height:1080px;overflow:hidden;background:var(--paper);font-family:var(--f);color:var(--tx);-webkit-font-smoothing:antialiased}}
#stage{{position:relative;width:1920px;height:1080px;overflow:hidden;background:var(--paper)}}
#stage:after{{content:'';position:absolute;inset:0;pointer-events:none;opacity:.35;
 background-image:radial-gradient(rgba(20,20,20,.05) 1px,transparent 1px);background-size:6px 6px}}
.spiral{{position:absolute;right:-60px;top:-70px;width:420px;height:420px;color:#BDB8AF;opacity:.75;z-index:0}}
.brand{{position:absolute;left:72px;top:54px;font-family:Georgia,'Times New Roman',serif;font-size:30px;color:var(--ink);letter-spacing:-.01em;z-index:3}}
.prog{{position:absolute;left:0;bottom:0;height:5px;background:var(--y);z-index:30}}
.scene{{position:absolute;inset:0;opacity:0;z-index:2}}
.tag{{display:inline-block;background:var(--ink);color:#fff;font:700 15px/1 var(--f);letter-spacing:.14em;text-transform:uppercase;padding:7px 10px 6px}}
.tag.y{{background:var(--y);color:var(--ink)}}
.h1{{font-family:var(--fd);font-weight:600;color:var(--ink);letter-spacing:-.005em;line-height:.98}}
.mark{{background:var(--y);padding:0 .12em;box-decoration-break:clone;-webkit-box-decoration-break:clone}}
.rule{{width:150px;height:16px;background:var(--ink)}}
.box{{background:var(--paper2);border:2.5px solid var(--ink);box-shadow:7px 7px 0 var(--ink);border-radius:10px}}
.blk{{background:var(--ink);color:#fff;border-radius:12px;box-shadow:7px 7px 0 #8E897F;display:flex;align-items:center;justify-content:center}}
.blk svg{{width:56%;height:56%;stroke-width:1.75}}
.ic{{width:30px;height:30px;flex:none;stroke-width:1.75}}
.lbl{{font:500 22px/1.35 var(--fd);color:var(--tx);letter-spacing:.01em;text-align:center}}
/* captions: karaoke */
.cap{{position:absolute;left:50%;bottom:58px;transform:translateX(-50%);background:var(--ink);color:#fff;padding:13px 22px 14px;
 font:600 31px/1.2 var(--f);white-space:nowrap;opacity:0;z-index:40;letter-spacing:-.005em}}
.cap .w{{color:#8D8A84}} .cap .w.done{{color:#fff}} .cap .w.ac.done{{color:var(--y)}} .cap .w.now{{color:var(--y)}}
/* s1 */
#s1 .c{{position:absolute;left:150px;top:300px}}
#s1 .h1{{font-size:178px;margin-top:40px}} #s1 .sub{{font:500 40px/1.3 var(--fd);color:var(--mu);margin-top:34px;letter-spacing:.01em}}
#s1 .live{{margin-top:44px;display:flex;gap:12px;align-items:center}}
#s1 .gbig{{position:absolute;right:250px;top:330px;width:330px;height:330px;border-radius:40px;border:3px solid var(--ink);box-shadow:12px 12px 0 var(--ink);overflow:hidden;background:#fff}}
#s1 .gbig img{{width:100%;height:100%}}
/* s2 */
.hd{{position:absolute;left:150px;top:150px}} .hd .h1{{font-size:84px;margin-top:22px}}
#s2 .stats{{position:absolute;left:150px;top:420px;display:flex;gap:60px}}
.stat{{width:470px;padding:34px 40px 36px}} .stat .n{{font:700 168px/0.9 var(--fd);color:var(--ink);font-variant-numeric:tabular-nums}}
.stat .l{{font:600 34px/1.2 var(--fd);color:var(--ink);margin-top:16px;letter-spacing:.01em}} .stat .s{{font-size:20px;color:var(--mu);margin-top:8px}}
#s2 .arrow{{position:absolute;left:665px;top:560px;width:60px;height:4px;background:var(--ink)}}
#s2 .qs{{position:absolute;left:150px;top:420px;right:150px;display:grid;grid-template-columns:repeat(4,1fr);gap:44px}}
.qt{{display:flex;flex-direction:column;align-items:center;gap:20px}}
.qt .blk{{width:140px;height:140px}} .qt .q{{font:500 22px/1.35 var(--f);color:var(--mu);text-align:center;font-style:italic;max-width:290px}}
.qt .n{{font:600 38px/1 var(--fd);color:var(--ink)}}
#s2 .sys{{position:absolute;left:150px;right:150px;top:790px;display:flex;align-items:center;gap:26px}}
#s2 .sys .line{{flex:1;height:0;border-top:2.5px dashed var(--ink)}}
.chip{{display:inline-flex;align-items:center;gap:12px;padding:12px 20px;background:var(--paper2);border:2.5px solid var(--ink);box-shadow:5px 5px 0 var(--ink);border-radius:8px;font:600 26px/1 var(--fd);color:var(--ink);letter-spacing:.02em}}
.chip .ic{{width:24px;height:24px}}
.sys .lk{{font:600 28px/1 var(--fd);color:var(--ink);letter-spacing:.02em}}
/* slack window, restyled to the theme */
.win{{position:absolute;left:170px;right:170px;top:92px;height:830px;display:flex;border-radius:12px;overflow:hidden;background:#fff;border:3px solid var(--ink);box-shadow:12px 12px 0 var(--ink)}}
.sb{{width:290px;background:var(--ink);color:#BEBAB2;padding:18px 0;font-size:18px;flex:none}}
.ws{{color:#fff;font:700 24px/1 var(--fd);letter-spacing:.03em;padding:4px 22px 18px;border-bottom:1px solid #2E2D2A}}
.sbh{{padding:18px 22px 8px;font-size:14px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#77736B}}
.sbrow{{display:flex;align-items:center;gap:10px;padding:7px 14px;margin:0 8px;border-radius:6px}}
.sbrow.on{{background:var(--y);color:var(--ink);font-weight:700}}
.sic{{width:17px;height:17px}} .sbav{{width:22px;height:22px;border-radius:5px}}
.sbi{{display:inline-flex;align-items:center;justify-content:center;background:#4A4843;color:#fff;font-size:12px;font-weight:700}}
.main{{flex:1;display:flex;flex-direction:column;min-width:0;position:relative}}
.chh{{height:66px;border-bottom:2px solid var(--ink);display:flex;align-items:center;gap:10px;padding:0 24px;font:700 22px/1 var(--f);color:var(--ink);flex:none}}
.chh .sbav{{width:28px;height:28px}} .chh .ic{{width:20px;height:20px}}
.feed{{flex:1;padding:20px 28px;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;gap:14px}}
.msg{{display:flex;gap:14px;font-size:18px;line-height:1.45;color:#1D1C1D}}
.av{{width:44px;height:44px;border-radius:8px;flex:none}} .init{{background:#4A4843;color:#fff;font-weight:700;font-size:17px;display:flex;align-items:center;justify-content:center}}
.mh{{display:flex;align-items:center;gap:8px}} .mh b{{font-weight:800}} .mt{{color:#77736B;font-size:15px}}
.app{{font-size:11px;font-weight:700;color:#55524C;background:#ECE8E1;border-radius:3px;padding:1px 5px}}
.bill{{margin-top:8px}} .kv{{margin:6px 0}}
.compose{{margin:0 28px 22px;border:2px solid var(--ink);border-radius:10px;padding:14px 16px;font-size:19px;color:#1D1C1D;min-height:58px;display:flex;align-items:center;gap:8px;flex:none}}
.compose .ph{{color:#8D8A84}} .caret{{width:2px;height:24px;background:var(--ink)}}
.compose .send{{margin-left:auto;width:38px;height:34px;border-radius:6px;background:var(--ink);display:flex;align-items:center;justify-content:center}}
.compose .send svg{{width:18px;height:18px;color:var(--y)}}
.typing{{font-size:15px;color:#77736B;padding-left:58px}}
.fb{{margin-left:58px;border-left:4px solid var(--y);padding:4px 0 4px 14px;font-size:18px;color:#1D1C1D}}
.btns{{display:flex;gap:10px;margin-top:10px}}
.btn{{padding:9px 18px;border-radius:6px;font-weight:700;font-size:16px;border:2px solid var(--ink);background:#fff;color:var(--ink)}}
.btn.pri{{background:var(--ink);color:#fff}} .btn.y{{background:var(--y)}}
.btn.pressed{{transform:translate(2px,2px) scale(.97);box-shadow:none}}
.hl{{border-radius:3px}} .hl.on{{background:var(--ys);box-shadow:0 0 0 3px var(--ys)}}
.mention{{background:#F1EEE7;color:#1D1C1D;border-radius:3px;padding:0 3px;font-weight:700}} .mention.on{{background:var(--y)}}
.thread{{position:absolute;top:0;right:0;bottom:0;width:560px;background:#fff;border-left:2px solid var(--ink);display:flex;flex-direction:column}}
.thread .feed{{justify-content:flex-start}}
.cursor{{position:absolute;width:34px;height:34px;z-index:20;opacity:0;pointer-events:none}}
.ring{{position:absolute;width:64px;height:64px;border-radius:50%;border:3px solid var(--y);opacity:0;z-index:19}}
.side{{position:absolute;left:170px;top:40px;display:flex;gap:10px;align-items:center;z-index:5}}
/* s4 lanes */
#s4 .lanes{{position:absolute;left:150px;right:150px;top:150px;height:720px}}
.lane{{position:absolute;top:0;bottom:0;width:0;border-left:2px dashed #A9A49B}}
.lane .hdx{{position:absolute;top:-6px;left:0;transform:translateX(-50%);white-space:nowrap}}
.lane .node{{position:absolute;top:60px;left:0;transform:translateX(-50%);display:flex;flex-direction:column;align-items:center;gap:16px;width:300px}}
.lane .blk,.lane .phn{{width:120px;height:120px}}
.phn{{border:3px solid var(--ink);border-radius:18px;background:var(--paper2);box-shadow:7px 7px 0 var(--ink);display:flex;align-items:center;justify-content:center}}
.phn svg{{width:54%;height:54%}}
.arr{{position:absolute;height:0;border-top:2.5px solid var(--ink)}}
.arr.d{{border-top-style:dashed}}
.arr:after{{content:'';position:absolute;right:-2px;top:-8.5px;border-left:14px solid var(--ink);border-top:7px solid transparent;border-bottom:7px solid transparent}}
.arr.l:after{{right:auto;left:-2px;border-left:0;border-right:14px solid var(--ink)}}
.pillx{{position:absolute;transform:translate(-50%,-50%);background:#fff;border:2px solid var(--ink);border-radius:999px;padding:8px 16px;font:600 19px/1 var(--f);color:var(--ink);white-space:nowrap;display:flex;gap:8px;align-items:center}}
.pillx.y{{background:var(--y)}} .pillx .ic{{width:20px;height:20px}}
.sqlb{{position:absolute;background:#fff;border:2.5px solid var(--ink);box-shadow:7px 7px 0 var(--ink);border-radius:10px;padding:20px 24px;font:500 19px/1.6 var(--mono);color:var(--ink);white-space:pre}}
.sqlb .rb{{background:var(--y);margin:0 -10px;padding:0 10px;display:block}}
.note{{position:absolute;border-left:4px solid var(--y);padding:2px 0 2px 14px;font:500 22px/1.35 var(--fd);color:var(--tx);letter-spacing:.01em}}
/* s7 */
#s7 .grid{{position:absolute;left:150px;right:150px;top:400px;display:grid;grid-template-columns:repeat(4,1fr);gap:40px}}
.kpi{{padding:32px 30px 34px;min-height:340px}} .kpi .blk{{width:76px;height:76px;border-radius:10px;box-shadow:5px 5px 0 #8E897F}}
.kpi .n{{white-space:nowrap;font:700 92px/1 var(--fd);color:var(--ink);margin-top:28px}}
.kpi .l{{font:600 30px/1.15 var(--fd);color:var(--ink);margin-top:12px;letter-spacing:.01em}} .kpi .s{{font-size:19px;color:var(--mu);margin-top:10px;line-height:1.4}}
/* s8 */
#s8 .c{{position:absolute;left:150px;top:330px}} #s8 .h1{{font-size:170px;margin-top:40px}}
#s8 .by{{font:500 34px/1.3 var(--fd);color:var(--mu);margin-top:36px;letter-spacing:.01em}}
#s8 .gbig{{position:absolute;right:250px;top:340px;width:300px;height:300px;border-radius:36px;border:3px solid var(--ink);box-shadow:12px 12px 0 var(--ink);overflow:hidden;background:#fff}}
#s8 .gbig img{{width:100%;height:100%}}
</style></head><body><div id="stage">
{spiral()}
<div class="prog" id="prog"></div>

<section class="scene" id="s1" data-s0="{SC[1][0]}" data-s1="{SC[1][1]}">
 <div class="brand">UnifyApps</div>
 <div class="c">
  <div class="rule" data-t0="0.15" data-a="wipe"></div>
  <div class="h1" data-t0="0.3" data-a="up">Meet <span class="mark">P2P Genie</span></div>
  <div class="sub" data-t0="{W(1,'Now'):.2f}" data-a="up">The AP Helpdesk, answering in Slack</div>
  <div class="live" data-t0="{W(1,'live'):.2f}" data-a="up"><span class="tag y">Live in PROD</span><span class="tag">Tekion Finance</span></div>
 </div>
 <div class="gbig" data-t0="0.5" data-a="pop"><img src="genie.png"></div>
</section>

<section class="scene" id="s2" data-s0="{SC[2][0]}" data-s1="{SC[2][1]}">
 <div class="hd"><span class="tag" data-t0="{L0(2)-0.3:.2f}" data-a="up">The problem</span>
  <div class="h1" data-t0="{L0(2)-0.2:.2f}" data-a="up" data-t1="{L1(2)+0.2:.2f}">Tickets pile up <span class="mark">every day</span></div></div>
 <div class="stats" data-t1="{L1(2)+0.25:.2f}" data-a="fade" data-t0="-1">
  <div class="box stat" data-t0="{W(2,'around')-0.3:.2f}" data-a="up"><div class="n" data-count="23" data-c0="{W(2,'around'):.2f}" data-c1="{W(2,'tickets.'):.2f}">0</div><div class="l">new tickets a day</div><div class="s">3-month average</div></div>
  <div class="box stat" data-t0="{W(2,'roughly')-0.3:.2f}" data-a="up"><div class="n" data-count="500" data-pre="~" data-c0="{W(2,'roughly'):.2f}" data-c1="{W(2,'month.',True):.2f}">~0</div><div class="l">tickets a month</div><div class="s">on working days</div></div>
 </div>
 <div class="hd" style="z-index:1"><span class="tag" style="visibility:hidden">x</span>
  <div class="h1" data-t0="{L0(3)-0.1:.2f}" data-a="up">Most are <span class="mark">routine</span> questions</div></div>
 <div class="qs">
  <div class="qt" data-t0="{W(3,'invoices'):.2f}" data-a="up"><div class="blk">{icon('file-text')}</div><div class="n">Invoices</div><div class="q">“Is my invoice paid?”</div></div>
  <div class="qt" data-t0="{W(3,'POs'):.2f}" data-a="up"><div class="blk">{icon('package')}</div><div class="n">POs</div><div class="q">“How much is left on my PO?”</div></div>
  <div class="qt" data-t0="{W(3,'payments'):.2f}" data-a="up"><div class="blk">{icon('credit-card')}</div><div class="n">Payments</div><div class="q">“When was the vendor paid?”</div></div>
  <div class="qt" data-t0="{W(3,'approvals'):.2f}" data-a="up"><div class="blk">{icon('badge-check')}</div><div class="n">Approvals</div><div class="q">“Whose approval is it on?”</div></div>
 </div>
 <div class="sys">
  <span class="lk" data-t0="{W(3,'manual')-0.2:.2f}" data-a="up">Each one = a manual lookup in</span><span class="line" data-t0="{W(3,'manual'):.2f}" data-a="wipe"></span>
  <span class="chip" data-t0="{W(3,'NetSuite'):.2f}" data-a="pop">{icon('database')}NetSuite</span>
  <span class="chip" data-t0="{W(3,'Zip'):.2f}" data-a="pop">{icon('layers')}Zip</span>
  <span class="chip" data-t0="{W(3,'Confluence'):.2f}" data-a="pop">{icon('book-open')}Confluence</span>
 </div>
</section>

<section class="scene" id="s3" data-s0="{SC[3][0]}" data-s1="{SC[3][1]}">
 <div class="win" data-t0="{SC[3][0]:.2f}" data-a="win">
  {sidebar('genie')}
  <div class="main">
   <div class="chh"><img src="genie.png" class="sbav">P2P Genie<span class="app">APP</span></div>
   <div class="feed">
    {msg(JR,'Jay Rathod','10:32 AM',Q_TW,t0=t_sent)}
    <div class="typing" data-t0="{t_sent+0.2:.2f}" data-t1="{L0(5)+0.5:.2f}" data-a="fade">P2P Genie is typing&hellip;</div>
    {msg(GENIE,'P2P Genie','10:32 AM',tw,app=True,t0=L0(5)+0.5)}
    <div class="fb" data-t0="{L1(5)-0.6:.2f}" data-a="msg"><div>&#128075; Was this answer helpful? Are you satisfied with agent output?</div><div class="btns"><span class="btn pri">Yes</span><span class="btn">No</span></div></div>
   </div>
   <div class="compose"><span class="typed" data-type="{Q_TW}" data-t0="{t_type0:.2f}" data-t1="{t_type1:.2f}" data-clear="{t_sent:.2f}"></span><span class="caret"></span><span class="ph" data-t1="{t_type0:.2f}" data-a="none">Message P2P Genie</span><span class="send">{icon('send')}</span></div>
  </div>
 </div>
</section>

<section class="scene" id="s4" data-s0="{SC[4][0]}" data-s1="{SC[4][1]}">
 <div class="side"><span class="tag">Behind the scenes</span></div>
 <div class="lanes">
  <div class="lane" style="left:6%"><div class="hdx"><span class="tag">Employee</span></div><div class="node"><div class="phn">{icon('user')}</div><div class="lbl">Asks in plain English,<br>in Slack</div></div></div>
  <div class="lane" style="left:36%"><div class="hdx"><span class="tag">P2P Genie</span></div><div class="node"><div class="blk">{icon('bot')}</div><div class="lbl">Writes a fresh query<br>for every question</div></div></div>
  <div class="lane" style="left:64%"><div class="hdx"><span class="tag">Access control</span></div><div class="node"><div class="blk">{icon('shield-check')}</div><div class="lbl">Adds the signed-in user’s<br>access scope</div></div></div>
  <div class="lane" style="left:94%"><div class="hdx"><span class="tag">NetSuite · Zip</span></div><div class="node"><div class="blk">{icon('database')}</div><div class="lbl">Returns only<br>permitted rows</div></div></div>
  <div class="arr" style="left:6%;width:30%;top:330px" data-t0="{q0:.2f}" data-a="wipe"></div>
  <div class="pillx" style="left:21%;top:330px" data-t0="{q0+0.3:.2f}" data-a="pop">{icon('message-square')}“Latest Twilio invoices”</div>
  <div class="sqlb" style="left:20%;top:400px" data-t0="{qwrite:.2f}" data-a="up"><span data-type="SELECT tranid, total, status, duedate" data-t0="{qwrite+0.1:.2f}" data-t1="{qwrite+1.0:.2f}"></span>
<span data-type="FROM   vendorbill" data-t0="{qwrite+1.0:.2f}" data-t1="{qwrite+1.4:.2f}"></span>
<span data-type="WHERE  vendor LIKE '%TWILIO%'" data-t0="{qwrite+1.4:.2f}" data-t1="{qwrite+2.0:.2f}"></span>
<span class="rb" data-t0="{racc:.2f}" data-a="rb">  AND  /* your access scope */</span></div>
  <div class="arr" style="left:36%;width:28%;top:300px" data-t0="{racc-0.4:.2f}" data-a="wipe"></div>
  <div class="pillx y" style="left:50%;top:300px" data-t0="{racc-0.1:.2f}" data-a="pop">{icon('lock')}Access applied before it runs</div>
  <div class="arr" style="left:64%;width:30%;top:330px" data-t0="{rsee-0.3:.2f}" data-a="wipe"></div>
  <div class="note" style="left:66%;top:400px;width:440px" data-t0="{rsee:.2f}" data-a="up"><b>Admins</b> see everything.<br><b>Managers</b> see their reporting line.<br><b>Everyone else</b> sees their own records.</div>
  <div class="arr d l" style="left:6%;width:88%;top:640px" data-t0="{rans:.2f}" data-a="wipe"></div>
  <div class="pillx" style="left:50%;top:640px" data-t0="{rans+0.4:.2f}" data-a="pop">{icon('check')}Answer in seconds, in the same chat</div>
 </div>
</section>

<section class="scene" id="s5" data-s0="{SC[5][0]}" data-s1="{SC[5][1]}">
 <div class="win">
  {sidebar('genie')}
  <div class="main">
   <div class="chh"><img src="genie.png" class="sbav">P2P Genie<span class="app">APP</span></div>
   <div class="feed">
    {msg(JR,'Jay Rathod','11:04 AM',Q_MO)}
    {msg(GENIE,'P2P Genie','11:04 AM',mo_ans,app=True)}
    <div class="fb" data-t0="{L0(8)+0.2:.2f}" data-a="msg"><div>&#128075; Was this answer helpful? Are you satisfied with agent output?</div>
     <div class="btns"><span class="btn pri">Yes</span><span class="btn" id="noBtn" data-p0="{t_noclick:.2f}" data-p1="{t_noclick+0.35:.2f}">No</span></div></div>
    <div class="fb" data-t0="{t_noclick+0.5:.2f}" data-a="msg"><div class="btns"><span class="btn">Continue with P2P Agent</span><span class="btn y" id="raiseBtn" data-p0="{t_raise:.2f}" data-p1="{t_raise+0.35:.2f}">Raise To Finance Team</span></div></div>
   </div>
   <div class="compose"><span class="ph">Message P2P Genie</span><span class="send">{icon('send')}</span></div>
  </div>
 </div>
 <svg class="cursor" id="cur" viewBox="0 0 24 24"><path d="M4 2l16 9-7 2-3 7z" fill="#141414" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/></svg>
 <div class="ring" id="ring"></div>
</section>

<section class="scene" id="s6" data-s0="{SC[6][0]}" data-s1="{SC[6][1]}">
 <div class="win">
  {sidebar('ap')}
  <div class="main">
   <div class="chh">{icon('lock')}p2p-ap-team-feedback</div>
   <div class="feed" style="padding-right:590px">
    {msg(GENIE,'P2P Genie','11:05 AM',f"""<b>Escalated from P2P Genie</b><br><b>Raised by:</b> <span class="mention">@Jay Rathod</span><br><b>Question:</b> {Q_MO}
<div style="margin-top:10px"><span class="mention" data-h0="{t_tags:.2f}" data-h1="{L1(9)+0.5:.2f}">@Ambarish C</span> <span class="mention" data-h0="{t_tags+0.15:.2f}" data-h1="{L1(9)+0.5:.2f}">@Pushpender Dixit</span> please review. The full conversation is in the thread below. The user asked in a DM with P2P Genie, so please reply to them directly.</div>
<div style="margin-top:10px;font-weight:700;font-size:16px;text-decoration:underline">2 replies</div>""",app=True,t0=L0(9))}
   </div>
   <div class="compose" style="margin-right:586px"><span class="ph">Message #p2p-ap-team-feedback</span><span class="send">{icon('send')}</span></div>
   <div class="thread" data-t0="{t_thread:.2f}" data-a="slide">
    <div class="chh">Thread <span style="font-weight:400;color:#77736B;font-size:17px">#p2p-ap-team-feedback</span></div>
    <div class="feed">{msg(GENIE,'P2P Genie','11:05 AM','<b>Conversation with P2P Genie</b><div style="margin-top:10px"><b>User:</b> '+Q_MO+'</div><div style="margin-top:10px"><b>P2P Genie:</b><br>'+mo_ans+'</div>',app=True)}</div>
   </div>
  </div>
 </div>
</section>

<section class="scene" id="s7" data-s0="{SC[7][0]}" data-s1="{SC[7][1]}">
 <div class="hd"><span class="tag" data-t0="{L0(10)-0.4:.2f}" data-a="up">The impact</span>
  <div class="h1" data-t0="{L0(10)-0.3:.2f}" data-a="up">Self-service for <span class="mark">P2P questions</span></div></div>
 <div class="grid">
  <div class="box kpi" data-t0="{W(10,'180'):.2f}" data-a="up"><div class="blk">{icon('users')}</div><div class="n">180+</div><div class="l">Approvers &amp; PO owners</div><div class="s">can now self-serve in Slack</div></div>
  <div class="box kpi" data-t0="{W(10,'self-serve'):.2f}" data-a="up"><div class="blk">{icon('message-square')}</div><div class="n">~500</div><div class="l">Tickets a month</div><div class="s">Genie takes the routine ones</div></div>
  <div class="box kpi" data-t0="{W(10,'team'):.2f}" data-a="up"><div class="blk">{icon('timer')}</div><div class="n">Seconds</div><div class="l">To an answer</div><div class="s">instead of a ticket and a wait</div></div>
  <div class="box kpi" data-t0="{W(10,'time'):.2f}" data-a="up"><div class="blk">{icon('clock')}</div><div class="n">Time back</div><div class="l">For the AP team</div><div class="s">fewer manual lookups as adoption grows</div></div>
 </div>
</section>

<section class="scene" id="s8" data-s0="{SC[8][0]}" data-s1="{SC[8][1]}">
 <div class="brand">UnifyApps</div>
 <div class="c">
  <div class="rule" data-t0="{SC[8][0]+0.1:.2f}" data-a="wipe"></div>
  <div class="h1" data-t0="{SC[8][0]+0.25:.2f}" data-a="up">Ask <span class="mark">P2P Genie</span> first.</div>
  <div class="by" data-t0="{W(11,'Ask'):.2f}" data-a="up">Live in Slack for Tekion Finance &middot; Built on UnifyApps</div>
 </div>
 <div class="gbig" data-t0="{SC[8][0]+0.4:.2f}" data-a="pop"><img src="genie.png"></div>
</section>

{caps()}
</div>
<script>
const E=x=>1-Math.pow(1-x,3), C=x=>Math.max(0,Math.min(1,x));
const CUR=[[{SC[5][0]:.2f},1450,880],[{t_noclick-1.2:.2f},1450,880],[{t_noclick-0.05:.2f},{{el:'noBtn'}}],[{t_raise-1.1:.2f},{{el:'noBtn'}}],[{t_raise-0.05:.2f},{{el:'raiseBtn'}}],[{SC[5][1]:.2f},{{el:'raiseBtn'}}]];
const CLICKS=[{t_noclick:.2f},{t_raise:.2f}];
function pos(id){{const r=document.getElementById(id).getBoundingClientRect();return [r.left+r.width*0.45,r.top+r.height*0.55];}}
window.seek=function(t){{
 document.getElementById('prog').style.width=(1920*t/{DUR})+'px';
 document.querySelector('.spiral').style.transform=`rotate(${{t*4}}deg)`;
 document.querySelectorAll('.scene').forEach(s=>{{const a=+s.dataset.s0,b=+s.dataset.s1;let o=C((t-a)/0.45)*C((b-t)/0.45);if(a===0)o=C((b-t)/0.45);if(b>={DUR})o=C((t-a)/0.45);s.style.opacity=o;s.style.display=o>0?'block':'none';}});
 document.querySelectorAll('[data-a]').forEach(el=>{{
  const t0=el.dataset.t0!==undefined?+el.dataset.t0:-1e9, t1=el.dataset.t1!==undefined?+el.dataset.t1:1e9, a=el.dataset.a;
  if(a==='none'){{el.style.display=t<t1?'':'none';return;}}
  const pin=E(C((t-t0)/(a==='cap'?0.06:0.55))), pout=C((t1-t)/(a==='cap'?0.05:0.3)); const o=Math.min(pin,pout);
  let tr='';
  if(a==='up')tr=`translateY(${{(1-pin)*26}}px)`; if(a==='pop')tr=`scale(${{0.88+0.12*pin}})`;
  if(a==='cap')tr=`translateX(-50%) translateY(${{(1-pin)*8}}px)`; if(a==='win')tr=`translateY(${{(1-pin)*40}}px)`;
  if(a==='slide')tr=`translateX(${{(1-pin)*560}}px)`;
  if(a==='wipe'){{el.style.clipPath=`inset(-20px ${{(1-pin)*100}}% -20px 0)`;el.style.opacity=pout;return;}}
  if(a==='rb'){{el.style.opacity=pin;el.style.transform=`translateX(${{(1-pin)*-16}}px)`;return;}}
  if(a==='msg'){{el.style.display=(t<t0||t>t1)?'none':'';tr=`translateY(${{(1-pin)*14}}px)`;}}
  if(a==='fade'&&el.classList.contains('typing'))el.style.display=(t<t0||t>t1)?'none':'';
  el.style.opacity=o; el.style.transform=tr;
 }});
 document.querySelectorAll('[data-type]').forEach(el=>{{const s=el.dataset.type,t0=+el.dataset.t0,t1=+el.dataset.t1;const n=Math.round(s.length*C((t-t0)/(t1-t0)));
  el.textContent=s.slice(0,n); if(el.dataset.clear&&t>=+el.dataset.clear)el.textContent='';}});
 document.querySelectorAll('[data-count]').forEach(el=>{{const v=+el.dataset.count,p=E(C((t-+el.dataset.c0)/(+el.dataset.c1-+el.dataset.c0)));el.textContent=(el.dataset.pre||'')+Math.round(v*p).toLocaleString();}});
 document.querySelectorAll('[data-w0]').forEach(el=>{{const a=+el.dataset.w0,b=+el.dataset.w1;el.classList.toggle('now',t>=a&&t<b);el.classList.toggle('done',t>=b);}});
 document.querySelectorAll('[data-h0]').forEach(el=>el.classList.toggle('on',t>=+el.dataset.h0&&t<=+el.dataset.h1));
 document.querySelectorAll('[data-p0]').forEach(el=>el.classList.toggle('pressed',t>=+el.dataset.p0&&t<=+el.dataset.p1));
 const cur=document.getElementById('cur'),ring=document.getElementById('ring');
 if(t>={SC[5][0]:.2f}&&t<={SC[5][1]:.2f}){{let k=0;while(k<CUR.length-2&&t>CUR[k+1][0])k++;const A=CUR[k],B=CUR[k+1];
  const pa=A[1].el?pos(A[1].el):[A[1],A[2]], pb=B[1].el?pos(B[1].el):[B[1],B[2]]; const p=E(C((t-A[0])/Math.max(0.01,B[0]-A[0])));
  const x=pa[0]+(pb[0]-pa[0])*p,y=pa[1]+(pb[1]-pa[1])*p; cur.style.left=(x-4)+'px';cur.style.top=(y-2)+'px';cur.style.opacity=C((t-{SC[5][0]+0.5:.2f})/0.4);
  const cl=CLICKS.find(c=>t>=c&&t<c+0.5); if(cl!==undefined){{const q=(t-cl)/0.5;ring.style.opacity=1-q;ring.style.left=(x-32)+'px';ring.style.top=(y-32)+'px';ring.style.transform=`scale(${{0.4+q}})`;}}else ring.style.opacity=0;}}
 else{{cur.style.opacity=0;ring.style.opacity=0;}}
}};
window.DUR={DUR};
</script></body></html>'''
open(f'{D}/{OUT}', 'w').write(page)
json.dump({'starts': starts, 'dur': DUR, 'scenes': SC}, open(f'{D}/{OUT}.timing.json', 'w'))
print('ok', OUT, 'DUR', DUR, 'starts', starts)
