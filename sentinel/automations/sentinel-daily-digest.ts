import { and, automation, eq, isIn, lt, op, RUN, schedule, stop } from "@ua/automations";

const SLACK = "6b07126be1098f3f51e57be4";

// Once a day (09:40 IST) one top-level message in the Sentinel channel, replacing the
// "still failing while marked expected" thread posts the grouper used to make every 5 failures:
// 1. Issues marked Expected that failed again in the last 24 h (with the thread link).
// 2. "Tracked / being fixed" Issues whose ETA has passed and no one has confirmed the fix.
// 3. Debugs run and knowledge entries captured / approved / auto-approved / rejected in the last 24 h.
// Reads only; the one write is the Slack post and its sentinel_slack_post record.
export default automation(
  {
    name: "sentinel · daily-digest",
    description: "Sentinel daily digest (09:40 IST): one top-level message in the Sentinel channel listing Expected Issues still failing, ETA-passed threads not confirmed fixed, and the debugs and knowledge updates of the last 24 hours. Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: schedule({ cron: "EXPRESSION", expression: "40 9 * * *", timezone: "Asia/Calcutta" }),
  },
  () => {
    const cfg = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_config",
      numberOfRecordsToFetch: "MULTIPLE",
      page: { paginateBy: "OFFSET", limit: 100, offset: 0 },
    });
    const expected = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_issue",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: and(eq("properties_state", "suppressed"), eq("properties_suppressionType", "expected")),
      sortBy: [{ field: "properties_lastSeen", order: "DESC" }],
      page: { paginateBy: "OFFSET", limit: 100, offset: 0 },
    });
    const late = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_issue",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: and(eq("properties_state", "suppressed"), eq("properties_suppressionType", "eta"), lt("properties_suppressedUntil", RUN.currentTime)),
      sortBy: [{ field: "properties_suppressedUntil", order: "ASC" }],
      page: { paginateBy: "OFFSET", limit: 50, offset: 0 },
    });
    // Newest first; the code keeps only the last 24 h
    const runs = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_failed_run",
      numberOfRecordsToFetch: "MULTIPLE",
      sortBy: [{ field: "properties_endTime", order: "DESC" }],
      page: { paginateBy: "OFFSET", limit: 1000, offset: 0 },
    });
    const diags = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_slack_post",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("properties_kind", "diagnosis"),
      sortBy: [{ field: "properties_postedAt", order: "DESC" }],
      page: { paginateBy: "OFFSET", limit: 100, offset: 0 },
    });
    const kcap = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_debug_knowledge",
      numberOfRecordsToFetch: "MULTIPLE",
      sortBy: [{ field: "properties_capturedAt", order: "DESC" }],
      page: { paginateBy: "OFFSET", limit: 100, offset: 0 },
    });
    const krev = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_debug_knowledge",
      numberOfRecordsToFetch: "MULTIPLE",
      sortBy: [{ field: "properties_reviewedAt", order: "DESC" }],
      page: { paginateBy: "OFFSET", limit: 100, offset: 0 },
    });

    // Automation names: the Issue's automationName is often empty, so look them up in the registry (as the poster does)
    const ids = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {
        expected: { type: "array", title: "Expected", items: { type: "object" } },
        late: { type: "array", title: "Late", items: { type: "object" } },
      } },
      output: { type: "object", additionalProperties: false, properties: {
        automationIds: { type: "array", title: "Automation Ids", items: { type: "string" } },
      }, required: ["automationIds"] },
      parameters: { expected: expected.objects, late: late.objects },
      code: [
        "def L = { n -> (binding.hasVariable(n) && binding.getVariable(n) instanceof List) ? binding.getVariable(n).findAll { it instanceof Map } : [] }",
        "def ids = (L('expected') + L('late')).collect { r -> ((r.properties ?: [:]).automationId ?: '').toString() }.findAll { it }.unique()",
        "if (!ids) ids = ['__none__']",
        "return [automationIds: ids]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });
    const reg = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_workflow_registry",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: isIn("properties_automationId", ids.result.automationIds),
      page: { paginateBy: "OFFSET", limit: 200, offset: 0 },
    });

    const msg = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {
        cfg: { type: "array", title: "Config", items: { type: "object" } },
        expected: { type: "array", title: "Expected", items: { type: "object" } },
        late: { type: "array", title: "Late", items: { type: "object" } },
        runs: { type: "array", title: "Runs", items: { type: "object" } },
        diags: { type: "array", title: "Diagnoses", items: { type: "object" } },
        kcap: { type: "array", title: "Knowledge Captured", items: { type: "object" } },
        krev: { type: "array", title: "Knowledge Reviewed", items: { type: "object" } },
        reg: { type: "array", title: "Registry", items: { type: "object" } },
      } },
      output: { type: "object", additionalProperties: false, properties: {
        ok: { type: "boolean", title: "Ok" }, channel: { type: "string", title: "Channel" },
        text: { type: "string", title: "Text" }, summary: { type: "string", title: "Summary" }, now: { type: "integer", title: "Now" },
      }, required: ["ok", "channel", "text", "summary", "now"] },
      parameters: { cfg: cfg.objects, expected: expected.objects, late: late.objects, runs: runs.objects, diags: diags.objects, kcap: kcap.objects, krev: krev.objects, reg: reg.objects },
      code: [
        "def L = { n -> (binding.hasVariable(n) && binding.getVariable(n) instanceof List) ? binding.getVariable(n).findAll { it instanceof Map } : [] }",
        "def P = { r -> (r.properties ?: [:]) as Map }",
        "def num = { v -> try { (v ?: 0) as Long } catch (Exception e) { 0L } }",
        "def now = System.currentTimeMillis(), dayAgo = now - 24L * 3600000L",
        "def zone = java.time.ZoneId.of('Asia/Kolkata')",
        "def fmt = { v -> try { java.time.Instant.ofEpochMilli(v as Long).atZone(zone).format(java.time.format.DateTimeFormatter.ofPattern('d MMM')) } catch (Exception e) { '' } }",
        "def cfgMap = [:]; L('cfg').each { r -> def p = P(r); if (p.key) cfgMap[p.key.toString()] = p.value }",
        "def channel = (cfgMap.slackChannelId ?: 'C0CKNN7U4M9').toString()",
        // Hard rule: never post in #tekion-delivery
        "if (channel == 'C0A1EPNSLJ1') channel = 'C0CKNN7U4M9'",
        "def esc = { s -> (s ?: '').toString().replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('|', '/') }",
        "def names = [:]; L('reg').each { r -> def p = P(r); if (p.automationId && p.name) names[p.automationId.toString()] = p.name.toString() }",
        "def link = { r -> def p = P(r); def name = esc(p.automationName ?: names[(p.automationId ?: '').toString()] ?: ('automation ' + (p.automationId ?: '?'))).take(80)",
        "  def ch = (p.slackChannelId ?: channel).toString(), ts = (p.slackRootTs ?: '').toString()",
        "  def url = p.slackPermalink ? p.slackPermalink.toString() : (ts ? ('https://unifyapps.slack.com/archives/' + ch + '/p' + ts.replace('.', '')) : '')",
        "  def lbl = url ? ('<' + url + '|' + name + '>') : name",
        // what failed: error code + a short error message, so two Issues of one automation can be told apart
        "  def code = (p.exceptionClass ?: '').toString().replace('_', ' ')",
        "  def em = (p.sampleErrorMessage ?: '').toString().replaceAll(/\\s+/, ' ').trim()",
        "  if (em.size() > 70) em = em.take(67) + '...'",
        "  lbl + (code ? (' · ' + esc(code)) : '') + (em ? (' _' + esc(em).replace('_', ' ') + '_') : '') }",
        "def plural = { n, w -> n + ' ' + w + (n == 1 ? '' : 's') }",
        "def MAX = 8",
        "def more = { list -> list.size() > MAX ? ['• _+' + (list.size() - MAX) + ' more_'] : [] }",
        // failures in the last 24 h per Issue (runs are newest first)
        "def per = [:]; for (r in L('runs')) { def p = P(r); def t = num(p.endTime ?: p.ingestedAt); if (t < dayAgo) break; def k = (p.issueId ?: '').toString(); if (k) per[k] = (per[k] ?: 0) + 1 }",
        "def lines = []; def counts = [:]",
        // 1. Expected and still failing
        "def exp = L('expected').collect { r -> [r: r, n: (per[r.id.toString()] ?: 0) as int] }.findAll { it.n > 0 || num(P(it.r).lastSeen) >= dayAgo }.sort { -it.n }",
        "counts.expected = exp.size()",
        "if (exp) {",
        "  lines << ('*:mute: Marked expected, still failing (' + exp.size() + ')*')",
        "  exp.take(MAX).each { e -> def p = P(e.r); lines << ('• ' + link(e.r) + ': ' + (e.n > 0 ? plural(e.n, 'failure') + ' in 24 h' : 'failed in the last 24 h') + ', ' + num(p.countSinceLastAck) + ' since marked expected' + (p.lastAckAt ? (' on ' + fmt(p.lastAckAt)) : '')) }",
        "  lines.addAll(more(exp)); lines << ''",
        "}",
        // 2. ETA passed, fix not confirmed
        "def lt8 = L('late').findAll { num(P(it).suppressedUntil) > 0 && num(P(it).suppressedUntil) < now }",
        "counts.eta = lt8.size()",
        "if (lt8) {",
        "  lines << ('*:alarm_clock: ETA passed, fix not confirmed (' + lt8.size() + ')*')",
        "  lt8.take(MAX).each { r -> def p = P(r); def eta = num(p.suppressedUntil); def d = Math.max(0L, (long) ((now - eta) / 86400000L))",
        "    def f = num(p.etaFollowupCount); def s = num(p.countSinceLastAck)",
        "    lines << ('• ' + link(r) + ': ETA ' + fmt(eta) + ' (' + (d == 0 ? 'today' : plural(d, 'day') + ' ago') + ')' + (f > 0 ? (', ' + plural(f, 'follow-up') + ' sent') : '') + (s > 0 ? (', ' + plural(s, 'failure') + ' since') : '') + (p.lastAckBy ==~ /U[A-Z0-9]{6,}/ ? (', set by <@' + p.lastAckBy + '>') : '')) }",
        "  lines.addAll(more(lt8)); lines << ''",
        "}",
        // 3. Debugs and knowledge
        "def dg = L('diags').findAll { num(P(it).postedAt) >= dayAgo }",
        "def dgIssues = dg.collect { (P(it).issueId ?: '').toString() }.findAll { it }.unique().size()",
        "def cap = L('kcap').findAll { num(P(it).capturedAt) >= dayAgo }",
        "def rev = L('krev').findAll { num(P(it).reviewedAt) >= dayAgo }",
        "def by = { list, s -> list.count { (P(it).reviewStatus ?: '').toString() == s } as int }",
        "def src = cap.groupBy { (P(it).sourceType ?: 'other').toString() }.collect { k, v -> v.size() + ' from ' + ['sentinel_thread': 'Sentinel threads', 'delivery_thread': '#tekion-delivery', 'diagnosis': 'debugs', 'manual': 'manual entry', 'field_guide': 'field guide'].get(k, k) }",
        "def ap = by(rev, 'approved'), aa = by(rev, 'auto_approved'), rj = by(rev, 'rejected'), pend = by(cap, 'pending')",
        "counts.debugs = dg.size(); counts.knowledge = cap.size() + rev.size()",
        "if (dg || cap || rev) {",
        "  lines << '*:mag: Debugs and knowledge (24 h)*'",
        "  lines << ('• Debugs run: ' + dg.size() + (dg ? (' on ' + plural(dgIssues, 'issue')) : ''))",
        "  lines << ('• Knowledge captured: ' + cap.size() + (src ? (' (' + src.join(', ') + ')') : '') + (pend ? (', ' + pend + ' still waiting for review') : ''))",
        "  lines << ('• Knowledge reviewed: ' + ap + ' approved, ' + aa + ' auto-approved, ' + rj + ' rejected')",
        "  lines << ''",
        "}",
        "def head = ':newspaper: *Sentinel daily digest* · ' + fmt(now) + ' (last 24 h)'",
        "def body = lines ? lines.join('\\n').trim() : ':white_check_mark: All clear: nothing marked expected failed, no ETA has passed, and no debugs or knowledge updates in the last 24 h.'",
        "def tail = (exp || lt8) ? '\\n\\n_Open a thread to act: *Fixed* if it is fixed, tag @Sentinel with a new date, or *Debug* to look again._' : ''",
        "def summary = 'Sentinel daily digest: ' + counts.expected + ' expected still failing, ' + counts.eta + ' ETA passed, ' + dg.size() + ' debugs, ' + cap.size() + ' knowledge captured'",
        "def text = head + '\\n\\n' + body + tail",
        "if (text.size() > 2900) text = text.take(2850).replaceFirst(/\\n[^\\n]*$/, '') + '\\n_(cut to fit Slack; see the threads for the rest)_'",
        "return [ok: true, channel: channel, text: text, summary: summary, now: now]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });

    const posted = op("slack", "slack_post_message_custom_block_kit", {
      channel: msg.result.channel,
      text: msg.result.summary,
      blockInputType: "blockList",
      unfurl_links: false,
      unfurl_media: false,
      blocks: [{ type: "section", text: { type: "mrkdwn", text: msg.result.text } }],
    }, { connectionId: SLACK });
    op("storage_by_unifyapps", "storage_by_unifyapps_create_record", {
      object_type: "sentinel_slack_post",
      record: { channelId: msg.result.channel, ts: posted.ts, threadTs: "", kind: "digest", issueId: "", postedBy: "digest", postedAt: msg.result.now, text: "daily digest" },
    }, { onError: "CONTINUE" });
    stop();
  },
);
