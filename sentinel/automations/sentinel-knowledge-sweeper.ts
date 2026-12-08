import { and, automation, each, eq, lt, missing, op, or, RUN, schedule, stop } from "@ua/automations";

const KNOWLEDGE_CAPTURE = "6b17d441a29d2327b5b36592";
const KNOWLEDGE_REVIEW = "6b17d3f5ac74c801b7226027";

// Every 10 minutes:
// 1. A knowledge entry nobody reviewed within 1 hour is auto-approved (and the thread is told).
// 2. An Issue whose "being worked on" ETA has passed gets one capture: the thread is read, and
//    if the root cause / solution is missing Sentinel asks the thread to fill the gap.
export default automation(
  {
    name: "sentinel · knowledge-sweeper",
    description: "Sentinel knowledge sweeper (every 10 min): auto-approves knowledge entries with no review after 1 hour, and asks for the RCA and solution once an Issue's ETA has passed. Tag: alert-monitoring.",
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

    // 2. ETAs that have passed and were not asked about yet
    const late = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_issue",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: and(eq("properties_suppressionType", "eta"), lt("properties_suppressedUntil", RUN.currentTime), or(missing("properties_etaKnowledgeAskedAt"), eq("properties_etaKnowledgeAskedAt", 0))),
      page: { paginateBy: "OFFSET", limit: 10, offset: 0 },
    });
    for (const i of each(late.objects)) {
      // Mark first so a slow capture is never asked twice
      op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
        object_type: "sentinel_issue",
        recordId: i.id,
        updateFields: [{ fieldName: "properties.etaKnowledgeAskedAt", actionType: "SET", setValue: `${RUN.currentTime}` }],
      }, { onError: "CONTINUE" });
      op("callables", "callables_call_automation", { automationId: KNOWLEDGE_CAPTURE, version: "-1", synchronous: false,
        parameters: { issueId: i.id, reason: "eta" } }, { onError: "CONTINUE" });
    }
    stop();
  },
);
