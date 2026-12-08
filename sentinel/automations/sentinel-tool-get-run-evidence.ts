import { automation, callable, op } from "@ua/automations";

// Diagnoser evidence tool: what actually happened inside one failed run.
// Reads platform analytics (decision 62): the run's own record (parent run, trigger, version),
// every node's status with its recorded INPUTS / OUTPUTS, and the same automation's latest
// COMPLETED run, so the failing node can be compared with a good one. Read-only.
// Payloads are masked (credentials, emails, phones) and trimmed; the focus node is kept longest.

export default automation(
  {
    name: "sentinel · tool-get-run-evidence",
    description: "Sentinel diagnoser tool: one failed run's evidence from platform analytics: parent run and trigger, every node's status, the focus node's recorded inputs and outputs, and the same node in the automation's latest successful run for comparison. Call it with an executionId from get_issue's recentRuns; call it again with the parentExecutionId to walk up the chain. Read-only. Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: callable({
      setup: {
        type: "object",
        properties: {
          executionId: { type: "string", title: "Execution Id", description: "The run (execution instance) id to inspect, e.g. from get_issue recentRuns[].executionId or a parentExecutionId." },
          automationId: { type: "string", title: "Automation Id", description: "Optional: the automation this run belongs to; needed to find its latest successful run for comparison." },
          focusNodeId: { type: "string", title: "Focus Node Id", description: "Optional: the node to show in full (usually the failed node). Defaults to the first FAILED node." },
        },
        required: ["executionId"],
      },
      result: {
        type: "object",
        properties: {
          found: { type: "boolean", title: "Found" },
          loggingOff: { type: "boolean", title: "Node Data Not Recorded" },
          evidence: { type: "string", title: "Evidence (JSON)" },
        },
      },
    }),
  },
  (t) => {
    const win = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {} },
      output: { type: "object", additionalProperties: false, properties: { since: { type: "integer", title: "Since" }, until: { type: "integer", title: "Until" } }, required: ["since", "until"] },
      parameters: {},
      code: [
        "def now = System.currentTimeMillis()",
        "return [since: now - 30L * 86400000L, until: now + 60000L]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });
    const run = op("analytics_by_unifyapps", "analytics_by_unifyapps_query_reports", {
      group: "PLATFORM",
      entityType: "WORKFLOW_EXECUTION",
      projections: [{ name: "ID", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "WORKFLOW_ID", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "STATUS", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "START_TIME", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "END_TIME", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "PARENT_EXECUTION_INSTANCE_ID", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "PARENT_WORKFLOW_ID", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "TRIGGER_TYPE", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "WORKFLOW_VERSION", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "FAILED_NODES", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "RUN_TIME_TYPE", aggregationFunction: "GROUP", includePercentageChange: false }],
      filter: { operator: "AND", filters: [{ property: "ID", filter: { operator: "EQUAL", value: t.executionId } }] },
      page: { offset: 0, limit: 1 },
      timeFilter: { since: win.result.since, until: win.result.until },
    }, { onError: "CONTINUE" });
    const nodes = op("analytics_by_unifyapps", "analytics_by_unifyapps_query_reports", {
      group: "PLATFORM",
      entityType: "WORKFLOW_NODE_EXECUTION",
      projections: [{ name: "CURRENT_NODE_ID", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "CURRENT_NODE_RESOURCE_NAME", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "STATUS", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "ENTRY_TIME", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "RETRY_COUNT", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "INPUTS", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "OUTPUTS", aggregationFunction: "GROUP", includePercentageChange: false }],
      filter: { operator: "AND", filters: [{ property: "EXECUTION_INSTANCE_ID", filter: { operator: "EQUAL", value: t.executionId } }] },
      sorts: [{ field: "ENTRY_TIME", order: "ASC" }],
      page: { offset: 0, limit: 200 },
      timeFilter: { since: win.result.since, until: win.result.until },
    }, { onError: "CONTINUE" });
    const good = op("analytics_by_unifyapps", "analytics_by_unifyapps_query_reports", {
      group: "PLATFORM",
      entityType: "WORKFLOW_EXECUTION",
      projections: [{ name: "ID", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "START_TIME", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "WORKFLOW_VERSION", aggregationFunction: "GROUP", includePercentageChange: false }],
      filter: { operator: "AND", filters: [
        { property: "WORKFLOW_ID", filter: { operator: "EQUAL", value: t.automationId } },
        { property: "STATUS", filter: { operator: "EQUAL", value: "COMPLETED" } },
      ] },
      sorts: [{ field: "START_TIME", order: "DESC" }],
      page: { offset: 0, limit: 1 },
      timeFilter: { since: win.result.since, until: win.result.until },
    }, { onError: "CONTINUE" });
    const goodKey = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: { good: { type: "array", title: "Good", items: { type: "object" } } } },
      output: { type: "object", additionalProperties: false, properties: { id: { type: "string", title: "Id" } }, required: ["id"] },
      parameters: { good: good.objects },
      code: [
        "def G = (binding.hasVariable('good') && good instanceof List && good && good[0] instanceof Map) ? (good[0].columns ?: good[0]) : [:]",
        "return [id: (G.ID ?: '__none__').toString()]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });
    const goodNodes = op("analytics_by_unifyapps", "analytics_by_unifyapps_query_reports", {
      group: "PLATFORM",
      entityType: "WORKFLOW_NODE_EXECUTION",
      projections: [{ name: "CURRENT_NODE_ID", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "STATUS", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "INPUTS", aggregationFunction: "GROUP", includePercentageChange: false }, { name: "OUTPUTS", aggregationFunction: "GROUP", includePercentageChange: false }],
      filter: { operator: "AND", filters: [{ property: "EXECUTION_INSTANCE_ID", filter: { operator: "EQUAL", value: goodKey.result.id } }] },
      page: { offset: 0, limit: 200 },
      timeFilter: { since: win.result.since, until: win.result.until },
    }, { onError: "CONTINUE" });
    const out = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {
        run: { type: "array", title: "Run", items: { type: "object" } },
        nodes: { type: "array", title: "Nodes", items: { type: "object" } },
        good: { type: "array", title: "Good", items: { type: "object" } },
        goodNodes: { type: "array", title: "Good Nodes", items: { type: "object" } },
        executionId: { type: "string", title: "Execution Id" },
        focusNodeId: { type: "string", title: "Focus Node Id" },
      } },
      output: { type: "object", additionalProperties: false, properties: {
        found: { type: "boolean", title: "Found" }, loggingOff: { type: "boolean", title: "Logging Off" }, evidence: { type: "string", title: "Evidence" },
      }, required: ["found", "loggingOff", "evidence"] },
      parameters: { run: run.objects, nodes: nodes.objects, good: good.objects, goodNodes: goodNodes.objects, executionId: t.executionId, focusNodeId: t.focusNodeId },
      code: [
        "import groovy.json.JsonOutput",
        // masking: credentials and personal data
        "def MASK = { String x -> if (!x) return x",
        "  x = x.replaceAll(/(?i)bearer\\s+[A-Za-z0-9._~+\\/=-]{8,}/, 'Bearer ***')",
        "  x = x.replaceAll(/eyJ[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+/, '***')",
        "  x = x.replaceAll(/(?i)(\"?(?:token|access_token|refresh_token|password|passwd|secret|api[_-]?key|cookie|authorization|client[_-]?secret)\"?)([\\s:=\"']+)(?!bearer\\b)[^\\s\"',}]{6,}/, '$1$2***')",
        "  x = x.replaceAll(/\\b(sk[-_]|xox[abprs]-|ghp_|AKIA)[A-Za-z0-9_-]{8,}/, '***')",
        "  x = x.replaceAll(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}/, '***@***')",
        "  x = x.replaceAll(/(?<![\\w.-])\\+?\\d[\\d\\s-]{8,}\\d(?![\\w.-])/, '***')",
        "  x }",
        "def col = { o -> (o instanceof Map) ? (o.columns instanceof Map ? o.columns : o) : [:] }",
        "def js = { v, int n -> if (v == null) return null; def s = (v instanceof String) ? v : JsonOutput.toJson(v); s = MASK(s); s.length() > n ? (s.take(n) + ' …[' + (s.length() - n) + ' more chars]') : s }",
        "def R = (binding.hasVariable('run') && run instanceof List && run) ? col(run[0]) : [:]",
        "def N = ((binding.hasVariable('nodes') && nodes instanceof List) ? nodes : []).collect { col(it) }",
        "def GR = (binding.hasVariable('good') && good instanceof List && good) ? col(good[0]) : [:]",
        "def GN = ((binding.hasVariable('goodNodes') && goodNodes instanceof List) ? goodNodes : []).collect { col(it) }",
        "def fid = (binding.hasVariable('focusNodeId') && focusNodeId) ? focusNodeId.toString() : ''",
        "def failed = N.findAll { (it.STATUS ?: '').toString() in ['FAILED', 'ERROR'] }",
        "if (!fid && failed) fid = (failed[-1].CURRENT_NODE_ID ?: '').toString()",
        "def withData = N.findAll { it.INPUTS != null || it.OUTPUTS != null }",
        "def loggingOff = N.isEmpty() || withData.isEmpty()",
        "def list = N.collect { n -> def me = (n.CURRENT_NODE_ID ?: '').toString() == fid",
        "  [nodeId: n.CURRENT_NODE_ID, operation: n.CURRENT_NODE_RESOURCE_NAME, status: n.STATUS, retries: n.RETRY_COUNT,",
        "   inputs: me ? null : js(n.INPUTS, 600), outputs: me ? null : js(n.OUTPUTS, 600)].findAll { k, v -> v != null && v != '' } }",
        "if (list.size() > 60) list = list.take(10) + [[note: '... ' + (list.size() - 50) + ' nodes in the middle left out ...']] + list.takeRight(40)",
        "def F = N.find { (it.CURRENT_NODE_ID ?: '').toString() == fid }",
        "def GF = GN.find { (it.CURRENT_NODE_ID ?: '').toString() == fid }",
        "def ev = [",
        "  executionId: (binding.hasVariable('executionId') ? executionId : ''),",
        "  run: R ? [automationId: R.WORKFLOW_ID, status: R.STATUS, startTime: R.START_TIME, endTime: R.END_TIME, trigger: R.TRIGGER_TYPE, version: R.WORKFLOW_VERSION, runtime: R.RUN_TIME_TYPE, failedNodes: R.FAILED_NODES,",
        "         parentExecutionId: (R.PARENT_EXECUTION_INSTANCE_ID && R.PARENT_EXECUTION_INSTANCE_ID.toString() != R.ID?.toString()) ? R.PARENT_EXECUTION_INSTANCE_ID : null, parentAutomationId: (R.PARENT_EXECUTION_INSTANCE_ID && R.PARENT_EXECUTION_INSTANCE_ID.toString() != R.ID?.toString()) ? R.PARENT_WORKFLOW_ID : null].findAll { k, v -> v != null && v != '' } : 'run record not found in analytics (older than 30 days, or the id is wrong)',",
        "  nodeCount: N.size(),",
        "  focusNode: F ? [nodeId: fid, operation: F.CURRENT_NODE_RESOURCE_NAME, status: F.STATUS, retries: F.RETRY_COUNT, inputs: js(F.INPUTS, 6000), outputs: js(F.OUTPUTS, 6000)] : (fid ? ('node ' + fid + ' has no record in this run') : 'no failed node found in this run'),",
        "  lastGoodRun: GR ? [executionId: GR.ID, startTime: GR.START_TIME, version: GR.WORKFLOW_VERSION,",
        "                     sameNode: GF ? [status: GF.STATUS, inputs: js(GF.INPUTS, 4000), outputs: js(GF.OUTPUTS, 4000)] : 'focus node did not run (or was not recorded) in the good run'] : 'no successful run of this automation in the last 30 days',",
        "  nodes: list,",
        "  note: loggingOff ? 'Node inputs and outputs were not recorded for this run (node logging off, or the run is outside retention). Debug from the error details and past knowledge; do not suggest turning logging on.' : ''",
        "]",
        "return [found: !N.isEmpty() || (R as Map).size() > 0, loggingOff: loggingOff, evidence: JsonOutput.toJson(ev)]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });
    return { found: out.result.found, loggingOff: out.result.loggingOff, evidence: out.result.evidence };
  },
);
