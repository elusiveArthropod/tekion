import { and, automation, callable, eq, ne, op, or } from "@ua/automations";

const SLACK = "6b07126be1098f3f51e57be4";

// Applies a review decision to one pending knowledge row and says so in its thread.
// Called by the button-handler (Approve / Reject) and by the knowledge-sweeper
// (decision "auto" after one hour with no answer). Only a pending row can change.
export default automation(
  {
    name: "sentinel · knowledge-review",
    description: "Sentinel knowledge: approves, rejects or auto-approves one pending sentinel_debug_knowledge row. Approval switches the row on for the diagnoser and retires older rows for the same failure; the outcome is posted in the alert thread. Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: callable({
      setup: {
        type: "object",
        properties: {
          knowledgeId: { type: "string", title: "Knowledge Id" },
          decision: { type: "string", title: "Decision", description: "approve | reject | auto" },
          actorSlackId: { type: "string", title: "Actor Slack Id" },
        },
        required: ["knowledgeId", "decision"],
      },
      result: { type: "object", properties: { ok: { type: "boolean", title: "Ok" }, message: { type: "string", title: "Message" } } },
    }),
  },
  (t) => {
    const row = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_debug_knowledge",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("id", t.knowledgeId),
      page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
    });
    const plan = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {
        row: { type: "array", title: "Row", items: { type: "object" } },
        decision: { type: "string", title: "Decision" }, actorSlackId: { type: "string", title: "Actor" },
      } },
      output: { type: "object", additionalProperties: false, properties: {
        ok: { type: "boolean", title: "Ok" }, approve: { type: "boolean", title: "Approve" }, id: { type: "string", title: "Id" },
        status: { type: "string", title: "Status" }, active: { type: "string", title: "Active" }, reviewedBy: { type: "string", title: "Reviewed By" },
        now: { type: "integer", title: "Now" }, fpKey: { type: "string", title: "Fingerprint Key" }, issueKey: { type: "string", title: "Issue Key" }, autoKey: { type: "string", title: "Automation Key" },
        channel: { type: "string", title: "Channel" }, threadTs: { type: "string", title: "Thread Ts" }, hasThread: { type: "boolean", title: "Has Thread" },
        message: { type: "string", title: "Message" },
      }, required: ["ok", "approve", "id", "status", "active", "reviewedBy", "now", "fpKey", "issueKey", "autoKey", "channel", "threadTs", "hasThread", "message"] },
      parameters: { row: row.objects, decision: t.decision, actorSlackId: t.actorSlackId },
      code: [
        "def R = (binding.hasVariable('row') && row instanceof List && row && row[0] instanceof Map) ? row[0] : null",
        "def d = (binding.hasVariable('decision') && decision) ? decision.toString().toLowerCase() : ''",
        "def actor = (binding.hasVariable('actorSlackId') && actorSlackId) ? actorSlackId.toString() : ''",
        "def now = System.currentTimeMillis()",
        "def base = [ok: false, approve: false, id: '', status: '', active: 'false', reviewedBy: '', now: now, fpKey: '__none__', issueKey: '__none__', autoKey: '__none__', channel: '', threadTs: '', hasThread: false, message: '']",
        "if (R == null) { base.message = 'No knowledge row with that id.'; return base }",
        "def p = R.properties ?: [:]",
        "base.id = R.id.toString(); base.channel = (p.slackChannelId ?: '').toString(); base.threadTs = (p.slackThreadTs ?: '').toString(); base.hasThread = base.channel && base.threadTs",
        "if ((p.reviewStatus ?: '') != 'pending') { base.message = 'This knowledge entry is already ' + (p.reviewStatus ?: 'reviewed') + '; nothing changed.'; return base }",
        "if (!(d in ['approve','reject','auto'])) { base.message = 'Unknown decision ' + d + '; nothing changed.'; return base }",
        "base.ok = true; base.approve = d != 'reject'",
        "base.status = d == 'approve' ? 'approved' : (d == 'auto' ? 'auto_approved' : 'rejected')",
        "base.active = base.approve ? 'true' : 'false'",
        "base.reviewedBy = d == 'auto' ? 'auto (no answer within 1 hour)' : actor",
        "base.fpKey = (p.fingerprint ?: '__none__').toString(); base.issueKey = (p.issueId ?: '__none__').toString(); base.autoKey = (p.automationId ?: '__none__').toString()",
        "def who = actor ? ('<@' + actor + '>') : 'Someone'",
        "base.message = d == 'approve' ? (who + ' approved the knowledge entry. I will use it the next time this automation fails.')",
        "  : (d == 'auto' ? 'No one reviewed the knowledge entry above within 1 hour, so it is *auto-approved* and I will use it the next time this automation fails. Tag @Sentinel here with a correction at any time and I will capture it again.'",
        "  : (who + ' rejected the knowledge entry; I will not use it. Tag @Sentinel in this thread with the correct root cause and solution and I will capture it again.'))",
        "return base",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });

    if (eq(plan.result.ok, true)) {
      // Claim the row: the write only matches while it is still pending, so a human click and the
      // sweeper's auto-approval (or two clicks) cannot both win; only the one that updated it speaks
      const claim = op("storage_by_unifyapps", "storage_by_unifyapps_update_records", {
        object_type: "sentinel_debug_knowledge",
        numberOfRecordsToUpdate: "MULTIPLE",
        triggerInputCondition: and(eq("id", plan.result.id), eq("properties_reviewStatus", "pending")),
        updateFields: [
          { fieldName: "properties.reviewStatus", actionType: "SET", setValue: plan.result.status },
          { fieldName: "properties.active", actionType: "SET", setValue: plan.result.active },
          { fieldName: "properties.reviewedBy", actionType: "SET", setValue: plan.result.reviewedBy },
          { fieldName: "properties.reviewedAt", actionType: "SET", setValue: `${plan.result.now}` },
        ],
        page: { limit: 1, offset: 0 },
      });
      if (eq(claim.count, 1)) {
        // Approval retires older live rows for the same failure: same fingerprint + automation, or the same Issue
        if (eq(plan.result.approve, true)) {
          op("storage_by_unifyapps", "storage_by_unifyapps_update_records", {
            object_type: "sentinel_debug_knowledge",
            numberOfRecordsToUpdate: "MULTIPLE",
            triggerInputCondition: and(
              eq("properties_active", true),
              ne("id", plan.result.id),
              or(and(eq("properties_fingerprint", plan.result.fpKey), eq("properties_automationId", plan.result.autoKey)), eq("properties_issueId", plan.result.issueKey)),
            ),
            updateFields: [
              { fieldName: "properties.active", actionType: "SET", setValue: "false" },
              { fieldName: "properties.supersededBy", actionType: "SET", setValue: plan.result.id },
            ],
            page: { limit: 50, offset: 0 },
          }, { onError: "CONTINUE" });
        }
        if (eq(plan.result.hasThread, true)) {
          op("slack", "slack_post_message_in_channel", { channel: plan.result.channel, messageType: "text", thread_ts: plan.result.threadTs, text: plan.result.message, unfurl_links: false, unfurl_media: false },
            { connectionId: SLACK, onError: "CONTINUE" });
        }
        return { ok: true, message: plan.result.message };
      }
      return { ok: false, message: "Someone else reviewed this entry at the same moment; nothing changed." };
    }
    // Not pending (already reviewed) or unknown id: tell a human clicker, never the sweeper
    if (and(eq(plan.result.hasThread, true), ne(t.decision, "auto"))) {
      op("slack", "slack_post_message_in_channel", { channel: plan.result.channel, messageType: "text", thread_ts: plan.result.threadTs, text: plan.result.message, unfurl_links: false, unfurl_media: false },
        { connectionId: SLACK, onError: "CONTINUE" });
    }
    return { ok: plan.result.ok, message: plan.result.message };
  },
);
