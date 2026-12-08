import { and, automation, each, eq, lt, missing, op, or, RUN, schedule, stop } from "@ua/automations";

const KNOWLEDGE_REVIEW = "6b17d3f5ac74c801b7226027";
const SLACK = "6b07126be1098f3f51e57be4";
const BUTTONS = "6b07c40fe61cdd44b6fbaf40"; // button-handler: _5 Fixed, _3 Being worked on

// Every 10 minutes:
// 1. A knowledge entry nobody reviewed within 1 hour is auto-approved (and the thread is told).
// 2. An Issue whose "being worked on" ETA has passed (and has not failed again, else the grouper escalates it)
//    gets a follow-up in its thread: "is it fixed?" with Fixed / Need more time, reminded daily, at most 3 times.
export default automation(
  {
    name: "sentinel · knowledge-sweeper",
    description: "Sentinel knowledge sweeper (every 10 min): auto-approves knowledge entries with no review after 1 hour, and follows up in the thread once a \"being worked on\" ETA has passed (is it fixed? daily reminder, max 3). Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: schedule({ cron: "INTERVAL", sequential: true, interval: 10, frequency: "MINUTES" }),
  },
  () => {
    // 1. Reviews that ran out of time
    const due = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_debug_knowledge",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: and(eq("properties_reviewStatus", "pending"), lt("properties_reviewDueAt", RUN.currentTime)),
      page: { paginateBy: "OFFSET", limit: 20, offset: 0 },
    });
    for (const k of each(due.objects)) {
      op("callables", "callables_call_automation", { automationId: KNOWLEDGE_REVIEW, version: "-1", synchronous: true,
        parameters: { knowledgeId: k.id, decision: "auto", actorSlackId: "" } }, { onError: "CONTINUE" });
    }

    // 2. "Being worked on" ETAs that have passed with no new answer: ask the person who set it whether it is fixed.
    //    First ask when the ETA passes, then a reminder every 24 h, at most 3 asks (the last one also tags @tekion-product).
    //    A Fixed click starts knowledge capture, so the RCA is asked for there, not here.
    const clock = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {} },
      output: { type: "object", additionalProperties: false, properties: { dayAgo: { type: "integer", title: "Day Ago" } }, required: ["dayAgo"] },
      parameters: {},
      code: "return [dayAgo: System.currentTimeMillis() - 24L * 3600000L]",
      compile_static: false, captureStdOutput: false,
    });
    const late = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_issue",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: and(
        eq("properties_state", "suppressed"), eq("properties_suppressionType", "eta"), lt("properties_suppressedUntil", RUN.currentTime),
        or(missing("properties_etaFollowupCount"), lt("properties_etaFollowupCount", 3)),
        or(missing("properties_etaFollowupAt"), lt("properties_etaFollowupAt", clock.result.dayAgo)),
      ),
      page: { paginateBy: "OFFSET", limit: 10, offset: 0 },
    });
    for (const i of each(late.objects)) {
      const root = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
        object_type: "sentinel_slack_post",
        numberOfRecordsToFetch: "MULTIPLE",
        triggerInputCondition: eq("properties_ts", i.properties.slackRootTs),
        page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
      });
      const ask = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
        input: { type: "object", properties: { issue: { type: "object", title: "Issue" }, root: { type: "array", title: "Root", items: { type: "object" } } } },
        output: { type: "object", additionalProperties: false, properties: {
          ok: { type: "boolean", title: "Ok" }, channel: { type: "string", title: "Channel" }, threadTs: { type: "string", title: "Thread Ts" },
          text: { type: "string", title: "Text" }, count: { type: "integer", title: "Count" }, now: { type: "integer", title: "Now" },
        }, required: ["ok", "channel", "threadTs", "text", "count", "now"] },
        parameters: { issue: i, root: root.objects },
        code: [
          "def I = (binding.hasVariable('issue') && issue instanceof Map) ? issue : [:]",
          "def p = I.properties ?: [:]",
          "def P = (binding.hasVariable('root') && root instanceof List && root && root[0] instanceof Map) ? (root[0].properties ?: [:]) : [:]",
          "def now = System.currentTimeMillis()",
          "def num = { v -> try { (v ?: 0) as Long } catch (Exception e) { 0L } }",
          "def fmt = { v -> try { java.time.Instant.ofEpochMilli(v as Long).atZone(java.time.ZoneId.of('Asia/Kolkata')).format(java.time.format.DateTimeFormatter.ofPattern('d MMM')) } catch (Exception e) { '' } }",
          "def n = num(p.etaFollowupCount) as int",
          "if (!p.slackRootTs || !P.channelId) return [ok: false, channel: '', threadTs: '', text: '', count: n + 1, now: now]",
          "def eta = num(p.suppressedUntil), since = num(p.countSinceLastAck)",
          "def who = (p.lastAckBy ?: '').toString() ==~ /U[A-Z0-9]{6,}/ ? ('<@' + p.lastAckBy + '>') : '<!subteam^S0B23CF34HK>'",
          "def fails = since > 0 ? (since + ' failure' + (since == 1 ? '' : 's') + ' since it was marked being worked on.') : ('No failures since it was marked being worked on' + (p.lastAckAt ? (' on ' + fmt(p.lastAckAt)) : '') + '.')",
          "def days = Math.max(1L, (long) ((now - eta) / 86400000L))",
          "def t = n == 0 ? (':alarm_clock: The ETA for this (' + fmt(eta) + ') has passed. ' + fails + ' ' + who + ' is it fixed?')",
          "  : (':alarm_clock: Reminder: the ETA (' + fmt(eta) + ') passed ' + days + ' day' + (days == 1 ? '' : 's') + ' ago and no one has confirmed yet. ' + fails + ' ' + who + (n >= 2 && !who.contains('subteam') ? ' <!subteam^S0B23CF34HK>' : '') + ' is it fixed?')",
          "t += '\\nClick *Fixed* if it is, *Need more time* for 3 more days, or tag @Sentinel with a new date.'",
          "return [ok: true, channel: P.channelId.toString(), threadTs: p.slackRootTs.toString(), text: t, count: n + 1, now: now]",
        ].join("\n"),
        compile_static: false, captureStdOutput: false,
      });
      // Mark first so a slow run never asks twice
      op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
        object_type: "sentinel_issue",
        recordId: i.id,
        updateFields: [
          { fieldName: "properties.etaFollowupAt", actionType: "SET", setValue: `${ask.result.now}` },
          { fieldName: "properties.etaFollowupCount", actionType: "SET", setValue: `${ask.result.count}` },
        ],
      }, { onError: "CONTINUE" });
      if (eq(ask.result.ok, true)) {
        const q = op("slack", "slack_post_message_custom_block_kit", {
          channel: ask.result.channel,
          thread_ts: ask.result.threadTs,
          text: "ETA passed: is it fixed?",
          blockInputType: "blockList",
          unfurl_links: false,
          unfurl_media: false,
          blocks: [
            { type: "section", text: { type: "mrkdwn", text: ask.result.text } },
            { type: "actions", block_id: "sentinel_eta_followup", elements: [
              { type: "button", text: { type: "plain_text", text: "Fixed", emoji: true }, action_id: `${BUTTONS}_5`, value: i.id, style: "primary" },
              { type: "button", text: { type: "plain_text", text: "Need more time (+3 days)", emoji: true }, action_id: `${BUTTONS}_3`, value: i.id },
            ] },
          ],
        }, { connectionId: SLACK, onError: "CONTINUE" });
        op("storage_by_unifyapps", "storage_by_unifyapps_create_record", {
          object_type: "sentinel_slack_post",
          record: { channelId: ask.result.channel, ts: q.ts, threadTs: ask.result.threadTs, kind: "eta_followup", issueId: i.id, postedBy: "knowledge", postedAt: ask.result.now, text: "ETA follow-up" },
        }, { onError: "CONTINUE" });
      }
    }
    stop();
  },
);
