import { and, automation, callable, eq, lt, missing, op, or, RUN } from "@ua/automations";

const SLACK = "6b07126be1098f3f51e57be4";
const EXTRACTOR = "e_6b17d3912a2ee02954efeab4"; // Sentinel Knowledge Extractor (no tools, JSON only)
const BUTTONS = "6b07c40fe61cdd44b6fbaf40"; // button-handler: action_id <id>_8 approve, _9 reject


// Turns an Issue's Slack thread into a knowledge row, and asks for review.
// Runs when an Issue closes (Fixed / Expected), when its ETA passes (sweeper), and when
// someone gives a root cause, solution or correction by tagging @Sentinel (Sentry tool).
// If the thread has no root cause or no solution, it asks the thread to fill the gap instead.
export default automation(
  {
    name: "sentinel · knowledge-capture",
    description: "Sentinel knowledge: reads an Issue's alert thread, extracts root cause, fix and resolution with the Knowledge Extractor agent, saves a PENDING sentinel_debug_knowledge row and posts it for review (Approve / Reject; auto-approved after 1 hour). If the thread lacks a root cause or solution, posts a request to fill the gap. Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: callable({
      setup: {
        type: "object",
        properties: {
          issueId: { type: "string", title: "Issue Id", description: "Sentinel Issue record id (e_...)." },
          reason: { type: "string", title: "Reason", description: "closed | eta | answer (someone gave the RCA / solution / a correction)" },
        },
        required: ["issueId"],
      },
      result: { type: "object", properties: { outcome: { type: "string", title: "Outcome" }, knowledgeId: { type: "string", title: "Knowledge Id" }, message: { type: "string", title: "Message" } } },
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
    const ctx = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {
        issue: { type: "array", title: "Issue", items: { type: "object" } }, root: { type: "array", title: "Root", items: { type: "object" } },
        reason: { type: "string", title: "Reason" },
      } },
      output: { type: "object", additionalProperties: false, properties: {
        ok: { type: "boolean", title: "Ok" }, channel: { type: "string", title: "Channel" }, threadTs: { type: "string", title: "Thread Ts" },
        facts: { type: "string", title: "Facts" }, issueJson: { type: "string", title: "Issue Json" }, message: { type: "string", title: "Message" },
        automationId: { type: "string", title: "Automation Id" }, fingerprint: { type: "string", title: "Fingerprint" }, issueKey: { type: "string", title: "Issue Key" },
      }, required: ["ok", "channel", "threadTs", "facts", "issueJson", "message", "automationId", "fingerprint", "issueKey"] },
      parameters: { issue: issue.objects, root: root.objects, reason: t.reason },
      code: [
        "import groovy.json.JsonOutput",
        "def I = (binding.hasVariable('issue') && issue instanceof List && issue && issue[0] instanceof Map) ? issue[0] : null",
        "def P = (binding.hasVariable('root') && root instanceof List && root && root[0] instanceof Map) ? (root[0].properties ?: [:]) : [:]",
        "if (I == null) return [ok: false, channel: '', threadTs: '', facts: '', issueJson: '{}', message: 'No Sentinel Issue with that id.', automationId: '__none__', fingerprint: '__none__', issueKey: '__none__']",
        "def p = I.properties ?: [:]",
        "if (!p.slackRootTs || !P.channelId) return [ok: false, channel: '', threadTs: '', facts: '', issueJson: '{}', message: 'This Issue has no Slack thread to capture from.', automationId: '__none__', fingerprint: '__none__', issueKey: '__none__']",
        "def fmt = { v -> try { java.time.Instant.ofEpochMilli(v as Long).atZone(java.time.ZoneId.of('Asia/Kolkata')).format(java.time.format.DateTimeFormatter.ofPattern('dd MMM yyyy HH:mm')) } catch (Exception e) { '?' } }",
        "def why = (binding.hasVariable('reason') && reason) ? reason.toString() : 'closed'",
        "def facts = 'ISSUE: automation \\'' + (p.automationName ?: p.automationId ?: '?') + '\\' (' + (p.automationId ?: '') + '), node ' + (p.nodeId ?: '?') + ', error class ' + (p.exceptionClass ?: p.errorClass ?: '?') + ', error: ' + ((p.sampleErrorMessage ?: '') as String).take(800) + '; ' + (p.totalCount ?: 0) + ' failures from ' + fmt(p.firstSeen) + ' to ' + fmt(p.lastSeen) + '; state ' + (p.state ?: '') + (p.suppressionType ? (' (' + p.suppressionType + ')') : '') + '; capture reason: ' + why + '.'",
        "def keep = [id: I.id, automationId: p.automationId, automationName: p.automationName, fingerprint: p.fingerprint, nodeId: p.nodeId, sampleErrorMessage: ((p.sampleErrorMessage ?: '') as String).take(500), expected: (p.suppressionType ?: '') == 'expected']",
        "return [ok: true, channel: P.channelId.toString(), threadTs: p.slackRootTs.toString(), facts: facts, issueJson: JsonOutput.toJson(keep), message: '', automationId: (p.automationId ?: '__none__').toString(), fingerprint: (p.fingerprint ?: '__none__').toString(), issueKey: I.id.toString()]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });

    if (eq(ctx.result.ok, true)) {
      const thread = op("slack", "slack_list_conversations_replies", { channel: ctx.result.channel, ts: ctx.result.threadTs, limit: 1000 }, { connectionId: SLACK });
      // The approved entry already saved for this failure: a capture that adds nothing new to it is not posted for review again
      const existing = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
        object_type: "sentinel_debug_knowledge",
        numberOfRecordsToFetch: "MULTIPLE",
        triggerInputCondition: and(eq("properties_active", true), or(and(eq("properties_automationId", ctx.result.automationId), eq("properties_fingerprint", ctx.result.fingerprint)), eq("properties_issueId", ctx.result.issueKey))),
        page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
      });
      const tx = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
        input: { type: "object", properties: { messages: { type: "array", title: "Messages", items: { type: "object" } }, facts: { type: "string", title: "Facts" }, existing: { type: "array", title: "Existing", items: { type: "object" } } } },
        output: { type: "object", additionalProperties: false, properties: { query: { type: "string", title: "Query" }, humanLines: { type: "integer", title: "Human Lines" }, humanText: { type: "string", title: "Human Text" }, humanLinesJson: { type: "string", title: "Human Lines Json" }, existingId: { type: "string", title: "Existing Id" }, existingAt: { type: "integer", title: "Existing At" } }, required: ["query", "humanLines", "humanText", "humanLinesJson", "existingId", "existingAt"] },
        parameters: { messages: thread.messages, facts: ctx.result.facts, existing: existing.objects },
        code: [
          "def M = (binding.hasVariable('messages') && messages instanceof List) ? messages : []",
          // masking: credentials and personal data
          "def MASK = { String x -> if (!x) return x",
          "  x = x.replaceAll(/(?i)bearer\\s+[A-Za-z0-9._~+\\/=-]{8,}/, 'Bearer ***')",
          "  x = x.replaceAll(/eyJ[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+/, '***')",
          "  x = x.replaceAll(/(?i)(token|password|passwd|secret|api[_-]?key|cookie|authorization|client[_-]?secret)([\\s:=\"']+)(?!bearer\\b)[^\\s\"',}]{6,}/, '$1$2***')",
          "  x = x.replaceAll(/\\b(sk[-_]|xox[abprs]-|ghp_|AKIA)[A-Za-z0-9_-]{8,}/, '***')",
          "  x = x.replaceAll(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}/, '***@***')",
          "  x = x.replaceAll(/(?<![\\w.-])\\+?\\d[\\d\\s-]{8,}\\d(?![\\w.-])/, '***')",
          "  x }",
          // Only what people wrote goes to the extractor: Sentinel posts, button clicks and review messages are left out so they can never become knowledge
          "def H = M.findAll { it instanceof Map && it.text && !(it.bot_id || it.user == 'U0CLTELV78D' || it.subtype == 'bot_message' || it.subtype == 'channel_join') }",
          "def lines = H.collect { m -> '[<@' + (m.user ?: '?') + '>] ' + MASK(m.text.toString()).take(3000) }",
          "def stamped = H.collect { m -> [ts: (m.ts ?: '0').toString(), text: MASK(m.text.toString()).take(3000)] }",
          "def humans = lines.size()",
          "def body = lines.join('\\n')",
          "if (body.length() > 40000) body = body.take(8000) + '\\n[... middle of thread trimmed ...]\\n' + body.substring(body.length() - 30000)",
          "def E = (binding.hasVariable('existing') && existing instanceof List && existing && existing[0] instanceof Map) ? existing[0] : null",
          "def ep = E ? (E.properties ?: [:]) : [:]",
          "def ex = E ? ('root cause: ' + (ep.rootCause ?: '') + ' | fix: ' + (ep.fix ?: '') + ' | resolution: ' + (ep.resolution ?: '') + (ep.ticket ? (' | ticket: ' + ep.ticket) : '') + ' | evidence: ' + (ep.evidenceLabel ?: '')) : 'none'",
          "return [query: facts + '\\nEXISTING KNOWLEDGE: ' + ex + '\\nTHREAD:\\n' + (body ?: '(no messages from people)'), humanLines: humans, humanText: body, humanLinesJson: groovy.json.JsonOutput.toJson(stamped), existingId: (E?.id ?: '').toString(), existingAt: (ep.capturedAt instanceof Number) ? (ep.capturedAt as Long) : 0L]",
        ].join("\n"),
        compile_static: false, captureStdOutput: false,
      });
      const ans = op("ai_agents_by_unifyapps", "ai_agents_by_unifyapps_invoke_agent", {
        parameters: { aiAgentId: EXTRACTOR, userQuery: tx.result.query, skipApprovalBeforeToolExecution: true },
      });
      const plan = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
        input: { type: "object", properties: {
          responses: { type: "array", title: "Responses", items: { type: "object" } }, issueJson: { type: "string", title: "Issue Json" }, humanLines: { type: "integer", title: "Human Lines" },
          channel: { type: "string", title: "Channel" }, threadTs: { type: "string", title: "Thread Ts" }, reason: { type: "string", title: "Reason" },
          humanText: { type: "string", title: "Human Text" }, existingId: { type: "string", title: "Existing Id" },
          humanLinesJson: { type: "string", title: "Human Lines Json" }, existingAt: { type: "integer", title: "Existing At" },
        } },
        output: { type: "object", additionalProperties: false, properties: {
          complete: { type: "boolean", title: "Complete" }, record: { type: "object", title: "Record" }, issueKey: { type: "string", title: "Issue Key" },
          reviewText: { type: "string", title: "Review Text" }, gapText: { type: "string", title: "Gap Text" }, outcome: { type: "string", title: "Outcome" },
          capturedAt: { type: "integer", title: "Captured At" },
        }, required: ["complete", "record", "issueKey", "reviewText", "gapText", "outcome", "capturedAt"] },
        parameters: { responses: ans.agentResponses, issueJson: ctx.result.issueJson, humanLines: tx.result.humanLines, channel: ctx.result.channel, threadTs: ctx.result.threadTs, reason: t.reason, humanText: tx.result.humanText, existingId: tx.result.existingId, humanLinesJson: tx.result.humanLinesJson, existingAt: tx.result.existingAt },
        code: [
          "import groovy.json.JsonSlurper",
          // masking: credentials and personal data
          "def MASK = { String x -> if (!x) return x",
          "  x = x.replaceAll(/(?i)bearer\\s+[A-Za-z0-9._~+\\/=-]{8,}/, 'Bearer ***')",
          "  x = x.replaceAll(/eyJ[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+/, '***')",
          "  x = x.replaceAll(/(?i)(token|password|passwd|secret|api[_-]?key|cookie|authorization|client[_-]?secret)([\\s:=\"']+)(?!bearer\\b)[^\\s\"',}]{6,}/, '$1$2***')",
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
          "X = PARSE(src, 'hasRca') ?: PARSE(REPAIR(src), 'hasRca')",
          "def I = new JsonSlurper().parseText(issueJson ?: '{}')",
          "def s = { k -> MASK((X[k] ?: '').toString()).take(600) }",
          "def humans = (binding.hasVariable('humanLines') && humanLines instanceof Number) ? (humanLines as int) : 0",
          "def expected = I.expected == true",
          "def why = (binding.hasVariable('reason') && reason) ? reason.toString() : 'closed'",
          "// Only what people wrote counts: a thread with no human message never becomes knowledge (Sentinel must not confirm itself)",
          "// An expected failure needs a reason, not a solution",
          // Grounding: each quote must appear in what one person wrote (words only, punctuation ignored), or the entry is thrown away
          "def norm = { v -> (v ?: '').toString().toLowerCase().replaceAll('&gt;', ' ').replaceAll('&lt;', ' ').replaceAll('&amp;', ' ').replaceAll(/[^a-z0-9]+/, ' ').trim() }",
          "def HL = []; try { HL = new JsonSlurper().parseText(binding.hasVariable('humanLinesJson') && humanLinesJson ? humanLinesJson : '[]') } catch (Exception e) { HL = [] }",
          "def lineOf = { q -> def n = norm(q); (n.length() >= 8) ? HL.find { it instanceof Map && norm(it.text).contains(n) } : null }",
          "def tsMs = { L -> try { (new BigDecimal(L.ts.toString()) * 1000).longValue() } catch (Exception e) { 0L } }",
          "def noneNeeded = X.resolution == 'Expected' && (X.fix ?: '').toString().toLowerCase().startsWith('none needed')",
          "def rcLine = X.hasRca == true ? lineOf(X.rootCauseQuote) : null",
          "def fixLine = (X.hasSolution == true && !expected && !noneNeeded) ? lineOf(X.fixQuote) : null",
          "def rcOk = rcLine != null",
          "def fixOk = expected || (X.hasSolution == true && (noneNeeded || fixLine != null))",
          "def ungrounded = (X.hasRca == true && !rcOk) || (X.hasSolution == true && !fixOk)",
          "def hasExisting = binding.hasVariable('existingId') && existingId",
          "def exAt = (binding.hasVariable('existingAt') && existingAt instanceof Number) ? (existingAt as long) : 0L",
          "def complete = !ungrounded && humans > 0 && rcOk && fixOk && s('rootCause')",
          "// Nothing new since the approved entry: every quoted line was written before that entry was captured, or the extractor says nothing changed",
          "def newest = [rcLine, fixLine].findAll { it != null }.collect { tsMs(it) }.max() ?: 0L",
          "def stale = hasExisting && exAt > 0 && newest > 0 && newest <= exAt",
          "def unchanged = hasExisting && !ungrounded && (stale || X.newInfo == false || !complete)",
          "if (unchanged) complete = false",
          "def now = System.currentTimeMillis()",
          "def labels = ['Confirmed','Likely','Hypothesis','Unknown']; def res = ['Verified','Fix applied, not verified','Fix pending','Recurred','Expected','Unknown']; def cl = ['access_context','missing_stale_config','payload_capacity','other']",
          "def rec = [scope: 'automation', automationId: I.automationId, automationName: I.automationName, fingerprint: I.fingerprint, issueId: I.id, nodeId: I.nodeId,",
          "  errorSignature: s('errorSignature') ?: MASK((I.sampleErrorMessage ?: '').toString()).take(200), symptom: s('symptom'), rootCause: s('rootCause'),",
          "  evidenceLabel: (s('evidenceLabel') in labels) ? s('evidenceLabel') : 'Unknown', howFound: s('howFound'), fix: s('fix') ?: (expected ? 'None needed (expected behaviour)' : ''),",
          "  resolution: expected ? 'Expected' : ((s('resolution') in res) ? s('resolution') : 'Unknown'), ownerTeam: s('ownerTeam'), ticket: s('ticket'), cluster: (s('cluster') in cl) ? s('cluster') : 'other',",
          "  sourceType: 'sentinel_thread', sourceUrl: 'slack:' + channel + '/' + threadTs, slackChannelId: channel, slackThreadTs: threadTs,",
          "  capturedAt: now, capturedBy: 'knowledge-capture (' + why + ')', active: false, reviewStatus: 'pending', reviewDueAt: now + 3600000L]",
          "rec = rec.findAll { k, v -> v != null && v != '' }",
          "def c = { v -> (v ?: '').toString().take(300).replaceAll(/(?<![<@A-Za-z0-9])(U[A-Z0-9]{8,})(?![A-Za-z0-9>])/, '<@$1>') }",
          "def review = ':books: *Knowledge captured from this thread — please review*\\n' +",
          "  '• *Root cause:* ' + c(rec.rootCause) + ' _(' + rec.evidenceLabel + ')_\\n' +",
          "  '• *Solution:* ' + (c(rec.fix) ?: '-') + '\\n' +",
          "  '• *Resolution:* ' + rec.resolution + (rec.ownerTeam ? ('\\n• *Owner:* ' + c(rec.ownerTeam)) : '') + (rec.ticket ? ('\\n• *Ticket:* ' + c(rec.ticket)) : '') + (rec.howFound ? ('\\n• *How it was found:* ' + c(rec.howFound)) : '') + '\\n'",
          "review = review.take(2700) + 'Approve or Reject below, or tag @Sentinel with a correction. If no one answers within 1 hour I will auto-approve it.'",
          "def missing = humans == 0 ? (expected ? 'why this is expected' : 'the root cause and the solution') : (s('missing') ?: ([X.hasRca == true ? null : (expected ? 'why this is expected' : 'the root cause'), (X.hasSolution == true || expected) ? null : 'the solution'].findAll { it }.join(' and ') ?: 'the root cause and the solution'))",
          "def lead = why == 'eta' ? 'The ETA for this has passed.' : (why == 'answer' ? 'Thanks, but I still could not find everything I need.' : 'This Issue is closed.')",
          "def how = expected ? 'tag @Sentinel in this thread with why this failure is expected (e.g. by design, a known client-side condition).' : 'tag @Sentinel in this thread with what caused it and what fixed it (or will fix it).'",
          "def gap = lead + ' To close the gap for next time, please add *' + missing + '*: ' + how + ' I will save it as knowledge for future debugging.'",
          "// extract_failed: the extractor gave no usable JSON; say nothing in the thread (a person may just have answered)",
          "def outcome = complete ? 'captured' : (unchanged ? 'unchanged' : (ungrounded ? 'ungrounded' : ((X || humans == 0) ? 'gap' : 'extract_failed')))",
          "return [complete: complete as boolean, record: complete ? rec : [:], issueKey: (I.id ?: '__none__').toString(), reviewText: review, gapText: gap, outcome: outcome, capturedAt: now]",
        ].join("\n"),
        compile_static: false, captureStdOutput: false,
      });

      if (eq(plan.result.complete, true)) {
        // A newer capture for this Issue replaces any entry still waiting for review
        op("storage_by_unifyapps", "storage_by_unifyapps_update_records", {
          object_type: "sentinel_debug_knowledge",
          numberOfRecordsToUpdate: "MULTIPLE",
          triggerInputCondition: and(eq("properties_issueId", plan.result.issueKey), eq("properties_reviewStatus", "pending")),
          updateFields: [{ fieldName: "properties.reviewStatus", actionType: "SET", setValue: "superseded" }],
          page: { limit: 20, offset: 0 },
        }, { onError: "CONTINUE" });
        const kr = op("storage_by_unifyapps", "storage_by_unifyapps_create_record", { object_type: "sentinel_debug_knowledge", record: plan.result.record });
        // Two captures can run at once (Fixed button + an @Sentinel answer): the newest pending entry wins
        op("storage_by_unifyapps", "storage_by_unifyapps_update_records", {
          object_type: "sentinel_debug_knowledge",
          numberOfRecordsToUpdate: "MULTIPLE",
          triggerInputCondition: and(eq("properties_issueId", plan.result.issueKey), eq("properties_reviewStatus", "pending"), lt("properties_capturedAt", plan.result.capturedAt)),
          updateFields: [{ fieldName: "properties.reviewStatus", actionType: "SET", setValue: "superseded" }],
          page: { limit: 20, offset: 0 },
        }, { onError: "CONTINUE" });
        const posted = op("slack", "slack_post_message_custom_block_kit", {
          channel: ctx.result.channel,
          thread_ts: ctx.result.threadTs,
          text: "Knowledge captured from this thread — please review",
          blockInputType: "blockList",
          unfurl_links: false,
          unfurl_media: false,
          blocks: [
            { type: "section", text: { type: "mrkdwn", text: plan.result.reviewText } },
            { type: "actions", block_id: "sentinel_knowledge_review", elements: [
              { type: "button", text: { type: "plain_text", text: "Approve", emoji: true }, action_id: `${BUTTONS}_8`, value: kr.id, style: "primary" },
              { type: "button", text: { type: "plain_text", text: "Reject", emoji: true }, action_id: `${BUTTONS}_9`, value: kr.id },
            ] },
          ],
        }, { connectionId: SLACK, onError: "CONTINUE" });
        if (missing(posted.ts)) {
          // Nobody saw it, so it must never be auto-approved
          op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
            object_type: "sentinel_debug_knowledge",
            recordId: kr.id,
            updateFields: [
              { fieldName: "properties.reviewStatus", actionType: "SET", setValue: "rejected" },
              { fieldName: "properties.reviewedBy", actionType: "SET", setValue: "system: review post to Slack failed" },
            ],
          });
          return { outcome: "post_failed", knowledgeId: kr.id, message: "Captured but the review post failed; entry rejected so it is never auto-approved." };
        }
        op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
          object_type: "sentinel_debug_knowledge",
          recordId: kr.id,
          updateFields: [{ fieldName: "properties.reviewMessageTs", actionType: "SET", setValue: posted.ts }],
        }, { onError: "CONTINUE" });
        op("storage_by_unifyapps", "storage_by_unifyapps_create_record", {
          object_type: "sentinel_slack_post",
          record: { channelId: ctx.result.channel, ts: posted.ts, threadTs: ctx.result.threadTs, kind: "knowledge_review", issueId: plan.result.issueKey, postedBy: "knowledge", postedAt: RUN.currentTime, text: "knowledge review" },
        }, { onError: "CONTINUE" });
        return { outcome: "captured", knowledgeId: kr.id, message: "Captured; review requested in the thread." };
      } else {
        if (eq(plan.result.outcome, "gap")) {
          const asked = op("slack", "slack_post_message_in_channel", { channel: ctx.result.channel, messageType: "text", thread_ts: ctx.result.threadTs, text: plan.result.gapText, unfurl_links: false, unfurl_media: false },
            { connectionId: SLACK, onError: "CONTINUE" });
          op("storage_by_unifyapps", "storage_by_unifyapps_create_record", {
            object_type: "sentinel_slack_post",
            record: { channelId: ctx.result.channel, ts: asked.ts, threadTs: ctx.result.threadTs, kind: "knowledge_ask", issueId: plan.result.issueKey, postedBy: "knowledge", postedAt: RUN.currentTime, text: "knowledge gap ask" },
          }, { onError: "CONTINUE" });
          return { outcome: "gap", knowledgeId: "", message: plan.result.gapText };
        }
        if (eq(plan.result.outcome, "unchanged")) {
          return { outcome: "unchanged", knowledgeId: tx.result.existingId, message: "Nothing new: this matches the approved knowledge entry already saved for this failure, so no review was posted." };
        }
        if (eq(plan.result.outcome, "ungrounded")) {
          return { outcome: "ungrounded", knowledgeId: "", message: "The extracted root cause or fix could not be matched word for word to what people wrote in the thread, so nothing was saved or posted." };
        }
        return { outcome: plan.result.outcome, knowledgeId: "", message: "The extractor gave no usable answer; nothing was posted." };
      }
    }
    return { outcome: "skipped", knowledgeId: "", message: ctx.result.message };
  },
);
