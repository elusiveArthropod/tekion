import { and, appEvent, automation, contains, eq, exists, missing, ne, op, stop, TRIGGER } from "@ua/automations";

const SLACK = "6b07126be1098f3f51e57be4";
const SENTRY = "e_6b07c410f61bef41ade9150b";
const BOT_USER = "U0CLTELV78D";

export default automation(
  {
    name: "sentinel · reply-handler",
    description: "Sentinel Flow B (replies): when a person tags @Sentinel in a reply inside a Sentinel thread in #sentinel-finance, hands the message to the Sentry agent with the Issue context and posts its answer back in the thread. Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: appEvent("slack", "slack_on_new_message", {
      triggerInputCondition: and(
        // The Slack app subscribes to app_mention only, so Slack sends an event just when someone tags @Sentinel
        // (message.channels / message.groups would create a run for every message in every channel the bot is in)
        eq(TRIGGER.event.type, "app_mention"),
        missing(TRIGGER.event.subtype),
        eq(TRIGGER.event.channel, "C0ALG4DKU72"),
        exists(TRIGGER.event.thread_ts),
        missing(TRIGGER.event.bot_id),
        ne(TRIGGER.event.user, BOT_USER),
        // Only when someone tags the bot: Slack writes a mention as <@U0CLTELV78D> in the text
        contains(TRIGGER.event.text, "<@U0CLTELV78D>"),
      ),
    }, { connectionId: SLACK }),
  },
  (t) => {
    // Which Issue is this thread about?
    const post = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_slack_post",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("properties_ts", t.event.thread_ts),
      page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
    });

    const byRoot = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_issue",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("properties_slackRootTs", t.event.thread_ts),
      page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
    });

    const ctx = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: { event: { type: "object", title: "Event" }, post: { type: "array", title: "Post", items: { type: "object" } }, byRoot: { type: "array", title: "By Root", items: { type: "object" } } } },
      output: { type: "object", additionalProperties: false, properties: {
        ours: { type: "boolean", title: "Ours" }, issueId: { type: "string", title: "Issue Id" }, query: { type: "string", title: "Query" }, session: { type: "string", title: "Session" },
        channel: { type: "string", title: "Channel" }, threadTs: { type: "string", title: "Thread Ts" }, messageTs: { type: "string", title: "Message Ts" }, user: { type: "string", title: "User" }, now: { type: "integer", title: "Now" },
      }, required: ["ours", "issueId", "query", "session", "channel", "threadTs", "messageTs", "user", "now"] },
      parameters: { event: t, post: post.objects, byRoot: byRoot.objects },
      code: [
        "def root = (binding.hasVariable('event') && event instanceof Map) ? event : [:]",
        "def ev = (root.event instanceof Map) ? root.event : root",
        "def P = (binding.hasVariable('post') && post instanceof List && post && post[0] instanceof Map) ? (post[0].properties ?: [:]) : [:]",
        "def issueId = (P.issueId ?: '').toString()",
        "if (!issueId && binding.hasVariable('byRoot') && byRoot instanceof List && byRoot && byRoot[0] instanceof Map) issueId = (byRoot[0].id ?: '').toString()",
        "def threadTs = (ev.thread_ts ?: '').toString()",
        "def user = (ev.user ?: '').toString()",
        "def text = (ev.text ?: '').toString().replace('<@U0CLTELV78D>', '').trim().take(2000)",
        "def q = '[Sentinel issue ' + issueId + ' | thread ' + threadTs + ' | from <@' + user + '>] ' + text",
        "// second guard against answering ourselves: never act on a bot's message, whatever the trigger condition says",
        "def fromBot = (ev.bot_id != null && ev.bot_id.toString()) || user == 'U0CLTELV78D' || (ev.subtype != null && ev.subtype.toString())",
        "return [ours: issueId.length() > 0 && !fromBot, issueId: issueId, query: q, session: 'sentinel-' + threadTs, channel: (ev.channel ?: 'C0ALG4DKU72').toString(), threadTs: threadTs, messageTs: (ev.ts ?: '').toString(), user: user, now: System.currentTimeMillis()]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });

    if (eq(ctx.result.ours, true)) {
      // Seen: eyes on the person's message
      op("slack", "slack_reactions_add", { channel: ctx.result.channel, timestamp: ctx.result.messageTs, name: "eyes" }, { connectionId: SLACK, onError: "CONTINUE" });
      // Ask Sentry
      const ans = op("ai_agents_by_unifyapps", "ai_agents_by_unifyapps_invoke_agent", {
        parameters: {
          aiAgentId: SENTRY,
          userQuery: ctx.result.query,
          sessionId: ctx.result.session,
          skipApprovalBeforeToolExecution: true,
        },
      });
      // Keep the final answer (the runtime also emits "Executing the tool ..." status lines)
      const last = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
        input: { type: "object", properties: { responses: { type: "array", title: "Responses", items: { type: "object" } } } },
        output: { type: "object", additionalProperties: false, properties: { text: { type: "string", title: "Text" } }, required: ["text"] },
        parameters: { responses: ans.agentResponses },
        code: [
          "def R = (binding.hasVariable('responses') && responses instanceof List) ? responses : []",
          "def texts = R.collect { (it instanceof Map && it.text != null) ? it.text.toString() : '' }.findAll { it }",
          "def real = texts.findAll { !(it =~ /^Executing the tool /) }",
          "return [text: (real ? real[-1] : (texts ? texts[-1] : 'Sentry gave no answer.')).take(3000)]",
        ].join("\n"),
        compile_static: false, captureStdOutput: false,
      });
      // Reply in the thread
      const reply = op("slack", "slack_post_message_in_channel", {
        channel: ctx.result.channel, messageType: "text", thread_ts: ctx.result.threadTs, unfurl_links: false, unfurl_media: false,
        text: last.result.text,
      }, { connectionId: SLACK });
      op("storage_by_unifyapps", "storage_by_unifyapps_create_record", {
        object_type: "sentinel_slack_post",
        record: { channelId: ctx.result.channel, ts: reply.ts, threadTs: ctx.result.threadTs, kind: "answer", issueId: ctx.result.issueId, postedBy: "agent", postedAt: ctx.result.now, text: last.result.text },
      }, { onError: "CONTINUE" });
      // Answered: check mark on the person's message
      op("slack", "slack_reactions_add", { channel: ctx.result.channel, timestamp: ctx.result.messageTs, name: "white_check_mark" }, { connectionId: SLACK, onError: "CONTINUE" });
    }
    stop();
  },
);
