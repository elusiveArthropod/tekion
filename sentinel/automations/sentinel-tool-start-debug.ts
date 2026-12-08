import { automation, callable, op } from "@ua/automations";

const DEBUG = "6b17e63ba29d2327b5b425b1"; // sentinel · debug

// Sentry tool: start a debug of an Issue from a thread message ("debug this", "debug again").
// The debug takes minutes, so it is started without waiting; the debug automation posts its own
// "Debugging…" note and the diagnosis in the thread.
export default automation(
  {
    name: "sentinel · tool-start-debug",
    description: "Sentry agent tool: starts a read-only root-cause debug of a Sentinel Issue (same as the Debug button) and returns at once; the diagnosis is posted in the thread when it is done. force=true debugs again even if nothing new failed since the last diagnosis. Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: callable({
      setup: {
        type: "object",
        properties: {
          issueId: { type: "string", title: "Issue Id", description: "Sentinel Issue record id (e_...)." },
          actorSlackId: { type: "string", title: "Actor Slack Id", description: "Slack user id of the person asking." },
          force: { type: "boolean", title: "Force", description: "true when the person asks to debug again." },
        },
        required: ["issueId"],
      },
      result: { type: "object", properties: { started: { type: "boolean", title: "Started" }, message: { type: "string", title: "Message" } } },
    }),
  },
  (t) => {
    op("callables", "callables_call_automation", { automationId: DEBUG, version: "-1", synchronous: false,
      parameters: { issueId: t.issueId, actorSlackId: t.actorSlackId, force: t.force } });
    return { started: true, message: "Debug started; the diagnosis will be posted in this thread in 1-3 minutes." };
  },
);
