import { and, automation, callable, eq, lt, missing, ne, op, or, RUN } from "@ua/automations";

const SLACK = "6b07126be1098f3f51e57be4";
const DIAGNOSER = "e_6b17e5b0406d2556703db460"; // Sentinel Diagnoser (read-only tools + field-guide skill, JSON only)
const BUTTONS = "6b07c40fe61cdd44b6fbaf40"; // button-handler: action_id <id>_8 approve, _9 reject (knowledge review)

// Debug button (decisions 44-48, 51, 53, 73-75, 78).
// Someone clicks Debug on a Sentinel Issue post: the Diagnoser walks the failure read-only and
// returns a JSON diagnosis; this automation posts it in the Issue thread, tags the owners
// (else @tekion-product), asks a person to confirm any proposed dev group (nothing is raised
// to #tekion-delivery here), and saves a Confirmed / Likely root cause as a PENDING knowledge
// entry with Approve / Reject on the same message (auto-approved after 1 hour by the sweeper).
// One debug at a time per Issue; a repeat click with no new failures links the earlier diagnosis.
export default automation(
  {
    name: "sentinel · debug",
    description: "Sentinel Debug button: runs the Sentinel Diagnoser on an Issue (read-only root cause analysis), posts the diagnosis in the Issue thread with owner tags and a dev-group proposal to confirm, and saves a Confirmed/Likely root cause as pending knowledge for review. Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: callable({
      setup: {
        type: "object",
        properties: {
          issueId: { type: "string", title: "Issue Id", description: "Sentinel Issue record id (e_...)." },
          actorSlackId: { type: "string", title: "Actor Slack Id", description: "Slack user id of the person who clicked Debug." },
          force: { type: "boolean", title: "Force", description: "Debug again even when nothing new has failed since the last diagnosis." },
        },
        required: ["issueId"],
      },
      result: { type: "object", properties: { outcome: { type: "string", title: "Outcome" }, message: { type: "string", title: "Message" } } },
    }),
  },
  (t) => {
    const issue = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_issue",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("id", t.issueId),
      page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
    });
    const key = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: { issue: { type: "array", title: "Issue", items: { type: "object" } } } },
      output: { type: "object", additionalProperties: false, properties: {
        rootTs: { type: "string", title: "Root Ts" }, automationId: { type: "string", title: "Automation Id" }, staleBefore: { type: "integer", title: "Stale Before" },
      }, required: ["rootTs", "automationId", "staleBefore"] },
      parameters: { issue: issue.objects },
      code: [
        "def I = (binding.hasVariable('issue') && issue instanceof List && issue && issue[0] instanceof Map) ? issue[0] : null",
        "def p = I?.properties ?: [:]",
        "return [rootTs: (p.slackRootTs ?: '__none__').toString(), automationId: (p.automationId ?: '__none__').toString(), staleBefore: System.currentTimeMillis() - 15L * 60000L]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });
    const root = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_slack_post",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("properties_ts", key.result.rootTs),
      page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
    });
    const gate = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {
        issue: { type: "array", title: "Issue", items: { type: "object" } }, root: { type: "array", title: "Root", items: { type: "object" } },
        force: { type: "boolean", title: "Force" }, actor: { type: "string", title: "Actor" },
      } },
      output: { type: "object", additionalProperties: false, properties: {
        go: { type: "string", title: "Go" }, channel: { type: "string", title: "Channel" }, threadTs: { type: "string", title: "Thread Ts" }, text: { type: "string", title: "Text" },
      }, required: ["go", "channel", "threadTs", "text"] },
      parameters: { issue: issue.objects, root: root.objects, force: t.force, actor: t.actorSlackId },
      code: [
        "def I = (binding.hasVariable('issue') && issue instanceof List && issue && issue[0] instanceof Map) ? issue[0] : null",
        "def P = (binding.hasVariable('root') && root instanceof List && root && root[0] instanceof Map) ? (root[0].properties ?: [:]) : [:]",
        "if (I == null) return [go: 'skip', channel: '', threadTs: '', text: 'No Sentinel Issue with that id.']",
        "def p = I.properties ?: [:]",
        "if (!p.slackRootTs || !P.channelId) return [go: 'skip', channel: '', threadTs: '', text: 'This Issue has no Slack thread.']",
        "def ch = P.channelId.toString(), th = p.slackRootTs.toString()",
        "def who = (binding.hasVariable('actor') && actor) ? ('<@' + actor + '>') : 'someone'",
        "def now = System.currentTimeMillis()",
        "def last = (p.lastDebugAt instanceof Number) ? (p.lastDebugAt as long) : 0L",
        "if (p.debugState == 'running' && now - last < 15L * 60000L) return [go: 'busy', channel: ch, threadTs: th, text: 'A debug for this Issue is already running (started by the last click). I will post the result here.']",
        "def force = binding.hasVariable('force') && force == true",
        "def cnt = (p.totalCount instanceof Number) ? (p.totalCount as long) : 0L, lastCnt = (p.lastDebugTotalCount instanceof Number) ? (p.lastDebugTotalCount as long) : -1L",
        "if (!force && p.debugState == 'done' && p.lastDebugTs && cnt == lastCnt) {",
        "  def link = 'https://slack.com/archives/' + ch + '/p' + p.lastDebugTs.toString().replace('.', '') + '?thread_ts=' + th + '&cid=' + ch",
        "  return [go: 'repeat', channel: ch, threadTs: th, text: 'Already debugged, and nothing new has failed since: <' + link + '|see the diagnosis above>' + (p.lastDebugOutcome ? (' (' + p.lastDebugOutcome + ')') : '') + '. Tag @Sentinel with \"debug again\" if you want a fresh run.']",
        "}",
        "return [go: 'run', channel: ch, threadTs: th, text: ':mag: Debugging this failure for ' + who + '. I am reading the run data, the automation and past knowledge (read-only). This usually takes 1-3 minutes.']",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });

    if (eq(gate.result.go, "skip")) {
      return { outcome: "skipped", message: gate.result.text };
    }
    if (ne(gate.result.go, "run")) {
      // busy or already debugged: say so in the thread, do nothing else
      op("slack", "slack_post_message_in_channel", { channel: gate.result.channel, messageType: "text", thread_ts: gate.result.threadTs, text: gate.result.text, unfurl_links: false, unfurl_media: false },
        { connectionId: SLACK, onError: "CONTINUE" });
      return { outcome: gate.result.go, message: gate.result.text };
    }

    // One debug at a time per Issue (two quick clicks): only the click that flips the state runs
    const claim = op("storage_by_unifyapps", "storage_by_unifyapps_update_records", {
      object_type: "sentinel_issue",
      numberOfRecordsToUpdate: "MULTIPLE",
      triggerInputCondition: and(eq("id", t.issueId), or(missing("properties_debugState"), ne("properties_debugState", "running"), lt("properties_lastDebugAt", key.result.staleBefore))),
      updateFields: [
        { fieldName: "properties.debugState", actionType: "SET", setValue: "running" },
        { fieldName: "properties.lastDebugAt", actionType: "SET", setValue: RUN.currentTime },
      ],
      page: { limit: 1, offset: 0 },
    });
    if (ne(claim.count, 1)) {
      return { outcome: "busy", message: "Another debug claimed this Issue first." };
    }

    op("slack", "slack_reactions_add", { channel: gate.result.channel, timestamp: gate.result.threadTs, name: "eyes" }, { connectionId: SLACK, onError: "CONTINUE" });
    const status = op("slack", "slack_post_message_in_channel", { channel: gate.result.channel, messageType: "text", thread_ts: gate.result.threadTs, text: gate.result.text, unfurl_links: false, unfurl_media: false },
      { connectionId: SLACK, onError: "CONTINUE" });
    op("storage_by_unifyapps", "storage_by_unifyapps_create_record", {
      object_type: "sentinel_slack_post",
      record: { channelId: gate.result.channel, ts: status.ts, threadTs: gate.result.threadTs, kind: "debug_status", issueId: t.issueId, postedBy: "diagnoser", postedAt: RUN.currentTime, text: "debug started" },
    }, { onError: "CONTINUE" });

    const runs = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_failed_run",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("properties_issueId", t.issueId),
      sortBy: [{ field: "properties_endTime", order: "DESC" }],
      page: { paginateBy: "OFFSET", limit: 3, offset: 0 },
    });
    const reg = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_workflow_registry",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("properties_automationId", key.result.automationId),
      page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
    });
    const ask = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {
        issue: { type: "array", title: "Issue", items: { type: "object" } }, runs: { type: "array", title: "Runs", items: { type: "object" } }, reg: { type: "array", title: "Registry", items: { type: "object" } },
      } },
      output: { type: "object", additionalProperties: false, properties: {
        query: { type: "string", title: "Query" }, owners: { type: "string", title: "Owners" }, issueJson: { type: "string", title: "Issue Json" },
      }, required: ["query", "owners", "issueJson"] },
      parameters: { issue: issue.objects, runs: runs.objects, reg: reg.objects },
      code: [
        "import groovy.json.JsonOutput",
        "def I = issue[0]; def p = I.properties ?: [:]",
        "def R = ((binding.hasVariable('runs') && runs instanceof List) ? runs : []).collect { it.properties ?: [:] }",
        "def G = (binding.hasVariable('reg') && reg instanceof List && reg && reg[0] instanceof Map) ? (reg[0].properties ?: [:]) : [:]",
        "def owners = (G.ownerSlackIds instanceof List) ? G.ownerSlackIds.collect { it.toString() }.findAll { it ==~ /U[A-Z0-9]{6,}/ } : []",
        "def fmt = { v -> try { java.time.Instant.ofEpochMilli(v as Long).atZone(java.time.ZoneId.of('Asia/Kolkata')).format(java.time.format.DateTimeFormatter.ofPattern('dd MMM yyyy HH:mm')) } catch (Exception e) { '?' } }",
        "def r0 = R ? R[0] : [:]",
        "def q = [",
        "  'Debug this Sentinel Issue.',",
        "  'issueId: ' + I.id,",
        "  'automation: ' + (p.automationName ?: '?') + ' (automationId ' + (p.automationId ?: '?') + ')',",
        "  'fingerprint: ' + (p.fingerprint ?: ''),",
        "  'failed node: ' + (r0.nodeId ?: p.nodeId ?: '?'),",
        "  'error: ' + ((r0.errorMessage ?: p.sampleErrorMessage ?: '') as String).take(1500),",
        "  'error class: ' + (r0.exceptionClass ?: p.exceptionClass ?: p.errorClass ?: '?'),",
        "  'latest failed executionId: ' + (r0.executionId ?: '?') + (r0.parentExecutionId && r0.parentExecutionId != r0.executionId ? (', parentExecutionId: ' + r0.parentExecutionId) : ', no parent run'),",
        "  'other recent failed runs: ' + (R.size() > 1 ? R.drop(1).collect { it.executionId }.join(', ') : 'none'),",
        "  'failures: ' + (p.totalCount ?: 0) + ' from ' + fmt(p.firstSeen) + ' to ' + fmt(p.lastSeen) + ' IST; state ' + (p.state ?: '') + (p.suppressionType ? (' (' + p.suppressionType + ')') : ''),",
        "  'owners: ' + (owners ? owners.collect { '<@' + it + '>' }.join(', ') : 'none recorded'),",
        "].join('\\n')",
        "def keep = [id: I.id, automationId: p.automationId, automationName: p.automationName, fingerprint: p.fingerprint, nodeId: (r0.nodeId ?: p.nodeId), sampleErrorMessage: ((p.sampleErrorMessage ?: '') as String).take(500), totalCount: p.totalCount ?: 0, state: (p.state ?: '').toString()]",
        "return [query: q, owners: owners.join(','), issueJson: JsonOutput.toJson(keep)]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });
    const ans = op("ai_agents_by_unifyapps", "ai_agents_by_unifyapps_invoke_agent", {
      parameters: { aiAgentId: DIAGNOSER, userQuery: ask.result.query, skipApprovalBeforeToolExecution: true },
    }, { onError: "CONTINUE" });
    // The automation whose owner must act (e.g. a called automation that is not deployed)
    const act = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: { responses: { type: "array", title: "Responses", items: { type: "object" } } } },
      output: { type: "object", additionalProperties: false, properties: { id: { type: "string", title: "Id" } }, required: ["id"] },
      parameters: { responses: ans.agentResponses },
      code: [
        "def R = (binding.hasVariable('responses') && responses instanceof List) ? responses : []",
        "def texts = R.collect { (it instanceof Map && it.text != null) ? it.text.toString() : '' }.findAll { it && !(it =~ /^Executing the tool /) }",
        "def raw = texts ? texts[-1] : ''",
        "def m = (raw =~ /\"actionAutomationId\"\\s*:\\s*\"([0-9a-f]{24})\"/)",
        "return [id: m.find() ? m.group(1) : '__none__']",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });
    const actReg = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_workflow_registry",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("properties_automationId", act.result.id),
      page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
    });
    const plan = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {
        responses: { type: "array", title: "Responses", items: { type: "object" } }, issueJson: { type: "string", title: "Issue Json" }, owners: { type: "string", title: "Owners" },
        channel: { type: "string", title: "Channel" }, threadTs: { type: "string", title: "Thread Ts" }, actor: { type: "string", title: "Actor" },
        actReg: { type: "array", title: "Action Registry", items: { type: "object" } },
      } },
      output: { type: "object", additionalProperties: false, properties: {
        ok: { type: "boolean", title: "Ok" }, outcome: { type: "string", title: "Outcome" }, text: { type: "string", title: "Text" }, main: { type: "string", title: "Main" }, note: { type: "string", title: "Note" },
        saveKnowledge: { type: "boolean", title: "Save Knowledge" }, record: { type: "object", title: "Record" }, capturedAt: { type: "integer", title: "Captured At" },
        details: { type: "string", title: "Details" },
      }, required: ["ok", "outcome", "text", "saveKnowledge", "record", "capturedAt", "details"] },
      parameters: { responses: ans.agentResponses, issueJson: ask.result.issueJson, owners: ask.result.owners, channel: gate.result.channel, threadTs: gate.result.threadTs, actor: t.actorSlackId, actReg: actReg.objects },
      code: [
        "import groovy.json.JsonSlurper",
        // masking: credentials and personal data (the diagnoser is told to mask too; this is the backstop)
        "def MASK = { String x -> if (!x) return x",
        "  x = x.replaceAll(/(?i)bearer\\s+[A-Za-z0-9._~+\\/=-]{8,}/, 'Bearer ***')",
        "  x = x.replaceAll(/eyJ[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+/, '***')",
        "  x = x.replaceAll(/(?i)(\"?(?:token|access_token|refresh_token|password|passwd|secret|api[_-]?key|cookie|authorization|client[_-]?secret)\"?)([\\s:=\"']+)(?!bearer\\b)[^\\s\"',}]{6,}/, '$1$2***')",
        "  x = x.replaceAll(/\\b(sk[-_]|xox[abprs]-|ghp_|AKIA)[A-Za-z0-9_-]{8,}/, '***')",
        "  x = x.replaceAll(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}/, '***@***')",
        "  x = x.replaceAll(/(?<![\\w.-])\\+?\\d[\\d\\s-]{8,}\\d(?![\\w.-])/, '***')",
        "  x }",
        "def R = (binding.hasVariable('responses') && responses instanceof List) ? responses : []",
        "def texts = R.collect { (it instanceof Map && it.text != null) ? it.text.toString() : '' }.findAll { it && !(it =~ /^Executing the tool /) }",
        "def raw = texts ? texts[-1] : ''",
        "def X = [:]",
        "def src = raw.replaceAll(/```(?:json)?/, '')",
        "def PARSE = { String s, String key -> def R0 = [:]; def ki = s.lastIndexOf('\"' + key + '\"'); if (ki < 0) return R0",
        "  def ends = []; for (int i = s.length() - 1; i > ki && ends.size() < 15; i--) { if (s.charAt(i) == '}' as char) ends << i }",
        "  def starts = []; for (int i = ki; i >= 0 && starts.size() < 5; i--) { if (s.charAt(i) == '{' as char) starts << i }",
        "  outer: for (st in starts) { for (en in ends) { try { def o = new JsonSlurper().parseText(s.substring(st, en + 1)); if (o instanceof Map && o.containsKey(key)) { R0 = o; break outer } } catch (Exception e) { } } }",
        "  R0 }",
        "// the model sometimes quotes text with raw double quotes inside a JSON string: escape them line by line and retry",
        "def REPAIR = { String j -> j.readLines().collect { ln -> def m = (ln =~ /^(\\s*\"[A-Za-z_]+\"\\s*:\\s*\")(.*)(\"\\s*,?\\s*)$/); m.matches() ? (m.group(1) + m.group(2).replaceAll(/(?<!\\\\)\"/, '\\\\\\\\\"') + m.group(3)) : ln }.join('\\n') }",
        "X = PARSE(src, 'outcome') ?: PARSE(REPAIR(src), 'outcome')",
        "def I = new JsonSlurper().parseText(issueJson ?: '{}')",
        "def now = System.currentTimeMillis()",
        "def owners = (owners ?: '').toString().split(',').findAll { it }",
        "// tag the owners of the automation that needs the fix; else the alerted automation's owners; else @tekion-product",
        "def AR = (binding.hasVariable('actReg') && actReg instanceof List && actReg && actReg[0] instanceof Map) ? (actReg[0].properties ?: [:]) : [:]",
        "def actOwners = (AR.ownerSlackIds instanceof List) ? AR.ownerSlackIds.collect { it.toString() }.findAll { it ==~ /U[A-Z0-9]{6,}/ } : []",
        "if (actOwners) owners = actOwners",
        "def tagOwners = owners ? owners.collect { '<@' + it + '>' }.join(' ') : '<!subteam^S0B23CF34HK>'",
        "def actName = (AR.name && AR.automationId != I.automationId) ? AR.name.toString() : ''",
        "def outcomes = ['expected', 'needs_info', 'needs_action'], labels = ['Confirmed', 'Likely', 'Hypothesis', 'Unknown']",
        "def s = { k, int n -> MASK((X[k] ?: '').toString()).take(n) }",
        "if (!(X.outcome in outcomes) || !X.slackText) {",
        "  return [ok: false, outcome: 'failed', text: ':warning: The debug could not finish: the diagnoser gave no usable answer. Click *Debug* again in a few minutes, or tag @Sentinel with what you see. ' + tagOwners + ' for awareness.', saveKnowledge: false, record: [:], capturedAt: now, details: '']",
        "}",
        "def label = (X.evidenceLabel in labels) ? X.evidenceLabel : 'Unknown'",
        "def title = [expected: ':large_green_circle: *Sentinel debug: looks expected*', needs_info: ':large_yellow_circle: *Sentinel debug: could not finish*', needs_action: ':red_circle: *Sentinel debug: needs action*'][X.outcome]",
        "def open = !((I.state ?: '') in ['resolved', 'suppressed'])",
        "def body = s('slackText', 1200).replaceAll(/\\*\\*/, '*').replaceAll(/[ \\t]+\\n/, '\\n').replaceAll(/\\n{3,}/, '\\n\\n').replaceAll(/\\n+(\\*(?:Evidence|Next|Verify|How far|Needed)\\b)/, '\\n\\n$1').trim()",
        "def det = s('details', 3500).replaceAll(/\\*\\*/, '*')",
        "def tail = '', notes = []",
        "if (X.outcome == 'needs_action') tail += '\\n\\n' + tagOwners + (actName ? (' (' + (actOwners ? 'owners of ' : 'no owner recorded for ') + '*' + actName + '*)') : '') + ' please take a look.'",
        "if (X.outcome == 'needs_info') tail += '\\n\\n' + tagOwners + ' can you help with what is needed above?'",
        "if (X.outcome == 'expected' && open) tail += '\\n\\nIf you agree, click *Expected* on the alert above to close it.'",
        "def dg = (X.devGroup instanceof Map && X.devGroup.team) ? X.devGroup : null",
        "def mention = dg ? (dg.mention ?: '').toString() : ''",
        "if (!(mention ==~ /(<!subteam\\^[A-Z0-9]+>\\s*)+/)) mention = ''",
        "if (dg && X.outcome == 'needs_action' && label in ['Confirmed', 'Likely']) {",
        "  // decision 73: a person always confirms the group and the cc list; nothing is drafted or raised here",
        "  tail += '\\n\\n*Needs devs:* ' + MASK(dg.team.toString()).take(80) + (dg.why ? (' (' + MASK(dg.why.toString()).take(200) + ')') : '') + '.\\nTo raise it in #tekion-delivery, reply: `@Sentinel draft for ' + MASK(dg.team.toString()).take(80) + ' cc @name @name` (change the group if needed). You will see the draft before anything is sent.'",
        "}",
        "def save = X.outcome != 'needs_info' && label in ['Confirmed', 'Likely'] && s('rootCause', 600)",
        "if (save) notes << 'Save this root cause as knowledge for future debugging? Approve or Reject below (auto-approved after 1 hour).'",
        "if (det) notes << 'Tag @Sentinel with \"details\" for the full evidence.'",
        "def main = (title + '\\n\\n' + body + tail).take(2900)",
        "def note = notes ? notes.join('   ·   ') : ''",
        "def text = (main + (note ? ('\\n\\n_' + note + '_') : '')).take(2990)",
        "def cl = ['access_context', 'missing_stale_config', 'payload_capacity', 'other']",
        "def rec = save ? [scope: 'automation', automationId: I.automationId, automationName: I.automationName, fingerprint: I.fingerprint, issueId: I.id, nodeId: I.nodeId,",
        "  errorSignature: s('errorSignature', 200) ?: MASK((I.sampleErrorMessage ?: '').toString()).take(200), symptom: s('headline', 600), rootCause: s('rootCause', 600),",
        "  evidenceLabel: label, howFound: s('howFound', 600), fix: s('nextAction', 600), resolution: X.outcome == 'expected' ? 'Expected' : 'Fix pending',",
        "  ownerTeam: dg ? MASK(dg.team.toString()).take(80) : '', cluster: (X.cluster in cl) ? X.cluster : 'other',",
        "  sourceType: 'diagnosis', sourceUrl: 'slack:' + channel + '/' + threadTs, slackChannelId: channel, slackThreadTs: threadTs,",
        "  capturedAt: now, capturedBy: 'diagnoser (debug by ' + ((binding.hasVariable('actor') && actor) ? actor : '?') + ')', active: false, reviewStatus: 'pending', reviewDueAt: now + 3600000L].findAll { k, v -> v != null && v != '' } : [:]",
        "return [ok: true, outcome: X.outcome, text: text, main: main, note: note ?: ' ', saveKnowledge: save as boolean, record: rec, capturedAt: now, details: det]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });

    if (eq(plan.result.saveKnowledge, true)) {
      // A newer entry for this Issue replaces any entry still waiting for review
      op("storage_by_unifyapps", "storage_by_unifyapps_update_records", {
        object_type: "sentinel_debug_knowledge",
        numberOfRecordsToUpdate: "MULTIPLE",
        triggerInputCondition: and(eq("properties_issueId", t.issueId), eq("properties_reviewStatus", "pending")),
        updateFields: [{ fieldName: "properties.reviewStatus", actionType: "SET", setValue: "superseded" }],
        page: { limit: 20, offset: 0 },
      }, { onError: "CONTINUE" });
      const kr = op("storage_by_unifyapps", "storage_by_unifyapps_create_record", { object_type: "sentinel_debug_knowledge", record: plan.result.record });
      const posted = op("slack", "slack_post_message_custom_block_kit", {
        channel: gate.result.channel,
        thread_ts: gate.result.threadTs,
        text: "Sentinel debug result",
        blockInputType: "blockList",
        unfurl_links: false,
        unfurl_media: false,
        blocks: [
          { type: "section", text: { type: "mrkdwn", text: plan.result.main } },
          { type: "context", elements: [{ type: "mrkdwn", text: plan.result.note }] },
          { type: "actions", block_id: "sentinel_knowledge_review", elements: [
            { type: "button", text: { type: "plain_text", text: "Approve", emoji: true }, action_id: `${BUTTONS}_8`, value: kr.id, style: "primary" },
            { type: "button", text: { type: "plain_text", text: "Reject", emoji: true }, action_id: `${BUTTONS}_9`, value: kr.id },
          ] },
        ],
      }, { connectionId: SLACK, onError: "CONTINUE" });
      if (missing(posted.ts)) {
        op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
          object_type: "sentinel_debug_knowledge",
          recordId: kr.id,
          updateFields: [
            { fieldName: "properties.reviewStatus", actionType: "SET", setValue: "rejected" },
            { fieldName: "properties.reviewedBy", actionType: "SET", setValue: "system: diagnosis post to Slack failed" },
          ],
        });
        op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
          object_type: "sentinel_issue",
          recordId: t.issueId,
          updateFields: [{ fieldName: "properties.debugState", actionType: "SET", setValue: "failed" }],
        });
        return { outcome: "post_failed", message: "Diagnosis done but the Slack post failed; knowledge entry rejected." };
      }
      op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
        object_type: "sentinel_debug_knowledge",
        recordId: kr.id,
        updateFields: [{ fieldName: "properties.reviewMessageTs", actionType: "SET", setValue: posted.ts }],
      }, { onError: "CONTINUE" });
      op("storage_by_unifyapps", "storage_by_unifyapps_create_record", {
        object_type: "sentinel_slack_post",
        record: { channelId: gate.result.channel, ts: posted.ts, threadTs: gate.result.threadTs, kind: "diagnosis", issueId: t.issueId, postedBy: "diagnoser", postedAt: RUN.currentTime, text: "diagnosis (with knowledge review)" },
      }, { onError: "CONTINUE" });
      op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
        object_type: "sentinel_issue",
        recordId: t.issueId,
        updateFields: [
          { fieldName: "properties.debugState", actionType: "SET", setValue: "done" },
          { fieldName: "properties.lastDebugTs", actionType: "SET", setValue: posted.ts },
          { fieldName: "properties.lastDebugOutcome", actionType: "SET", setValue: plan.result.outcome },
          { fieldName: "properties.lastDebugDetail", actionType: "SET", setValue: plan.result.details },
          { fieldName: "properties.lastDebugTotalCount", actionType: "SET", setValue: issue.objects[0].properties.totalCount },
        ],
      }, { onError: "CONTINUE" });
      op("slack", "slack_reactions_add", { channel: gate.result.channel, timestamp: gate.result.threadTs, name: "white_check_mark" }, { connectionId: SLACK, onError: "CONTINUE" });
      return { outcome: plan.result.outcome, message: "Diagnosis posted; knowledge entry pending review." };
    }

    const post = op("slack", "slack_post_message_in_channel", { channel: gate.result.channel, messageType: "text", thread_ts: gate.result.threadTs, text: plan.result.text, unfurl_links: false, unfurl_media: false },
      { connectionId: SLACK, onError: "CONTINUE" });
    op("storage_by_unifyapps", "storage_by_unifyapps_create_record", {
      object_type: "sentinel_slack_post",
      record: { channelId: gate.result.channel, ts: post.ts, threadTs: gate.result.threadTs, kind: "diagnosis", issueId: t.issueId, postedBy: "diagnoser", postedAt: RUN.currentTime, text: "diagnosis" },
    }, { onError: "CONTINUE" });
    if (eq(plan.result.ok, true)) {
      op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
        object_type: "sentinel_issue",
        recordId: t.issueId,
        updateFields: [
          { fieldName: "properties.debugState", actionType: "SET", setValue: "done" },
          { fieldName: "properties.lastDebugTs", actionType: "SET", setValue: post.ts },
          { fieldName: "properties.lastDebugOutcome", actionType: "SET", setValue: plan.result.outcome },
          { fieldName: "properties.lastDebugDetail", actionType: "SET", setValue: plan.result.details },
          { fieldName: "properties.lastDebugTotalCount", actionType: "SET", setValue: issue.objects[0].properties.totalCount },
        ],
      }, { onError: "CONTINUE" });
      op("slack", "slack_reactions_add", { channel: gate.result.channel, timestamp: gate.result.threadTs, name: "white_check_mark" }, { connectionId: SLACK, onError: "CONTINUE" });
      return { outcome: plan.result.outcome, message: "Diagnosis posted." };
    }
    // The diagnoser failed: free the Issue so Debug can be clicked again
    op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
      object_type: "sentinel_issue",
      recordId: t.issueId,
      updateFields: [{ fieldName: "properties.debugState", actionType: "SET", setValue: "failed" }],
    }, { onError: "CONTINUE" });
    return { outcome: "failed", message: "The diagnoser gave no usable answer; failure posted and Issue freed for another try." };
  },
);
