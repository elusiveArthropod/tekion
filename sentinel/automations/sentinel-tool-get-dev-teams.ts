import { and, automation, callable, eq, op } from "@ua/automations";

// Diagnoser tool: the dev teams Sentinel may propose for a #tekion-delivery draft.
// Only kind = dev_team rows with certainty = known (decision 61): other groups and unclear
// rows are never proposed by the agent. The pick is a proposal; a person confirms it (decision 73).
export default automation(
  {
    name: "sentinel · tool-get-dev-teams",
    description: "Sentinel diagnoser tool: the UnifyApps dev teams (name, handle, Slack group ids, issue areas, example issues, routing rule) the diagnoser may propose when a failure needs devs. Only confirmed dev teams; the proposal is always confirmed by a person. Read-only. Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: callable({
      setup: { type: "object", properties: {} },
      result: { type: "object", properties: { count: { type: "integer", title: "Count" }, teams: { type: "string", title: "Teams (JSON)" } } },
    }),
  },
  (t) => {
    const rows = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_dev_team",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: and(eq("properties_kind", "dev_team"), eq("properties_certainty", "known")),
      page: { paginateBy: "OFFSET", limit: 100, offset: 0 },
    });
    const out = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: { rows: { type: "array", title: "Rows", items: { type: "object" } } } },
      output: { type: "object", additionalProperties: false, properties: { count: { type: "integer", title: "Count" }, teams: { type: "string", title: "Teams" } }, required: ["count", "teams"] },
      parameters: { rows: rows.objects },
      code: [
        "import groovy.json.JsonOutput",
        "def R = (binding.hasVariable('rows') && rows instanceof List) ? rows : []",
        "def L = R.collect { it.properties ?: [:] }.findAll { it.active != false }.collect { p ->",
        "  [team: p.teamName, handle: (p.handle ?: ''), mention: ((p.slackGroupIds ?: []) as List).collect { '<!subteam^' + it + '>' }.join(' '), areas: ((p.issueAreas ?: '') as String).take(400), examples: ((p.exampleIssues ?: '') as String).take(400), routing: ((p.routing ?: '') as String).take(500)] }",
        "return [count: L.size(), teams: JsonOutput.toJson(L)]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });
    return { count: out.result.count, teams: out.result.teams };
  },
);
