from xml.sax.saxutils import quoteattr

F = "fontFamily=Arial;"
EVENT = "ellipse;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;fontSize=12;" + F
STEP = "rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;fontSize=12;" + F
AGENT = "rounded=1;whiteSpace=wrap;html=1;fillColor=#ffe6cc;strokeColor=#d79b00;fontSize=12;" + F
DEC = "rhombus;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;fontSize=12;" + F
END = "ellipse;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;fontColor=#333333;fontSize=12;" + F
TAG = "rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;fontSize=10;align=left;spacingLeft=4;" + F
SLACK = "rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;fontSize=12;" + F
REF = "rounded=1;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#9673a6;dashed=1;fontSize=11;fontColor=#5e3a7a;" + F
BAND = "rounded=0;whiteSpace=wrap;html=1;strokeColor=none;fontSize=12;align=left;verticalAlign=top;spacingLeft=10;spacingTop=6;" + F
BANDL = "text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;fontSize=16;fontStyle=1;" + F
NOTE = "text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;fontSize=11;" + F
TITLE = "text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;fontSize=20;fontStyle=1;" + F
BOX = "rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#999999;dashed=1;fontSize=11;align=left;verticalAlign=top;spacingLeft=6;fontColor=#555555;" + F

EDGE = "edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;fontSize=11;endArrow=block;endFill=1;" + F
TEDGE = EDGE + "dashed=1;strokeColor=#9673a6;endArrow=none;"


class Page:
    def __init__(self, name):
        self.name, self.cells, self.i = name, [], 1

    def nid(self):
        self.i += 1
        return f"c{self.i}"

    def node(self, label, x, y, w, h, style):
        id = self.nid()
        self.cells.append(f'<mxCell id="{id}" value={quoteattr(label)} style="{style}" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return id

    def edge(self, s, t, label="", style=EDGE, points=None, exit=None, entry=None, offset=None):
        id = self.nid()
        st = style
        if exit:
            st += f"exitX={exit[0]};exitY={exit[1]};exitDx=0;exitDy=0;"
        if entry:
            st += f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;"
        geo = '<mxGeometry relative="1" as="geometry">'
        if points:
            geo += '<Array as="points">' + "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points) + "</Array>"
        if offset:
            geo += f'<mxPoint x="{offset[0]}" y="{offset[1]}" as="offset"/>'
        geo += "</mxGeometry>"
        self.cells.append(f'<mxCell id="{id}" value={quoteattr(label)} style="{st}" edge="1" parent="1" source="{s}" target="{t}">{geo}</mxCell>')
        return id

    def tag(self, target, label, x, y, w=200, h=36):
        t = self.node("Writes: " + label, x, y, w, h, TAG)
        self.edge(target, t, style=TEDGE)
        return t

    def xml(self):
        return (f'<diagram name={quoteattr(self.name)} id={quoteattr(self.name.replace(" ", "_"))}>'
                f'<mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" '
                f'pageScale="1" pageWidth="1920" pageHeight="1600" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                + "".join(self.cells) + "</root></mxGraphModel></diagram>")



pages = []

# =====================================================================
# PAGE 1: MAIN FLOW (code only, no AI)
# =====================================================================
p = Page("1 Main flow")
pages.append(p)
p.node("Sentinel: what happens when an automation fails on the Finance platform", 40, 20, 1300, 34, TITLE)
p.node("Read top to bottom. Each band is one question. Diamonds are the checks, blue boxes are what Sentinel does, "
       "purple tags say which record gets written, grey ovals are where this flow stops. "
       "<b>This page is code only, no AI.</b> AI is used only when someone clicks Debug or tags @Sentinel (page 2).",
       40, 58, 1400, 40, NOTE)

bands = [
    ("1", "Real or noise?", 120, 620, "#f4f7fb"),
    ("2", "New or known?", 760, 560, "#f6f9f4"),
    ("3", "Who owns it?", 1340, 220, "#fbf7f1"),
    ("4", "How bad?", 1580, 260, "#f8f3f8"),
    ("5", "Post in Slack", 1860, 420, "#fbf4f4"),
]
for n, lab, y, h, col in bands:
    p.node("", 40, y, 1680, h, BAND + f"fillColor={col};")
    p.node(f"{n}. {lab}", 60, y + 14, 190, 60, BANDL)

SX, SW = 470, 320
BX, BW = 900, 340
TX = 1300
EX = 1540

y = 150
st = p.node("Every 5 minutes: read the runs that FAILED<br>in the last 10 minutes (platform analytics)", SX + 10, y, 300, 60, EVENT)
s1 = p.node("Store each run as a <b>Failed Run</b> record<br>(one per run, with the failing node and error)", SX, y + 95, SW, 60, STEP)
p.tag(s1, "sentinel_failed_run", TX, y + 107)
d1 = p.node("Test run from the builder?", SX + 40, y + 190, 240, 80, DEC)
e1 = p.node("Noise. Never reaches analytics,<br>so it is never seen.", EX, y + 205, 220, 50, END)
d2 = p.node("Already stored this run?", SX + 40, y + 300, 240, 80, DEC)
e2 = p.node("Skip the duplicate.", EX, y + 315, 220, 50, END)
d3 = p.node("Parent automation failed because<br>a child automation failed?", SX, y + 410, 320, 90, DEC)
b3 = p.node("Attach it to the <b>child's Issue</b>.<br>Counted there, not raised as a second problem.", BX, y + 425, BW, 60, STEP)
p.tag(b3, "sentinel_issue (count)", TX, y + 437)
d4 = p.node("Many automations failing<br>at the same time?", SX, y + 530, 320, 90, DEC)
b4 = p.node("Marked as a <b>storm</b> (logged).<br>Each automation still gets its own Issue.", BX, y + 545, BW, 60, STEP)
e4 = p.node("One combined URGENT post:<br>not built yet", EX, y + 560, 220, 50, END)

p.edge(st, s1); p.edge(s1, d1)
p.edge(d1, e1, "yes"); p.edge(d1, d2, "no")
p.edge(d2, e2, "yes"); p.edge(d2, d3, "no")
p.edge(d3, b3, "yes"); p.edge(d3, d4, "no")
p.edge(d4, b4, "yes")
p.edge(b4, e4, exit=(1, 0.5), entry=(0, 0.5))

y = 790
s2 = p.node("Build the <b>fingerprint</b> of the failure:<br>automation + failing node + error type + cleaned error text", SX, y, SW, 60, STEP)
d5 = p.node("Is there already an <b>Issue</b> with this fingerprint?", SX, y + 95, 320, 90, DEC)
b5 = p.node("<b>NEW problem.</b> Create an Issue<br>(count = 1, first seen = now)", BX, y + 110, BW, 60, STEP)
p.tag(b5, "sentinel_issue", TX, y + 140)
s6 = p.node("<b>Seen before.</b> Attach the run to the Issue.<br>count + 1, failures since last answer + 1", SX, y + 220, SW, 60, STEP)
p.tag(s6, "sentinel_issue (counts)", TX - 10, y + 232)
d6 = p.node("What state is the Issue in?", SX + 40, y + 315, 240, 80, DEC)
b6a = p.node("<b>Marked fixed earlier, now back.</b><br>Reopen it: new 🚨 post \"Back after being fixed\".", BX, y + 250, BW, 50, STEP)
p.tag(b6a, "state = reopened", TX + 230, y + 257, 180)
b6b = p.node("<b>Silenced by a person</b> (Expected, or Tracked / being fixed until a date).<br>"
             "No post. Expected: every 5th new failure adds one thread note with the count. "
             "Date passed and still failing: back to triage with a new ⚠️ post.", BX, y + 325, BW, 95, STEP)
p.tag(b6b, "sentinel_slack_post (thread note)", TX + 60, y + 352, 230)
e6 = p.node("Silent. Nobody is pinged.", BX + 40, y + 450, 240, 50, END)
r6 = p.node("Silencing comes from people answering in Slack: see <b>page 2</b>. "
            "Date follow-ups are on <b>page 3</b>.", BX + 380, y + 450, 330, 50, REF)

p.edge(d4, s2, "no")
p.edge(b3, s2, "then", exit=(0, 0.8), entry=(0.8, 0), points=[(870, 623), (870, 775), (726, 775)], offset=(14, -60))
p.edge(b4, s2, "then", exit=(0.5, 1), entry=(0.9, 0), points=[(1070, 770), (758, 770)])
p.edge(s2, d5)
p.edge(d5, b5, "no")
p.edge(d5, s6, "yes")
p.edge(s6, d6)
p.edge(d6, b6a, "fixed", exit=(1, 0.5), entry=(0, 0.5), points=[(860, y + 355), (860, y + 275)], offset=(0, -40))
p.edge(d6, b6b, "silenced", exit=(1, 0.5), entry=(0, 0.5), offset=(0, 12))
p.edge(b6b, e6)

y = 1370
d7 = p.node("Does the <b>registry</b> name an owner<br>for this automation?", SX, y + 20, 320, 90, DEC)
b7 = p.node("Alert says <i>no owner recorded</i> and tags @tekion-product.<br>Anyone can fix it: <b>@Sentinel owner is @name</b> (page 2).", BX, y + 35, BW, 70, STEP)
p.tag(b7, "sentinel_workflow_registry", TX, y + 52)
p.edge(b5, d7, "", exit=(1, 0.1), entry=(0.5, 0), points=[(1640, 906), (1640, 1330), (630, 1330)])
p.edge(d7, b7, "no")

y = 1610
s8 = p.node("<b>Severity</b> = error type (platform vs app) × how often it failed.<br>"
            "Back after a fix, or escalated: one step higher.", SX - 40, y + 20, SW + 80, 70, STEP)
p.tag(s8, "sentinel_issue (severity)", TX, y + 42)
d8 = p.node("5 failures since the last answer<br>and still open?", SX, y + 130, 320, 100, DEC)
p.edge(d7, s8, "yes")
p.edge(b7, s8, "", exit=(0.5, 1), entry=(0.5, 0), points=[(1070, 1560), (630, 1560)])
p.edge(d6, s8, "open", exit=(0, 0.5), entry=(0, 0.5), points=[(300, 1145), (300, y + 55)], offset=(-25, -200))
p.edge(b6a, s8, "", exit=(0.95, 1), entry=(0.95, 0), points=[(1250, 1615), (810, 1615)])
p.edge(s8, d8)

y = 1890
d9 = p.node("Is this a new Issue?", SX + 40, y + 20, 240, 80, DEC)
a1 = p.node("<b>New thread</b> in #sentinel-finance: automation, failing node, error, owner, run link.<br>"
            "<b>Want to close or track this alert?</b> Expected · Tracked / being fixed · Fixed<br>"
            "<b>Need next actions?</b> 🔍 Debug · Not sure", SX - 60, y + 140, SW + 120, 100, STEP)
p.tag(a1, "sentinel_slack_post, sentinel_issue (triaging)", 110, y + 165, 280, 50)
e9a = p.node("Waiting for an answer<br>(page 2)", SX + 10, y + 320, 260, 60, END)
a2 = p.node("Reply inside the existing thread:<br>seen again, count, latest run link.", BX, y + 140, BW, 60, STEP)
p.tag(a2, "sentinel_slack_post", TX + 20, y + 152, 150)
e9b = p.node("Posted. The thread stays the record.", BX + 50, y + 320, 240, 50, END)
a3 = p.node("<b>ESCALATE.</b> New top-level ⚠️ post \"still failing, no answer\" with the history, tags the product team.", BX, y + 20, BW, 70, STEP)
p.tag(a3, "sentinel_slack_post, state = escalated", BX + 40, y + 100, 260)
e9c = p.node("Escalated. Waits for an answer (page 2).", EX - 120, y + 20, 280, 70, END)
p.edge(d8, d9, "no")
p.edge(d8, a3, "yes", exit=(1, 0.5), entry=(0, 0.5))
p.edge(d9, a1, "yes")
p.edge(d9, a2, "no", exit=(1, 0.5), entry=(0, 0.5))
p.edge(a1, e9a); p.edge(a2, e9b); p.edge(a3, e9c)

# =====================================================================
# PAGE 2: people answer
# =====================================================================
p = Page("2 People answer")
pages.append(p)
p.node("Page 2: someone answers in the alert thread", 40, 20, 1000, 34, TITLE)
p.node("This is where Sentinel learns. Every answer becomes a record, so the next time the same failure happens, "
       "page 1 (band 2) already knows what to do. Orange boxes are where AI is used.", 40, 58, 1200, 40, NOTE)
X = 100
ev = p.node("Someone clicks a button on the alert,<br>or tags @Sentinel in its thread", X, 130, 320, 60, EVENT)
s1 = p.node("Find the Issue this thread belongs to<br>(thread → Slack Post → Issue). Not ours: ignore.", X, 230, 320, 60, STEP)
s2 = p.node("Button: exact, no AI.<br><b>@Sentinel</b> message: the <b>Sentry agent</b> reads it and echoes back what it recorded.", X, 330, 320, 70, AGENT)
d = p.node("What did they say?", X + 60, 440, 200, 80, DEC)
p.edge(ev, s1); p.edge(s1, s2); p.edge(s2, d)
outs = [
    ("Expected", "Normal / by design. Store the reason; Issue goes silent. Every 5 more failures: one thread note with the count. \"not expected\" undoes it.", "sentinel_known_issue, sentinel_issue", STEP),
    ("Tracked / being fixed", "Already tracked or someone is fixing it. Optional fix date (3 days if none) and Atlas link. Silent until the date; then a follow-up asks \"is it fixed?\" (page 3).", "sentinel_known_issue, sentinel_issue", STEP),
    ("Fixed", "Issue resolved. Sentinel asks for the root cause and fix if the thread lacks them. Same failure again: reopened (page 1).", "sentinel_issue, sentinel_debug_knowledge", STEP),
    ("🔍 Debug", "The <b>Diagnoser agent</b> (read-only) checks the run, the automation and past knowledge (1–3 min). Posts root cause, evidence, next step; tags the owner. If devs are needed it names the dev group.", "sentinel_issue, sentinel_debug_knowledge", AGENT),
    ("@Sentinel draft for &lt;group&gt; cc @…", "Builds the #tekion-delivery message in the thread with Post / Cancel. A person must approve. Today Post is in testing: it records the approval and sends nothing.", "sentinel_issue (delivery draft)", AGENT),
    ("Approve / Reject knowledge", "On a diagnosis or a captured root cause. Approved entries help the next Debug of this automation. No answer in 1 hour: auto-approved.", "sentinel_debug_knowledge", STEP),
    ("@Sentinel owner is @name", "Record the owner for this automation; future alerts tag them.", "sentinel_workflow_registry", AGENT),
    ("Not sure", "Tags @tekion-product: \"can someone else answer? else click Debug\". Issue stays as it is.", "sentinel_decision_log", STEP),
]
for k, (lab, act, w, sty) in enumerate(outs):
    yy = 560 + k * 95
    a = p.node(f"<b>{lab}</b>: {act}", 560, yy, 560, 72, sty)
    p.tag(a, w, 1170, yy + 16, 260)
    p.edge(d, a, "", exit=(1, 0.5), entry=(0, 0.5), points=[(480, 480), (480, yy + 36)])
fin = p.node("Always: log who decided what and why · reset 'failures since last answer' to 0 · reaction on the alert · confirm in one line", 100, 1360, 1020, 50, STEP)
p.tag(fin, "sentinel_decision_log, sentinel_issue", 1170, 1367, 260)
p.edge(d, fin, "", exit=(0.5, 1), entry=(0.15, 0), points=[(260, 1330)])
done = p.node("Done", 220, 1450, 120, 44, END)
p.edge(fin, done, "", exit=(0.15, 1), entry=(0.5, 0))
p.node("<b>Nothing is ever posted to #tekion-delivery without a person approving the draft.</b>", 100, 1520, 1000, 30, NOTE)

# =====================================================================
# PAGE 3: follow-ups + what runs in the background
# =====================================================================
p = Page("3 Follow-ups and background")
pages.append(p)
p.node("Page 3: follow-ups, and what runs in the background", 40, 20, 1000, 34, TITLE)
p.node("The sweeper runs every 10 minutes over the records. It is what stops things being forgotten. "
       "It never reads Slack; it reads the records.", 40, 58, 1100, 40, NOTE)
ev = p.node("Every 10 minutes", 200, 120, 160, 44, EVENT)
checks = [
    ("Knowledge entry waiting for review for more than 1 hour?", "Auto-approve it, so the next Debug can use it.", "sentinel_debug_knowledge"),
    ("\"Tracked / being fixed\" date has passed?", "Ask in the thread: \"the date has passed, N failures since. Is it fixed?\" Buttons: Fixed · Need more time (+3 days). At most once a day, 3 times; the 3rd tags @tekion-product.", "sentinel_slack_post, sentinel_issue"),
]
prev = ev
for k, (q, act, w) in enumerate(checks):
    yy = 200 + k * 160
    dd = p.node(q, 160, yy, 240, 100, DEC)
    aa = p.node(act, 460, yy + 10, 420, 80, STEP)
    p.tag(aa, w, 920, yy + 32, 220)
    p.edge(prev, dd, "" if k == 0 else "no")
    p.edge(dd, aa, "yes")
    prev = dd
e = p.node("Done until the next run", 190, 200 + len(checks) * 160, 180, 44, END)
p.edge(prev, e, "no")
p.node("Still failing after the date? Page 1 raises it again with a new ⚠️ post.", 460, 530, 420, 40, REF)

p.node("<b>Not built yet</b> (proposed)<br>• Remind when a question in a thread gets no answer<br>• Close an Issue quietly after N days with no failures<br>"
       "• Alert on runs stuck in progress (needs a time limit per automation)<br>• One combined URGENT post for a storm<br>• Post approved drafts to #tekion-delivery",
       160, 640, 720, 130, BOX)

p.node("Background automations (code only, no AI)", 1220, 120, 600, 24, BANDL.replace("fontSize=16", "fontSize=13"))
bg = [
    ("Failed-run reader, every 5 min", "Reads failed runs from platform analytics and stores one record per run (page 1, band 1).", "sentinel_failed_run"),
    ("Grouper, every 2 min", "Fingerprints, groups, counts, checks silencing and escalation. Posts nothing; it marks what needs a post.", "sentinel_issue"),
    ("Poster, every 2 min", "The only writer of alerts to Slack. One thread per Issue, never one post per run. Stores the thread id so replies match back.", "sentinel_slack_post"),
    ("Registry sync", "Keeps the list of automations and their names up to date. Owners set by people are never overwritten.", "sentinel_workflow_registry"),
]
for k, (t, body, w) in enumerate(bg):
    yy = 160 + k * 150
    b = p.node(f"<b>{t}</b><br>{body}", 1220, yy, 460, 100, REF)
    p.tag(b, w, 1700, yy + 32, 200)

xml = '<?xml version="1.0" encoding="UTF-8"?>\n<mxfile host="app.diagrams.net" type="device">' + "".join(pg.xml() for pg in pages) + "</mxfile>"
out = "Sentinel_Flow.drawio"
open(out, "w").write(xml)
print(out, len(xml))
