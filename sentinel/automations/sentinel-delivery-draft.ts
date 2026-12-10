import { and, automation, callable, eq, missing, ne, op, RUN } from "@ua/automations";

const SLACK = "6b07126be1098f3f51e57be4";
const BUTTONS = "6b07c40fe61cdd44b6fbaf40"; // button-handler: action_id <id>_post / <id>_cancel

// #tekion-delivery draft (decisions 53, 73). Draft-only while testing:
//  mode "draft"  (Sentry tool draft_delivery): composes the raise in the team's channel format from the
//                Issue's saved diagnosis + latest failed run + the group and cc a person named, posts a
//                preview in the Issue thread (no one is pinged) with Post / Cancel buttons.
//  mode "post"   (Post button): REHEARSAL MODE: records the approval and posts the draft as a new
//                top-level message in the Sentinel channel with mentions made plain (no pings).
//                Nothing in this automation can post to #tekion-delivery (C0A1EPNSLJ1) yet; the live
//                path is added only on the user's go.
//  mode "cancel" (Cancel button): drops the draft.
// Format follows the channel's own raises: `title` line, group tag + ask (no greeting),
// Automation / Failed run links, trimmed error JSON, Sentinel root cause, cc at the END.
export default automation(
  {
    name: "sentinel · delivery-draft",
    description: "Sentinel #tekion-delivery draft: composes a raise for the dev group from the Issue's diagnosis and failed run, in the channel's format (title, group tag and ask, links, error block, root cause, cc last), posts a no-ping preview in the Issue thread with Post / Cancel, and handles those clicks. Testing mode: Post never sends to #tekion-delivery. Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: callable({
      setup: {
        type: "object",
        properties: {
          mode: { type: "string", title: "Mode", description: "draft (default), post or cancel." },
          issueId: { type: "string", title: "Issue Id", description: "Sentinel Issue record id (e_...)." },
          group: { type: "string", title: "Dev Group", description: "The dev group the person named: a Slack group mention (<!subteam^S...>), a handle (@ai-agent-backend) or a team name." },
          cc: { type: "string", title: "Cc", description: "The people the person asked to cc, as Slack mentions (<@U...>) in order." },
          actorSlackId: { type: "string", title: "Actor Slack Id", description: "Slack user id of the person asking or clicking." },
          title: { type: "string", title: "Title", description: "Optional: replaces the short title after the env (from an edit request)." },
          ask: { type: "string", title: "Ask", description: "Optional: replaces the question to the devs (from an edit request)." },
          note: { type: "string", title: "Note", description: "Optional: one extra sentence the person asked to add." },
          groupWhy: { type: "string", title: "Group Why", description: "When Sentinel picked the group from the team sheet (nobody named one): one line on why it fits." },
          channel: { type: "string", title: "Channel", description: "Button clicks only: the thread's channel." },
          threadTs: { type: "string", title: "Thread Ts", description: "Button clicks only: the thread ts." },
        },
        required: ["issueId"],
      },
      result: { type: "object", properties: { drafted: { type: "boolean", title: "Drafted" }, message: { type: "string", title: "Message" } } },
    }),
  },
  (t) => {
    // ---- Post / Cancel clicks: only the first click on a pending draft counts ----
    if (eq(t.mode, "post")) {
      const claim = op("storage_by_unifyapps", "storage_by_unifyapps_update_records", {
        object_type: "sentinel_issue",
        numberOfRecordsToUpdate: "MULTIPLE",
        triggerInputCondition: and(eq("id", t.issueId), eq("properties_deliveryDraftState", "pending")),
        updateFields: [
          { fieldName: "properties.deliveryDraftState", actionType: "SET", setValue: "approved_test" },
          { fieldName: "properties.deliveryDecidedBy", actionType: "SET", setValue: t.actorSlackId },
        ],
        page: { limit: 1, offset: 0 },
      });
      if (ne(claim.count, 1)) {
        op("slack", "slack_post_message_in_channel", { channel: t.channel, messageType: "text", thread_ts: t.threadTs,
          text: `<@${t.actorSlackId}> this draft was already approved or cancelled, so the click changed nothing. Tag @Sentinel for a fresh draft.` }, { connectionId: SLACK, onError: "CONTINUE" });
        return { drafted: false, message: "Draft already handled." };
      }
      // REHEARSAL (user go, 10 Dec): the approved draft is posted as a new top-level message in the
      // Sentinel channel (never #tekion-delivery), with every mention made plain so no one is pinged.
      const approved = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
        object_type: "sentinel_issue",
        numberOfRecordsToFetch: "MULTIPLE",
        triggerInputCondition: eq("id", t.issueId),
        page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
      });
      const reh = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
        input: { type: "object", properties: { issue: { type: "array", title: "Issue", items: { type: "object" } } } },
        output: { type: "object", additionalProperties: false, properties: { text: { type: "string", title: "Text" } }, required: ["text"] },
        parameters: { issue: approved.objects },
        code: [
          "def I = (binding.hasVariable('issue') && issue instanceof List && issue && issue[0] instanceof Map) ? issue[0] : [:]",
          "def d = ((I.properties ?: [:]).deliveryDraft ?: '').toString()",
          "d = d.replaceAll(/<!subteam\\^[A-Z0-9]+\\|([^>]+)>/, '*$1 (group)*').replaceAll(/<!subteam\\^([A-Z0-9]+)>/, '*group $1*').replaceAll(/\\*@([A-Za-z0-9._-]+) \\(group\\)\\*/, '*$1 (group)*')",
          "d = d.replaceAll(/<@[A-Z0-9]+\\|([^>]+)>/, '*$1*').replaceAll(/<@([A-Z0-9]+)>/, '*$1*').replaceAll(/<!(here|channel|everyone)>/, '$1')",
          "return [text: (':test_tube: *Rehearsal of the #tekion-delivery post.* Exactly what would be posted, but tags are shown as plain names so no one is pinged, and nothing was sent to #tekion-delivery.\\n\\n' + d).take(3900)]",
        ].join("\n"),
        compile_static: false, captureStdOutput: false,
      });
      const rp = op("slack", "slack_post_message_in_channel", { channel: t.channel, messageType: "text", text: reh.result.text, unfurl_links: false, unfurl_media: false },
        { connectionId: SLACK, onError: "CONTINUE" });
      op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
        object_type: "sentinel_issue",
        recordId: t.issueId,
        updateFields: [{ fieldName: "properties.deliveryPostedTs", actionType: "SET", setValue: rp.ts }],
      }, { onError: "CONTINUE" });
      op("slack", "slack_post_message_in_channel", { channel: t.channel, messageType: "text", thread_ts: t.threadTs,
        text: `<@${t.actorSlackId}> approved the draft. *Rehearsal:* it was posted in this channel as a new message (no one pinged), NOT in #tekion-delivery.` }, { connectionId: SLACK, onError: "CONTINUE" });
      return { drafted: true, message: "Approved: rehearsal posted in the Sentinel channel, not in #tekion-delivery." };
    }
    if (eq(t.mode, "cancel")) {
      const drop = op("storage_by_unifyapps", "storage_by_unifyapps_update_records", {
        object_type: "sentinel_issue",
        numberOfRecordsToUpdate: "MULTIPLE",
        triggerInputCondition: and(eq("id", t.issueId), eq("properties_deliveryDraftState", "pending")),
        updateFields: [
          { fieldName: "properties.deliveryDraftState", actionType: "SET", setValue: "cancelled" },
          { fieldName: "properties.deliveryDecidedBy", actionType: "SET", setValue: t.actorSlackId },
        ],
        page: { limit: 1, offset: 0 },
      });
      if (eq(drop.count, 1)) {
        op("slack", "slack_post_message_in_channel", { channel: t.channel, messageType: "text", thread_ts: t.threadTs,
          text: `<@${t.actorSlackId}> cancelled the draft; nothing was sent to #tekion-delivery.` }, { connectionId: SLACK, onError: "CONTINUE" });
        return { drafted: false, message: "Cancelled." };
      }
      op("slack", "slack_post_message_in_channel", { channel: t.channel, messageType: "text", thread_ts: t.threadTs,
        text: `<@${t.actorSlackId}> this draft was already approved or cancelled, so the click changed nothing.` }, { connectionId: SLACK, onError: "CONTINUE" });
      return { drafted: false, message: "Draft already handled." };
    }

    // ---- Draft ----
    const issue = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_issue",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("id", t.issueId),
      page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
    });
    const key = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: { issue: { type: "array", title: "Issue", items: { type: "object" } } } },
      output: { type: "object", additionalProperties: false, properties: { rootTs: { type: "string", title: "Root Ts" } }, required: ["rootTs"] },
      parameters: { issue: issue.objects },
      code: [
        "def I = (binding.hasVariable('issue') && issue instanceof List && issue && issue[0] instanceof Map) ? issue[0] : null",
        "return [rootTs: (I?.properties?.slackRootTs ?: '__none__').toString()]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });
    const root = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_slack_post",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("properties_ts", key.result.rootTs),
      page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
    });
    const runs = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_failed_run",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("properties_issueId", t.issueId),
      sortBy: [{ field: "properties_endTime", order: "DESC" }],
      page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
    });
    const know = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_debug_knowledge",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: and(eq("properties_issueId", t.issueId), eq("properties_sourceType", "diagnosis")),
      sortBy: [{ field: "properties_capturedAt", order: "DESC" }],
      page: { paginateBy: "OFFSET", limit: 5, offset: 0 },
    });
    const reg = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_workflow_registry",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("properties_automationId", issue.objects[0].properties.automationId),
      page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
    });
    const teams = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_dev_team",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("properties_kind", "dev_team"),
      page: { paginateBy: "OFFSET", limit: 200, offset: 0 },
    });
    const d = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {
        issue: { type: "array", title: "Issue", items: { type: "object" } }, root: { type: "array", title: "Root", items: { type: "object" } },
        runs: { type: "array", title: "Runs", items: { type: "object" } }, know: { type: "array", title: "Knowledge", items: { type: "object" } },
        teams: { type: "array", title: "Teams", items: { type: "object" } }, reg: { type: "array", title: "Registry", items: { type: "object" } },
        group: { type: "string", title: "Group" }, groupWhy: { type: "string", title: "Group Why" }, cc: { type: "string", title: "Cc" }, title: { type: "string", title: "Title" },
        ask: { type: "string", title: "Ask" }, note: { type: "string", title: "Note" },
      } },
      output: { type: "object", additionalProperties: false, properties: {
        ok: { type: "boolean", title: "Ok" }, reason: { type: "string", title: "Reason" }, channel: { type: "string", title: "Channel" }, threadTs: { type: "string", title: "Thread Ts" },
        draft: { type: "string", title: "Draft" }, preview: { type: "string", title: "Preview" },
      }, required: ["ok", "reason", "channel", "threadTs", "draft", "preview"] },
      parameters: { issue: issue.objects, root: root.objects, runs: runs.objects, know: know.objects, teams: teams.objects, reg: reg.objects, group: t.group, cc: t.cc, title: t.title, ask: t.ask, note: t.note, groupWhy: t.groupWhy },
      code: [
        "import groovy.json.JsonOutput",
        "import groovy.json.JsonSlurper",
        "def MASK = { String x -> if (!x) return x",
        "  x = x.replaceAll(/(?i)bearer\\s+[A-Za-z0-9._~+\\/=-]{8,}/, 'Bearer ***')",
        "  x = x.replaceAll(/eyJ[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+/, '***')",
        "  x = x.replaceAll(/(?i)(\"?(?:token|access_token|refresh_token|password|passwd|secret|api[_-]?key|cookie|authorization|client[_-]?secret)\"?)([\\s:=\"']+)(?!bearer\\b)[^\\s\"',}]{6,}/, '$1$2***')",
        "  x = x.replaceAll(/\\b(sk[-_]|xox[abprs]-|ghp_|AKIA)[A-Za-z0-9_-]{8,}/, '***')",
        "  x = x.replaceAll(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}/, '***@***')",
        "  x = x.replaceAll(/(?<![\\w.-])\\+?\\d[\\d\\s-]{8,}\\d(?![\\w.-])/, '***')",
        "  x }",
        "def arg = { n -> (binding.hasVariable(n) && binding.getVariable(n) != null) ? binding.getVariable(n).toString().trim() : '' }",
        "def bad = { String r -> [ok: false, reason: r, channel: '', threadTs: '', draft: '', preview: ''] }",
        "def I = (binding.hasVariable('issue') && issue instanceof List && issue && issue[0] instanceof Map) ? issue[0] : null",
        "if (I == null) return bad('No Sentinel Issue with that id.')",
        "def p = I.properties ?: [:]",
        "def P = (binding.hasVariable('root') && root instanceof List && root && root[0] instanceof Map) ? (root[0].properties ?: [:]) : [:]",
        "if (!p.slackRootTs || !P.channelId) return bad('This Issue has no Slack thread to draft in.')",
        // diagnosis: newest diagnosis entry that is not superseded; a rejected one blocks the draft
        "def K = ((binding.hasVariable('know') && know instanceof List) ? know : []).collect { it.properties ?: [:] }.findAll { it.reviewStatus != 'superseded' }",
        "def k = K ? K[0] : null",
        "if (k == null) return bad('There is no confirmed or likely diagnosis for this Issue yet, so there is nothing solid to raise. Click *Debug* on the alert first.')",
        "if (k.reviewStatus == 'rejected') return bad('The last diagnosis for this Issue was rejected, so I will not raise it. Tag @Sentinel with \"debug again\", or tell me the root cause.')",
        // dev group: <!subteam^S..>, a handle or a team name, matched against sentinel_dev_team
        "def T = ((binding.hasVariable('teams') && teams instanceof List) ? teams : []).collect { it.properties ?: [:] }.findAll { it.active != false && it.certainty != 'retired' }",
        "def g = arg('group'), gid = '', handle = '', picked = ''",
        "if (!g && (k.ownerTeam ?: '').toString().trim()) { g = k.ownerTeam.toString().trim(); picked = 'proposed by the diagnosis' }",
        "else if (g && arg('groupWhy')) picked = 'picked from the team sheet: ' + MASK(arg('groupWhy')).take(200)",
        "def gm = (g =~ /\\b(S[A-Z0-9]{8,})\\b/)",
        "if (gm.find()) { gid = gm.group(1); def row = T.find { (it.slackGroupIds ?: []).collect { x -> x.toString() }.contains(gid) }; handle = (row?.handle ?: '').toString() }",
        "else if (g) { def gl = g.toLowerCase().replaceAll(/^@/, '').trim(); def row = T.find { (it.handle ?: '').toString().toLowerCase().replaceAll(/^@/, '') == gl || (it.teamName ?: '').toString().toLowerCase() == gl } ?: T.find { (it.teamName ?: '').toString().toLowerCase().contains(gl) || gl.contains((it.teamName ?: '~~').toString().toLowerCase()) }",
        "  if (row && row.slackGroupIds) { gid = row.slackGroupIds[0].toString(); handle = (row.handle ?: '').toString() } }",
        "if (!gid) return bad(g ? ('I could not match \"' + g + '\" to a Slack dev group. Tag the group itself (for example @ai-agent-backend) and I will draft again.') : 'Which dev group should this go to? Tag the group and the people to cc, and I will draft it.')",
        "if (!handle) handle = '@' + gid",
        "if (!handle.startsWith('@')) handle = '@' + handle",
        // cc: the people named, in order; names from the channel's own posts where known (preview only)
        "def NAMES = [U09ME1BHLEL: 'Shikha Choudhary', U08NQDNFF7Y: 'Harsh Bansal', U07123XR65R: 'Vaibhav Dhand', U0A2N4QNUKC: 'Jay Rathod', U0A2RN2590U: 'Meet Andharia', U0AR640NLQ4: 'Vinod Ramanathan', U0A2L3N0H38: 'Jaimin Prajapati', U06FSNM2P40: 'Shivam Satrawal', U07PJ147SER: 'Aanchal Batra', U08GK9S0DND: 'Atul Prajapati', U0C2ENM4D88: 'Krish Batra']",
        "def ccIds = []; def cm = (arg('cc') =~ /\\b(U[A-Z0-9]{8,})\\b/); while (cm.find()) { if (!ccIds.contains(cm.group(1))) ccIds << cm.group(1) }",
        
        // facts
        "def R = ((binding.hasVariable('runs') && runs instanceof List) ? runs : []).collect { it.properties ?: [:] }",
        "def r = R ? R[0] : [:]",
        "def fmt = { v -> try { java.time.Instant.ofEpochMilli(v as Long).atZone(java.time.ZoneId.of('Asia/Kolkata')).format(java.time.format.DateTimeFormatter.ofPattern('d MMM')) } catch (Exception e) { '' } }",
        "def G = (binding.hasVariable('reg') && reg instanceof List && reg && reg[0] instanceof Map) ? (reg[0].properties ?: [:]) : [:]",
        "def name = (p.automationName ?: r.automationName ?: G.name ?: G.automationName ?: 'this').toString()",
        "def autoId = (p.automationId ?: r.automationId ?: '').toString()",
        "def base = 'https://finance.toc.tekioncloud.xyz/p/0/automations/'",
        "def env = 'Pre-Prod env'",
        "def node = (r.nodeId ?: p.nodeId ?: '').toString()",
        "def runUrl = (r.runUrl ?: '').toString()",
        "if (runUrl && r.startTime && r.endTime && !runUrl.contains('startTime=')) runUrl += '?startTime=' + r.startTime + '&endTime=' + r.endTime",
        "if (runUrl && node && !runUrl.contains('activeStep=')) runUrl += (runUrl.contains('?') ? '&' : '?') + 'activeStep=' + node",
        // trimmed error JSON from the failing node (errorCode, errorId, message, rootCauseMessage), max 15 lines
        "def errObj = [:]",
        "try { def raw = new JsonSlurper().parseText((r.errorRaw ?: '{}').toString()); def n0 = (raw.nodes instanceof List && raw.nodes) ? raw.nodes[0] : [:]; def e = (n0.error instanceof Map) ? n0.error : [:]",
        "  ['errorCode', 'errorId', 'message', 'rootCauseMessage', 'errorMessage'].each { f -> if (e[f] != null && e[f].toString()) errObj[f] = (e[f] instanceof Number) ? e[f] : MASK(e[f].toString()).take(400) } } catch (Exception ex) { }",
        "if (!errObj) errObj = [message: MASK((r.errorMessage ?: p.sampleErrorMessage ?: '').toString()).take(400)]",
        "if (errObj.message && errObj.errorMessage == errObj.message) errObj.remove('errorMessage')",
        "def errLines = JsonOutput.prettyPrint(JsonOutput.toJson(errObj)).split('\\n') as List",
        "if (errLines.size() > 15) errLines = errLines.take(14) + ['  ...']",
        "def sentences = { String x, int max -> def out = '', full = false; (x ?: '').split(/(?<=[.!?])\\s+/).each { sn -> if (full) return; if (!out) out = sn.take(max); else if ((out + ' ' + sn).length() <= max) out += ' ' + sn; else full = true }; out }",
        "def head = sentences(MASK((k.symptom ?: '').toString()).replaceAll(/\\s+/, ' ').trim(), 350)",
        "def cause = head ?: sentences(MASK((k.rootCause ?: '').toString()).replaceAll(/\\s+/, ' ').trim(), 350)",
        "def total = (p.totalCount instanceof Number) ? (p.totalCount as long) : 0L",
        "def freq = total > 1 ? ('It has failed ' + total + ' times since ' + fmt(p.firstSeen) + '.') : (total == 1 ? ('It failed on ' + fmt(p.lastSeen ?: p.firstSeen) + '.') : '')",
        "def short_ = arg('title') ?: 'Automation failure'",
        "def ask_ = arg('ask') ?: 'Please confirm the cause and advise on the fix.'",
        "def note_ = arg('note')",
        "def L = []",
        "L << ('`' + env + ' | ' + short_.replace('`', '') + '`')",
        "L << ('<!subteam^' + gid + '|' + handle + '> Could you please investigate this failure? The *' + name + '* automation fails' + (node ? (' at node `' + node + '`') : '') + ' with the error below. ' + freq).trim()",
        "L << ask_",
        "if (note_) L << MASK(note_).take(400)",
        "L << ''",
        "if (autoId) L << ('Automation : <' + base + autoId + '/preview|' + name + '>')",
        "if (runUrl) L << ('Failed run : <' + runUrl + '|Link>')",
        "L << ('```' + errLines.join('\\n') + '```')",
        "if (cause) L << ('Root cause (Sentinel): ' + cause)",
        "if (ccIds) L << ('cc ' + ccIds.collect { u -> NAMES[u] ? ('<@' + u + '|' + NAMES[u] + '>') : ('<@' + u + '>') }.join(' '))",
        "def draft = L.join('\\n')",
        // preview: same text with every mention made plain so nobody is pinged from the thread
        "def plain = draft.replace('<!subteam^' + gid + '|' + handle + '>', '*' + handle.replaceFirst(/^@/, '') + ' (group)*')",
        "ccIds.each { u -> plain = plain.replace('<@' + u + '|' + (NAMES[u] ?: '') + '>', '*' + (NAMES[u] ?: u) + '*').replace('<@' + u + '>', '*' + (NAMES[u] ?: u) + '*') }",
        "def warn = ''",
        "if (picked) warn += '\\n:busts_in_silhouette: Group *' + handle.replaceFirst(/^@/, '') + '* ' + picked + '. Wrong team? Tag @Sentinel with \"edit: group @the-right-group\".'",
        "def ccNote = ccIds ? '' : '\\n\\n:bell: *Reminder:* you have not added anyone to cc. Want to cc someone? Tag @Sentinel with \"edit: cc @name @name\". Otherwise click *Post* and it goes without cc.'",
        "def lab = (k.evidenceLabel ?: '').toString()",
        "def preview = ('*Draft for #tekion-delivery*' + (lab ? (' (diagnosis: ' + lab + ')') : '') + '. Mentions are shown as plain names here so no one is pinged; the real post tags them.' + warn + '\\n\\n' + plain + ccNote + '\\n\\n_Click *Post* to send it or *Cancel* to drop it. To change it, tag @Sentinel with \"edit:\" and what to change._').take(2950)",
        "return [ok: true, reason: '', channel: P.channelId.toString(), threadTs: p.slackRootTs.toString(), draft: draft.take(3900), preview: preview]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });
    if (eq(d.result.ok, false)) {
      return { drafted: false, message: d.result.reason };
    }
    // A new draft replaces any pending one for this Issue
    const posted = op("slack", "slack_post_message_custom_block_kit", {
      channel: d.result.channel,
      thread_ts: d.result.threadTs,
      text: "Sentinel draft for #tekion-delivery",
      blockInputType: "blockList",
      unfurl_links: false,
      unfurl_media: false,
      blocks: [
        { type: "section", text: { type: "mrkdwn", text: d.result.preview } },
        { type: "actions", block_id: "sentinel_delivery_draft", elements: [
          { type: "button", text: { type: "plain_text", text: "Post to #tekion-delivery", emoji: true }, action_id: `${BUTTONS}_post`, value: t.issueId, style: "primary" },
          { type: "button", text: { type: "plain_text", text: "Cancel", emoji: true }, action_id: `${BUTTONS}_cancel`, value: t.issueId },
        ] },
      ],
    }, { connectionId: SLACK, onError: "CONTINUE" });
    if (missing(posted.ts)) {
      return { drafted: false, message: "The draft was composed but posting it in the thread failed; nothing was saved." };
    }
    op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
      object_type: "sentinel_issue",
      recordId: t.issueId,
      updateFields: [
        { fieldName: "properties.deliveryDraft", actionType: "SET", setValue: d.result.draft },
        { fieldName: "properties.deliveryDraftState", actionType: "SET", setValue: "pending" },
        { fieldName: "properties.deliveryDraftTs", actionType: "SET", setValue: posted.ts },
        { fieldName: "properties.deliveryDraftBy", actionType: "SET", setValue: t.actorSlackId },
      ],
    });
    op("storage_by_unifyapps", "storage_by_unifyapps_create_record", {
      object_type: "sentinel_slack_post",
      record: { channelId: d.result.channel, ts: posted.ts, threadTs: d.result.threadTs, kind: "delivery_draft", issueId: t.issueId, postedBy: "agent", postedAt: RUN.currentTime, text: "delivery draft (pending)" },
    }, { onError: "CONTINUE" });
    return { drafted: true, message: "Draft posted in the thread with Post / Cancel buttons. Do not repeat it." };
  },
);
