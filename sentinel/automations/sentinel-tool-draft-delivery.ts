import { automation, callable, op } from "@ua/automations";

const DELIVERY = "6b17f118ac74c801b7239a8a"; // sentinel · delivery-draft

// Sentry tool: a person asks in an Issue thread for the #tekion-delivery draft, naming the dev group and
// who to cc. Always draft mode: Post / Cancel are only ever a person's button click.
export default automation(
  {
    name: "sentinel · tool-draft-delivery",
    description: "Sentry agent tool: composes the #tekion-delivery raise for a Sentinel Issue in the channel's format from its diagnosis and failed run, and posts a no-ping preview with Post / Cancel buttons in the thread. Needs the dev group and the cc people the person named. Never sends anything to #tekion-delivery itself. Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: callable({
      setup: {
        type: "object",
        properties: {
          issueId: { type: "string", title: "Issue Id", description: "Sentinel Issue record id (e_...)." },
          group: { type: "string", title: "Dev Group", description: "The dev group exactly as the person tagged it (<!subteam^S...|@handle>), or the handle or team name they wrote." },
          cc: { type: "string", title: "Cc", description: "Every person the person asked to cc, as the Slack mentions from their message (<@U...>), in order." },
          actorSlackId: { type: "string", title: "Actor Slack Id", description: "Slack user id of the person asking." },
          title: { type: "string", title: "Title", description: "Only on an edit request: the short title they want after the env." },
          ask: { type: "string", title: "Ask", description: "Only on an edit request: the question to the devs in their words." },
          note: { type: "string", title: "Note", description: "Only on an edit request: one extra sentence they asked to add." },
        },
        required: ["issueId"],
      },
      result: { type: "object", properties: { drafted: { type: "boolean", title: "Drafted" }, message: { type: "string", title: "Message" } } },
    }),
  },
  (t) => {
    const r = op("callables", "callables_call_automation", { automationId: DELIVERY, version: "-1", synchronous: true,
      parameters: { mode: "draft", issueId: t.issueId, group: t.group, cc: t.cc, actorSlackId: t.actorSlackId, title: t.title, ask: t.ask, note: t.note } });
    return { drafted: r.drafted, message: r.message };
  },
);
