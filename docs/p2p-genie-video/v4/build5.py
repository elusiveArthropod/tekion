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
import os
FONT_CSS = ''
if os.environ.get('FONT') == 'jakarta':
    FONT_CSS = """@font-face{font-family:'Plus Jakarta Sans';font-weight:200 800;src:url(PlusJakartaSans.ttf)}
:root{--fd:'Plus Jakarta Sans','Inter',sans-serif}
.brand{font:800 30px/1 var(--fd)!important;letter-spacing:-.02em}
.h1{font-weight:800!important;letter-spacing:-.03em!important;line-height:1.04!important}
.hero .h1{font-size:132px!important} .hd .h1{font-size:68px!important}
.hero .sub{font-size:33px!important;font-weight:500!important;letter-spacing:-.01em!important}
.stat .n{font-size:176px!important;font-weight:800!important;letter-spacing:-.04em} .stat .l{font-size:34px!important;font-weight:700!important;letter-spacing:-.015em} .stat .s{font-size:22px!important}
.qt .n{font-size:36px!important;font-weight:700!important;letter-spacing:-.02em} .qt .q{font-size:21px!important}
.lbl{font-size:21px!important;font-weight:600!important} .sys .lk{font-size:26px!important;font-weight:700!important} .chip{font-size:25px!important;font-weight:700!important}
.shot .bar{font-size:22px!important;font-weight:700!important;letter-spacing:-.01em!important} .note{font-size:22px!important}
.kpi .n{font-size:58px!important;font-weight:800!important;letter-spacing:-.035em} .kpi .l{font-size:23px!important;font-weight:700!important;letter-spacing:-.01em} .kpi .s{font-size:19px!important}
"""

# ================= v5 layout: centred compositions, one type system, themed chat cards =================
h_end = L1(5) + 0.4
def bills_tw():
    s0 = W(5, 'seconds')
    return f'''<div>Here are the last 3 invoices processed for <b>US0245: Twilio Inc.</b></div>
<div class="bill" data-t0="{s0-0.2:.2f}" data-a="msg"><div class="bh">1. XDOSMV-2026-10</div>
<div class="kvs"><span>{hl('<em>Amount</em> USD 360,941.75',W(5,'amount'),h_end)}</span><span>{hl('<em>Status</em> Open',W(5,'status'),h_end)}</span><span>{hl('<em>Due</em> 15 Dec 2026, in 9 days',W(5,'due'),h_end)}</span><span>{hl('<em>Payment hold</em> No',W(5,'hold'),h_end)}</span></div></div>
<div class="bill" data-t0="{s0+0.4:.2f}" data-a="msg"><div class="bh">2. XDOSMV-2026-09</div><div class="kvs"><span><em>Amount</em> USD 340,904.09</span><span><em>Status</em> Paid in full</span></div></div>
<div class="bill" data-t0="{s0+0.9:.2f}" data-a="msg"><div class="bh">3. XDOSMV-2022-10</div><div class="kvs"><span><em>Amount</em> USD 1,751.17</span><span><em>Status</em> Paid in full</span></div></div>'''
Q_TW = 'Can you share the latest invoices processed for Twilio may be last three'
Q_MO = 'what was last payment to moana roundhouse operation copany'
mo_ans = '''The last payment to <b>Moana Roundhouse Operating Company LLC</b> was made on <b>3 Feb 2026</b> via ACH.
<div class="kvs" style="margin-top:10px"><span><em>Payment</em> #1800553</span><span><em>Amount</em> USD 58,476.26</span></div>'''

t_type0, t_type1 = L0(4) + 0.3, L1(4) - 0.3
t_sent = L1(4) + 0.05
t_noclick = W(8, 'didn') - 0.15
t_raise = W(8, 'raise')
t_tags = W(9, 'tags'); t_thread = W(9, 'carries') - 0.2
q0 = L0(6) + 0.2; qwrite = W(6, 'writes')
racc = W(7, 'role'); rsee = W(7, 'people'); rans = L1(7) - 1.2
k0 = L0(10) + 0.3

def chat_msg(av, name, body, t0=None, app=False):
    da = f' data-t0="{t0:.2f}" data-a="msg"' if t0 is not None else ''
    tag = '<span class="app">APP</span>' if app else ''
    return f'<div class="cm"{da}>{av}<div class="cb"><div class="cn">{name}{tag}</div><div class="ct">{body}</div></div></div>'
AV_G = '<img class="cav" src="genie.png">'
AV_U = '<div class="cav cu">JR</div>'

page = f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:'Barlow Condensed';font-weight:500;src:url(BarlowCondensed-Medium.ttf)}}
@font-face{{font-family:'Barlow Condensed';font-weight:600;src:url(BarlowCondensed-SemiBold.ttf)}}
@font-face{{font-family:'Barlow Condensed';font-weight:700;src:url(BarlowCondensed-Bold.ttf)}}
:root{{--paper:#ECE8E1;--card:#F6F3EE;--ink:#141414;--tx:#2A2926;--mu:#6F6B64;--ln:#CFCAC1;--y:#F5C400;--ys:#FBE7A1;
--f:'Inter',system-ui,'Noto Color Emoji',sans-serif;--fd:'Barlow Condensed','Inter',sans-serif;--mono:'JetBrains Mono',monospace;--L:160px}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1920px;height:1080px;overflow:hidden;background:var(--paper);font-family:var(--f);color:var(--tx);-webkit-font-smoothing:antialiased}}
#stage{{position:relative;width:1920px;height:1080px;overflow:hidden;background:var(--paper)}}
.spiral{{position:absolute;right:-70px;top:-80px;width:380px;height:380px;color:#C4BFB6;z-index:0}}
.brand{{position:absolute;left:var(--L);top:64px;font-family:Georgia,'Times New Roman',serif;font-size:34px;color:var(--ink);z-index:3}}
.prog{{position:absolute;left:0;bottom:0;height:6px;background:var(--y);z-index:30}}
.scene{{position:absolute;inset:0;opacity:0;z-index:2}}
.tag{{display:inline-block;background:var(--ink);color:#fff;font:700 16px/1 var(--f);letter-spacing:.16em;text-transform:uppercase;padding:8px 11px 7px}}
.tag.y{{background:var(--ink);color:#fff}}
.h1{{font-family:var(--fd);font-weight:600;color:var(--ink);line-height:1.02;letter-spacing:-.005em}}
.mark{{background:var(--ink);color:var(--paper);padding:0 .14em;margin:0 .02em;border-radius:6px;box-decoration-break:clone}}
.rule{{width:150px;height:14px;background:var(--ink)}}
.box{{background:var(--card);border:3px solid var(--ink);box-shadow:8px 8px 0 var(--ink);border-radius:12px}}
.blk{{background:var(--ink);color:#fff;border-radius:14px;box-shadow:8px 8px 0 #9A958B;display:flex;align-items:center;justify-content:center}}
.blk svg{{width:52%;height:52%;stroke-width:1.6}}
.ic{{width:30px;height:30px;flex:none;stroke-width:1.75}}
.lbl{{font:500 26px/1.3 var(--fd);color:var(--tx);text-align:center;letter-spacing:.005em}}
.hd{{position:absolute;left:var(--L);top:150px}} .hd .h1{{font-size:92px;margin-top:24px}}
.shot{{position:absolute;left:50%;transform:translateX(-50%);width:1062px;background:#1B1D21;border:3px solid var(--ink);box-shadow:10px 10px 0 var(--ink);border-radius:14px;overflow:hidden}}
.shot .bar{{height:62px;background:#121316;display:flex;align-items:center;gap:14px;padding:0 22px;color:#F2F2F2;font:700 28px/1 var(--fd);letter-spacing:.01em}}
.shot .bar img{{width:36px;height:36px}} .shot .bar .ic{{width:26px;height:26px}} .shot .bar .tag{{margin-left:auto}}
.tag.w{{background:#F2F2F2;color:var(--ink)}}
.shot .vp{{position:relative;overflow:hidden}} .shot .vp img{{display:block;width:1062px}} .shot .crop{{overflow:hidden}}
.shot .cover{{position:absolute;left:0;right:0;background:#1B1D21}} .hot{{position:absolute}}
/* captions */
.cap{{position:absolute;left:50%;bottom:64px;transform:translateX(-50%);background:var(--ink);color:#fff;padding:14px 24px 15px;
 font:600 32px/1.2 var(--f);white-space:nowrap;opacity:0;z-index:40;letter-spacing:-.005em}}
.cap .w{{color:#86837D}} .cap .w.done{{color:#fff}} .cap .w.now{{color:#fff;box-shadow:inset 0 -4px 0 var(--y)}}
/* s1 / s8 hero: one centred group */
.hero{{position:absolute;left:0;right:0;top:0;bottom:130px;display:flex;align-items:center;justify-content:center;gap:130px}}
.hero .h1{{font-size:184px}} .hero .sub{{font:500 44px/1.25 var(--fd);color:var(--mu);margin-top:30px;letter-spacing:.005em}}
.hero .tags{{margin-top:40px;display:flex;gap:14px}}
.logo{{width:340px;height:340px;border-radius:70px;box-shadow:14px 14px 0 var(--ink);overflow:hidden;flex:none}}
.logo img{{width:100%;height:100%;display:block}}
/* s2 stats: ruled two-column like the reference's tables */
.stats{{position:absolute;left:var(--L);right:var(--L);top:430px;display:grid;grid-template-columns:1fr 1fr;gap:80px}}
.stat{{border-top:4px solid var(--ink);padding-top:30px}}
.stat .n{{font:700 230px/0.86 var(--fd);color:var(--ink);font-variant-numeric:tabular-nums}}
.stat .l{{font:600 44px/1.15 var(--fd);color:var(--ink);margin-top:22px}} .stat .s{{font:500 28px/1.3 var(--fd);color:var(--mu);margin-top:6px}}
.qs{{position:absolute;left:var(--L);right:var(--L);top:420px;display:grid;grid-template-columns:repeat(4,1fr);gap:40px}}
.qt{{display:flex;flex-direction:column;align-items:center;text-align:center}}
.qt .blk{{width:170px;height:170px}} .qt .n{{font:600 48px/1 var(--fd);color:var(--ink);margin-top:34px}}
.qt .q{{font:500 27px/1.3 var(--fd);color:var(--mu);margin-top:12px}}
.sys{{position:absolute;left:var(--L);right:var(--L);top:800px;display:flex;align-items:center;gap:22px}}
.sys .line{{flex:1;border-top:3px dashed var(--ink)}}
.sys .lk{{font:600 34px/1 var(--fd);color:var(--ink)}}
.chip{{display:inline-flex;align-items:center;gap:12px;padding:12px 22px;background:var(--card);border:3px solid var(--ink);box-shadow:6px 6px 0 var(--ink);border-radius:10px;font:600 32px/1 var(--fd);color:var(--ink)}}
.chip .ic{{width:28px;height:28px}}
/* chat cards (themed Slack DM, readable at video size) */
.chat{{position:absolute;left:50%;top:84px;width:1240px;height:820px;transform:translateX(-50%);display:flex;flex-direction:column;overflow:hidden;padding:0}}
.chh{{height:84px;flex:none;display:flex;align-items:center;gap:16px;padding:0 34px;border-bottom:3px solid var(--ink);background:#fff;border-radius:9px 9px 0 0}}
.chh img{{width:44px;height:44px;border-radius:10px}} .chh .t{{font:600 36px/1 var(--fd);color:var(--ink)}} .chh .tag{{margin-left:auto}}
.chh .ic{{width:30px;height:30px}}
.feed{{flex:1;display:flex;flex-direction:column;gap:26px;padding:34px 40px 10px;overflow:hidden}}
.intro{{display:flex;align-items:center;gap:20px;padding-bottom:24px;border-bottom:2px dashed var(--ln)}}
.intro img{{width:76px;height:76px;border-radius:16px;border:2px solid var(--ink)}}
.intro .a{{font:600 34px/1.1 var(--fd);color:var(--ink)}} .intro .b{{font:500 25px/1.3 var(--fd);color:var(--mu);margin-top:4px}}
.cm{{display:flex;gap:18px}} .cav{{width:56px;height:56px;border-radius:12px;flex:none}}
.cu{{background:#4A4843;color:#fff;font:700 22px/56px var(--f);text-align:center}}
.cn{{font:700 22px/1.2 var(--f);color:var(--ink);display:flex;align-items:center;gap:10px}}
.app{{font:700 12px/1 var(--f);color:#55524C;background:#E2DDD4;border-radius:4px;padding:4px 6px}}
.ct{{font:400 23px/1.45 var(--f);color:#1D1C1D;margin-top:6px}} .ct b{{font-weight:700}}
.bill{{margin-top:14px;padding-left:16px;border-left:3px solid var(--ln)}} .bh{{font:700 22px/1.3 var(--f);color:var(--ink)}}
.kvs{{display:flex;flex-wrap:wrap;gap:6px 22px;margin-top:4px}} .kvs em{{font-style:normal;color:var(--mu);margin-right:6px}}
.hl{{border-radius:4px;padding:1px 4px;margin:0 -4px}} .hl.on{{background:var(--ys);box-shadow:inset 0 -3px 0 var(--y)}}
.fb{{margin-left:74px;border-left:5px solid var(--y);padding:6px 0 6px 18px;font:400 23px/1.4 var(--f);color:#1D1C1D}}
.btns{{display:flex;gap:14px;margin-top:14px}}
.btn{{padding:12px 24px;border-radius:8px;font:700 21px/1 var(--f);border:2.5px solid var(--ink);background:#fff;color:var(--ink);box-shadow:4px 4px 0 var(--ink)}}
.btn.pri{{background:var(--ink);color:#fff}} .btn.y{{background:var(--y)}}
.btn.pressed{{transform:translate(4px,4px);box-shadow:none}}
.compose{{flex:none;margin:12px 40px 30px;border:2.5px solid var(--ink);border-radius:12px;padding:0 20px;height:72px;display:flex;align-items:center;gap:10px;font:400 23px/1 var(--f);color:#1D1C1D;background:#fff}}
.compose .ph{{color:#8D8A84}} .caret{{width:2px;height:30px;background:var(--ink)}}
.compose .send{{margin-left:auto;width:46px;height:42px;border-radius:8px;background:var(--ink);display:flex;align-items:center;justify-content:center}}
.compose .send svg{{width:22px;height:22px;color:var(--y)}}
.typing{{font:500 22px/1 var(--f);color:var(--mu);padding-left:74px}}
.mention{{background:#E9E4DA;border-radius:4px;padding:1px 5px;font-weight:700}} .mention.on{{background:var(--y)}}
/* escalation: channel card + thread card side by side */
.esc{{position:absolute;left:var(--L);top:200px;width:930px;height:560px;display:flex;flex-direction:column;overflow:hidden}}
.thr{{position:absolute;right:var(--L);top:200px;width:640px;height:560px;display:flex;flex-direction:column;overflow:hidden}}
.thr .ct,.thr .cn{{font-size:20px}}
.cursor{{position:absolute;width:40px;height:40px;z-index:20;opacity:0;pointer-events:none}}
.ring{{position:absolute;width:70px;height:70px;border-radius:50%;border:4px solid var(--y);opacity:0;z-index:19}}
/* s4 lanes */
.lanes{{position:absolute;left:var(--L);right:var(--L);top:120px;height:800px}}
.lane{{position:absolute;top:60px;bottom:40px;width:0;border-left:2px dashed #A9A49B}}
.lane .hdx{{position:absolute;top:-60px;left:0;transform:translateX(-50%);white-space:nowrap}}
.lane .node{{position:absolute;top:30px;left:0;transform:translateX(-50%);display:flex;flex-direction:column;align-items:center;gap:22px;width:330px}}
.lane .blk,.lane .phn{{width:132px;height:132px}}
.phn{{border:3px solid var(--ink);border-radius:20px;background:var(--card);box-shadow:8px 8px 0 var(--ink);display:flex;align-items:center;justify-content:center}}
.phn svg{{width:52%;height:52%;stroke-width:1.6}}
.arr{{position:absolute;height:0;border-top:3px solid var(--ink)}}
.arr.d{{border-top-style:dashed}}
.arr:after{{content:'';position:absolute;right:-2px;top:-9.5px;border-left:16px solid var(--ink);border-top:8px solid transparent;border-bottom:8px solid transparent}}
.arr.l:after{{right:auto;left:-2px;border-left:0;border-right:16px solid var(--ink)}}
.pillx{{position:absolute;margin-top:-16px;background:#fff;border:2.5px solid var(--ink);border-radius:999px;padding:9px 18px;font:600 22px/1 var(--f);color:var(--ink);white-space:nowrap;display:flex;gap:8px;align-items:center}}
.pillx.y{{background:var(--ink);color:#fff}} .pillx .ic{{width:22px;height:22px}}
.sqlb{{position:absolute;background:#fff;border:3px solid var(--ink);box-shadow:8px 8px 0 var(--ink);border-radius:12px;padding:22px 26px;font:500 21px/1.65 var(--mono);color:var(--ink);white-space:pre}}
.sqlb .rb{{background:var(--ink);color:#fff;margin:0 -12px;padding:0 12px;display:block}}
.note{{position:absolute;border-left:5px solid var(--y);padding:4px 0 4px 18px;font:500 28px/1.4 var(--fd);color:var(--tx)}}
.note b{{font-weight:600;color:var(--ink)}}
/* s7 */
.grid{{position:absolute;left:var(--L);right:var(--L);top:420px;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:44px}}
.kpi{{padding:34px 32px 36px;min-height:370px}} .kpi .blk{{width:84px;height:84px;border-radius:12px;box-shadow:6px 6px 0 #9A958B}}
.kpi .n{{white-space:nowrap;font:700 82px/1 var(--fd);color:var(--ink);margin-top:30px}}
.kpi .l{{white-space:nowrap;font:600 31px/1.15 var(--fd);color:var(--ink);margin-top:12px}} .kpi .s{{font:500 24px/1.3 var(--fd);color:var(--mu);margin-top:10px}}
{FONT_CSS}</style></head><body><div id="stage">
{spiral()}
<div class="prog" id="prog"></div>

<section class="scene" id="s1" data-s0="{SC[1][0]}" data-s1="{SC[1][1]}">
 <div class="brand">UnifyApps</div>
 <div class="hero">
  <div>
   <div class="rule" data-t0="0.15" data-a="wipe"></div>
   <div class="h1" style="margin-top:44px" data-t0="0.3" data-a="up">Meet <span class="mark">P2P Genie</span></div>
   <div class="sub" data-t0="{W(1,'Now'):.2f}" data-a="up">Tekion's AP Helpdesk, answering in Slack</div>
   <div class="tags" data-t0="{W(1,'live'):.2f}" data-a="up"><span class="tag y">Live in PROD</span><span class="tag">Tekion Finance</span></div>
  </div>
  <div class="logo" data-t0="0.5" data-a="pop"><img src="genie.png"></div>
 </div>
</section>

<section class="scene" id="s2" data-s0="{SC[2][0]}" data-s1="{SC[2][1]}">
 <div class="hd" data-t0="-1" data-t1="{L1(2)+0.25:.2f}" data-a="fade"><span class="tag" data-t0="{L0(2)-0.3:.2f}" data-a="up">The problem</span>
  <div class="h1" data-t0="{L0(2)-0.2:.2f}" data-a="up">Tickets pile up <span class="mark">every day</span></div></div>
 <div class="stats" data-t0="-1" data-t1="{L1(2)+0.25:.2f}" data-a="fade">
  <div class="stat" data-t0="{W(2,'around')-0.3:.2f}" data-a="up"><div class="n" data-count="23" data-c0="{W(2,'around'):.2f}" data-c1="{W(2,'tickets.'):.2f}">0</div><div class="l">new AP tickets a day</div><div class="s">Average over the last 3 months</div></div>
  <div class="stat" data-t0="{W(2,'roughly')-0.3:.2f}" data-a="up"><div class="n" data-count="500" data-pre="~" data-c0="{W(2,'roughly'):.2f}" data-c1="{W(2,'month.',True):.2f}">~0</div><div class="l">tickets a month</div><div class="s">Working days only</div></div>
 </div>
 <div class="hd"><span class="tag" data-t0="{L0(3)-0.2:.2f}" data-a="up">The problem</span>
  <div class="h1" data-t0="{L0(3)-0.1:.2f}" data-a="up">Most are <span class="mark">routine</span> questions</div></div>
 <div class="qs">
  <div class="qt" data-t0="{W(3,'invoices'):.2f}" data-a="up"><div class="blk">{icon('file-text')}</div><div class="n">Invoices</div><div class="q">“Is my invoice paid?”</div></div>
  <div class="qt" data-t0="{W(3,'POs'):.2f}" data-a="up"><div class="blk">{icon('package')}</div><div class="n">POs</div><div class="q">“How much is left on my PO?”</div></div>
  <div class="qt" data-t0="{W(3,'payments'):.2f}" data-a="up"><div class="blk">{icon('credit-card')}</div><div class="n">Payments</div><div class="q">“When was the vendor paid?”</div></div>
  <div class="qt" data-t0="{W(3,'approvals'):.2f}" data-a="up"><div class="blk">{icon('badge-check')}</div><div class="n">Approvals</div><div class="q">“Whose approval is it on?”</div></div>
 </div>
 <div class="sys">
  <span class="lk" data-t0="{W(3,'manual')-0.2:.2f}" data-a="up">Each one is a manual lookup</span><span class="line" data-t0="{W(3,'manual'):.2f}" data-a="wipe"></span>
  <span class="chip" data-t0="{W(3,'NetSuite'):.2f}" data-a="pop">{icon('database')}NetSuite</span>
  <span class="chip" data-t0="{W(3,'Zip'):.2f}" data-a="pop">{icon('layers')}Zip</span>
  <span class="chip" data-t0="{W(3,'Confluence'):.2f}" data-a="pop">{icon('book-open')}Confluence</span>
 </div>
</section>

<section class="scene" id="s3" data-s0="{SC[3][0]}" data-s1="{SC[3][1]}">
 <div class="shot" style="top:46px" data-t0="{SC[3][0]:.2f}" data-a="win" data-g0="{W(5,'seconds')-0.5:.2f}" data-gtop0="330" data-gtop1="46">
  <div class="bar"><img src="genie.png"><span>P2P Genie</span><span class="tag w">Slack &middot; Direct message</span></div>
  <div class="vp" style="height:806px" data-g0="{W(5,'seconds')-0.5:.2f}" data-gh0="210" data-gh1="806"><div class="scr" data-y0="{W(5,'returns'):.2f}" data-y1="{L1(5)+0.2:.2f}" data-dy="310">
   <img src="shot_twilio.png">
   <div class="cover" style="top:0;height:150px" data-t0="{W(4,'ask')-0.2:.2f}" data-a="out"></div>
   <div class="cover" style="top:150px;bottom:0" data-t0="{W(5,'seconds')-0.25:.2f}" data-d="1.6" data-a="reveal"></div>
  </div></div>
 </div>
</section>

<section class="scene" id="s4" data-s0="{SC[4][0]}" data-s1="{SC[4][1]}">
 <div class="lanes">
  <div class="lane" style="left:5%"><div class="hdx"><span class="tag">Employee</span></div><div class="node"><div class="phn">{icon('user')}</div><div class="lbl">Asks in plain English,<br>in Slack</div></div></div>
  <div class="lane" style="left:35%"><div class="hdx"><span class="tag">P2P Genie</span></div><div class="node"><div class="blk">{icon('bot')}</div><div class="lbl">Writes a fresh query<br>for every question</div></div></div>
  <div class="lane" style="left:65%"><div class="hdx"><span class="tag">Access control</span></div><div class="node"><div class="blk">{icon('shield-check')}</div><div class="lbl">Adds the signed-in<br>user’s access scope</div></div></div>
  <div class="lane" style="left:95%"><div class="hdx"><span class="tag">NetSuite · Zip</span></div><div class="node"><div class="blk">{icon('database')}</div><div class="lbl">Returns only<br>permitted rows</div></div></div>
  <div class="arr" style="left:5%;width:30%;top:400px" data-t0="{q0:.2f}" data-a="wipe"></div>
  <div class="pillx" data-base="translate(-50%,-100%) " style="left:20%;top:400px" data-t0="{q0+0.3:.2f}" data-a="pop">{icon('message-square')}“Latest Twilio invoices”</div>
  <div class="sqlb" style="left:22%;top:450px" data-t0="{qwrite:.2f}" data-a="up"><span data-type="SELECT tranid, total, status, duedate" data-t0="{qwrite+0.1:.2f}" data-t1="{qwrite+1.0:.2f}"></span>
<span data-type="FROM   vendorbill" data-t0="{qwrite+1.0:.2f}" data-t1="{qwrite+1.4:.2f}"></span>
<span data-type="WHERE  vendor LIKE '%TWILIO%'" data-t0="{qwrite+1.4:.2f}" data-t1="{qwrite+2.0:.2f}"></span>
<span class="rb" data-t0="{racc:.2f}" data-a="rb">  AND  /* your access scope */</span></div>
  <div class="arr" style="left:35%;width:30%;top:400px" data-t0="{racc-0.4:.2f}" data-a="wipe"></div>
  <div class="pillx y" data-base="translate(-50%,-100%) " style="left:50%;top:400px" data-t0="{racc-0.1:.2f}" data-a="pop">{icon('lock')}Applied before it runs</div>
  <div class="arr" style="left:65%;width:30%;top:400px" data-t0="{rsee-0.3:.2f}" data-a="wipe"></div>
  <div class="note" style="left:67%;top:450px;width:460px" data-t0="{rsee:.2f}" data-a="up"><b>Admins</b> see everything<br><b>Managers</b> see their reporting line<br><b>Everyone else</b> sees their own records</div>
  <div class="arr d l" style="left:5%;width:90%;top:700px" data-t0="{rans:.2f}" data-a="wipe"></div>
  <div class="pillx" data-base="translate(-50%,-100%) " style="left:50%;top:700px" data-t0="{rans+0.4:.2f}" data-a="pop">{icon('check')}Answer in seconds, in the same chat</div>
 </div>
</section>

<section class="scene" id="s5" data-s0="{SC[5][0]}" data-s1="{SC[5][1]}">
 <div class="shot" style="top:150px">
  <div class="bar"><img src="genie.png"><span>P2P Genie</span><span class="tag w">Slack &middot; Direct message</span></div>
  <div class="vp" style="height:560px">
   <div class="crop" style="height:171px"><img src="shot_twilio.png" style="margin-top:-945px"></div>
   <div class="hot" id="noBtn" style="left:248px;top:86px;width:100px;height:49px"></div>
   <div style="position:relative" data-t0="{t_noclick+0.5:.2f}" data-a="msg"><img src="shot_buttons.png">
    <div class="hot" id="raiseBtn" style="left:440px;top:65px;width:261px;height:49px"></div></div>
   <div style="position:relative" data-t0="{t_raise+0.7:.2f}" data-a="msg"><img src="shot_confirm.png"></div>
  </div>
 </div>
 <svg class="cursor" id="cur" viewBox="0 0 24 24"><path d="M4 2l16 9-7 2-3 7z" fill="#141414" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/></svg>
 <div class="ring" id="ring"></div>
</section>

<section class="scene" id="s6" data-s0="{SC[6][0]}" data-s1="{SC[6][1]}">
 <div class="shot" style="top:46px;left:auto;right:140px;transform:none">
  <div class="bar">{icon('lock')}<span>p2p-ap-team-feedback</span><span class="tag w">AP channel</span></div>
  <div class="vp" style="height:806px"><div class="scr" data-y0="{t_thread:.2f}" data-y1="{t_thread+1.4:.2f}" data-dy="190"><img src="shot_esc.png"></div></div>
 </div>
 <div class="note" style="left:140px;top:250px;width:420px" data-t0="{t_tags:.2f}" data-a="up"><b>Tags the AP team</b><br>right in their channel</div>
 <div class="note" style="left:140px;top:520px;width:420px" data-t0="{t_thread:.2f}" data-a="up"><b>Full conversation</b><br>in the thread, nothing to re-ask</div>
</section>

<section class="scene" id="s7" data-s0="{SC[7][0]}" data-s1="{SC[7][1]}">
 <div class="hd"><span class="tag" data-t0="{L0(10)-0.4:.2f}" data-a="up">The impact</span>
  <div class="h1" data-t0="{L0(10)-0.3:.2f}" data-a="up">Self-service for <span class="mark">P2P questions</span></div></div>
 <div class="grid">
  <div class="box kpi" data-t0="{k0:.2f}" data-a="up"><div class="blk">{icon('users')}</div><div class="n">180+</div><div class="l">Approvers &amp; PO owners</div><div class="s">can self-serve in Slack</div></div>
  <div class="box kpi" data-t0="{k0+0.3:.2f}" data-a="up"><div class="blk">{icon('message-square')}</div><div class="n">~500</div><div class="l">Tickets a month</div><div class="s">routine ones go to Genie</div></div>
  <div class="box kpi" data-t0="{k0+0.6:.2f}" data-a="up"><div class="blk">{icon('timer')}</div><div class="n">Seconds</div><div class="l">To an answer</div><div class="s">instead of a ticket and a wait</div></div>
  <div class="box kpi" data-t0="{k0+0.9:.2f}" data-a="up"><div class="blk">{icon('clock')}</div><div class="n">Time back</div><div class="l">For the AP team</div><div class="s">fewer manual lookups</div></div>
 </div>
</section>

<section class="scene" id="s8" data-s0="{SC[8][0]}" data-s1="{SC[8][1]}">
 <div class="brand">UnifyApps</div>
 <div class="hero">
  <div>
   <div class="rule" data-t0="{SC[8][0]+0.1:.2f}" data-a="wipe"></div>
   <div class="h1" style="margin-top:44px;font-size:170px" data-t0="{SC[8][0]+0.25:.2f}" data-a="up">Ask <span class="mark">P2P Genie</span><br>first.</div>
   <div class="sub" data-t0="{W(11,'Ask'):.2f}" data-a="up">Live in Slack for Tekion Finance</div>
  </div>
  <div class="logo" data-t0="{SC[8][0]+0.4:.2f}" data-a="pop"><img src="genie.png"></div>
 </div>
</section>

{caps()}
</div>
<script>
const E=x=>1-Math.pow(1-x,3), C=x=>Math.max(0,Math.min(1,x));
const CUR=[[{SC[5][0]:.2f},1500,900],[{t_noclick-1.2:.2f},1500,900],[{t_noclick-0.05:.2f},{{el:'noBtn'}}],[{t_raise-1.1:.2f},{{el:'noBtn'}}],[{t_raise-0.05:.2f},{{el:'raiseBtn'}}],[{SC[5][1]:.2f},{{el:'raiseBtn'}}]];
const CLICKS=[{t_noclick:.2f},{t_raise:.2f}];
const SPIRAL_OFF=[[{SC[3][0]:.2f},{SC[6][1]:.2f}]];
function pos(id){{const r=document.getElementById(id).getBoundingClientRect();return [r.left+r.width*0.5,r.top+r.height*0.6];}}
window.seek=function(t){{
 document.getElementById('prog').style.width=(1920*t/{DUR})+'px';
 const sp=document.querySelector('.spiral'); let so=1; SPIRAL_OFF.forEach(([a,b])=>{{so=Math.min(so,1-C((t-a)/0.5)*C((b-t)/0.5));}}); sp.style.opacity=0.8*so; sp.style.transform=`rotate(${{t*4}}deg)`;
 document.querySelectorAll('.scene').forEach(s=>{{const a=+s.dataset.s0,b=+s.dataset.s1;let o=C((t-a)/0.45)*C((b-t)/0.45);if(a===0)o=C((b-t)/0.45);if(b>={DUR})o=C((t-a)/0.45);s.style.opacity=o;s.style.display=o>0?'block':'none';}});
 document.querySelectorAll('[data-a]').forEach(el=>{{
  const t0=el.dataset.t0!==undefined?+el.dataset.t0:-1e9, t1=el.dataset.t1!==undefined?+el.dataset.t1:1e9, a=el.dataset.a;
  if(a==='none'){{el.style.display=t<t1?'':'none';return;}}
  const pin=E(C((t-t0)/(el.dataset.d?+el.dataset.d:(a==='cap'?0.06:0.55)))), pout=C((t1-t)/(a==='cap'?0.05:0.3)); const o=Math.min(pin,pout);
  let tr='';
  if(a==='up')tr=`translateY(${{(1-pin)*26}}px)`; if(a==='pop')tr=`scale(${{0.9+0.1*pin}})`;
  if(a==='cap')tr=`translateX(-50%)`; if(a==='win')tr=`translateX(-50%) translateY(${{(1-pin)*40}}px)`;
  if(a==='slide')tr=`translateX(${{(1-pin)*700}}px)`;
  if(a==='wipe'){{el.style.clipPath=`inset(-20px ${{(1-pin)*100}}% -20px 0)`;el.style.opacity=pout;return;}}
  if(a==='rb'){{el.style.opacity=pin;return;}}
  if(a==='out'){{el.style.opacity=1-pin;return;}}
  if(a==='reveal'){{el.style.clipPath=`inset(${{pin*100}}% 0 0 0)`;return;}}
  if(a==='msg'){{el.style.display=(t<t0||t>t1)?'none':'';tr=`translateY(${{(1-pin)*14}}px)`;}}
  if(a==='fade'&&el.classList.contains('typing'))el.style.display=(t<t0||t>t1)?'none':'';
  el.style.opacity=o; el.style.transform=(el.dataset.base||'')+tr;
 }});
 document.querySelectorAll('[data-type]').forEach(el=>{{const s=el.dataset.type,t0=+el.dataset.t0,t1=+el.dataset.t1;const n=Math.round(s.length*C((t-t0)/(t1-t0)));
  el.textContent=s.slice(0,n); if(el.dataset.clear&&t>=+el.dataset.clear)el.textContent='';}});
 document.querySelectorAll('[data-count]').forEach(el=>{{const v=+el.dataset.count,p=E(C((t-+el.dataset.c0)/(+el.dataset.c1-+el.dataset.c0)));el.textContent=(el.dataset.pre||'')+Math.round(v*p).toLocaleString();}});
 document.querySelectorAll('[data-g0]').forEach(el=>{{const p=E(C((t-+el.dataset.g0)/0.7));if(el.dataset.gtop0)el.style.top=(+el.dataset.gtop0+(+el.dataset.gtop1-+el.dataset.gtop0)*p)+'px';if(el.dataset.gh0)el.style.height=(+el.dataset.gh0+(+el.dataset.gh1-+el.dataset.gh0)*p)+'px';}});
 document.querySelectorAll('[data-dy]').forEach(el=>{{const p=E(C((t-+el.dataset.y0)/(+el.dataset.y1-+el.dataset.y0)));el.style.transform=`translateY(${{-p*+el.dataset.dy}}px)`;}});
 document.querySelectorAll('[data-w0]').forEach(el=>{{const a=+el.dataset.w0,b=+el.dataset.w1;el.classList.toggle('now',t>=a&&t<b);el.classList.toggle('done',t>=b);}});
 document.querySelectorAll('[data-h0]').forEach(el=>el.classList.toggle('on',t>=+el.dataset.h0&&t<=+el.dataset.h1));
 document.querySelectorAll('[data-p0]').forEach(el=>el.classList.toggle('pressed',t>=+el.dataset.p0&&t<=+el.dataset.p1));
 const cur=document.getElementById('cur'),ring=document.getElementById('ring');
 if(t>={SC[5][0]:.2f}&&t<={SC[5][1]:.2f}){{let k=0;while(k<CUR.length-2&&t>CUR[k+1][0])k++;const A=CUR[k],B=CUR[k+1];
  const pa=A[1].el?pos(A[1].el):[A[1],A[2]], pb=B[1].el?pos(B[1].el):[B[1],B[2]]; const p=E(C((t-A[0])/Math.max(0.01,B[0]-A[0])));
  const x=pa[0]+(pb[0]-pa[0])*p,y=pa[1]+(pb[1]-pa[1])*p; cur.style.left=(x-4)+'px';cur.style.top=(y-2)+'px';cur.style.opacity=C((t-{SC[5][0]+0.5:.2f})/0.4);
  const cl=CLICKS.find(c=>t>=c&&t<c+0.5); if(cl!==undefined){{const q=(t-cl)/0.5;ring.style.opacity=1-q;ring.style.left=(x-35)+'px';ring.style.top=(y-35)+'px';ring.style.transform=`scale(${{0.4+q}})`;}}else ring.style.opacity=0;}}
 else{{cur.style.opacity=0;ring.style.opacity=0;}}
}};
window.DUR={DUR};
</script></body></html>'''
open(f'{D}/{OUT}', 'w').write(page)
json.dump({'starts': starts, 'dur': DUR, 'scenes': SC}, open(f'{D}/{OUT}.timing.json', 'w'))
print('ok', OUT, 'DUR', DUR)
