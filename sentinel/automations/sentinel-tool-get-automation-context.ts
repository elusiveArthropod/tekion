import { automation, callable, op } from "@ua/automations";

// Diagnoser evidence tool: what an automation is supposed to do.
// Always reads the AI summary (Get Workflow Summary, standard_entities). The summary is
// often empty ({}) — 82 of 100 sampled automations on Finance pre-prod had none — and can be
// stale (written for an older version), so the live definition is read every time as well
// and the summary is marked stale when its node ids no longer match the definition's.
// Read-only: both nodes are metadata reads.
export default automation(
  {
    name: "sentinel · tool-get-automation-context",
    description: "Sentinel diagnoser tool: what an automation is meant to do — its AI summary (may be empty or stale, flagged) plus its live definition: name, description, version, inputs and each node's title, connector, error mode and trimmed code with secrets masked. Read-only. Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: callable({
      setup: {
        type: "object",
        properties: {
          automationId: { type: "string", title: "Automation Id", description: "The 24-character automation (workflow definition) id, e.g. 6b071bd0e61cdd44b6f30077." },
          focusNodeId: { type: "string", title: "Focus Node Id", description: "Optional: the failed node's id. Its code is returned in full (masked) instead of trimmed." },
        },
        required: ["automationId"],
      },
      result: {
        type: "object",
        properties: {
          found: { type: "boolean", title: "Found" },
          name: { type: "string", title: "Name" },
          summaryState: { type: "string", title: "Summary State", description: "present | empty | stale" },
          context: { type: "string", title: "Context (JSON)" },
        },
      },
    }),
  },
  (t) => {
    // 1. AI summary — always fetched, even though it is often empty
    const summ = op("standard_entities", "standard_entities_get_workflow_summary", {
      workflowId: t.automationId,
    });
    // 2. Live definition — the ground truth the summary is checked against
    const det = op("standard_entities", "standard_entities_get_automation_details", {
      workflowIds: [t.automationId],
      includeNodesAndEdges: true,
      includeVersion: true,
    });
    // 3. Shape, mask and trim
    const out = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {
        summary: { type: "object", title: "Summary" },
        details: { type: "array", title: "Details", items: { type: "object" } },
        focusNodeId: { type: "string", title: "Focus Node Id" },
      } },
      output: { type: "object", additionalProperties: false, properties: {
        found: { type: "boolean", title: "Found" }, name: { type: "string", title: "Name" },
        summaryState: { type: "string", title: "Summary State" }, context: { type: "string", title: "Context" },
      }, required: ["found", "name", "summaryState", "context"] },
      parameters: { summary: summ.summary, details: det.automationDetails, focusNodeId: t.focusNodeId },
      code: [
        "import groovy.json.JsonOutput",
        "def S = (binding.hasVariable('summary') && summary instanceof Map) ? summary : [:]",
        "def D = (binding.hasVariable('details') && details instanceof List && details && details[0] instanceof Map) ? details[0] : null",
        "def focus = (binding.hasVariable('focusNodeId') && focusNodeId) ? focusNodeId.toString() : ''",
        "// Mask anything that looks like a secret before it reaches the agent or Slack",
        "def mask = { String s -> if (!s) return s; s.replaceAll(/(?i)(api[_-]?key|token|secret|password|passwd|authorization|bearer|cookie|client[_-]?secret)([\"'\\s:=]+)([^\"'\\s,}]{6,})/, '$1$2***').replaceAll(/\\b(sk[-_]|xox[abprs]-|ghp_|AKIA)[A-Za-z0-9_-]{10,}/, '***').replaceAll(/(?i)bearer\\s+[A-Za-z0-9._~+\\/=-]{8,}/, 'Bearer ***').replaceAll(/eyJ[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+/, '***') }",
        "if (D == null) return [found: false, name: '', summaryState: S ? 'present' : 'empty', context: JsonOutput.toJson([note: 'No automation with that id on this tenant.', summary: S ?: null])]",
        "def nodes = (D.nodes instanceof List) ? D.nodes : []",
        "def defIds = nodes.collect { it.id?.toString() }.findAll { it } as Set",
        "def sumNodes = (S.nodes instanceof List) ? S.nodes : []",
        "def sumIds = sumNodes.collect { it.id?.toString() }.findAll { it } as Set",
        "def state = !(S.overview || S.howItWorks || sumNodes) ? 'empty' : ((sumIds && !defIds.containsAll(sumIds)) || (sumIds && defIds.size() > sumIds.size() + 2) ? 'stale' : 'present')",
        "def compact = nodes.collect { n ->",
        "  def ctx = (n.context instanceof Map) ? n.context : [:]",
        "  def opts = (n.options instanceof Map) ? n.options : [:]",
        "  def code = (n.inputs instanceof Map && n.inputs.code) ? n.inputs.code.toString() : ''",
        "  def m = [id: n.id, index: n.index, title: n.title, type: n.type, connector: ctx.appName, operation: ctx.resourceName, onError: opts.stepError ?: n.fallbackMode, loggingOff: opts.disableLogging == true, skipped: n.skip == true]",
        "  if (code) m.code = mask(n.id?.toString() == focus ? code.take(8000) : code.take(600))",
        "  if (n.trigger instanceof Map) m.trigger = n.trigger.type",
        "  m",
        "}",
        "def edges = ((D.edges instanceof List) ? D.edges : []).findAll { !it.skip }.collect { [from: it.fromNodeId, to: it.toNodeId, type: it.type] }",
        "def ctxMap = [automationId: D.id, name: D.name, description: D.description, version: D.version, deployed: D.deployed,",
        "  summaryState: state,",
        "  summary: state == 'empty' ? null : [overview: S.overview, howItWorks: S.howItWorks, nodes: sumNodes.collect { [id: it.id, purpose: it.purpose, logic: it.logic] }],",
        "  summaryNote: state == 'empty' ? 'No AI summary exists for this automation; work from the definition below.' : (state == 'stale' ? 'The AI summary was written for an older version (its node ids do not match the live definition). Use it for intent only; trust the definition.' : 'Summary matches the live definition.'),",
        "  inputSchema: D.inputSchema, nodes: compact, edges: edges]",
        "def json = JsonOutput.toJson(ctxMap)",
        "if (json.length() > 60000) { ctxMap.nodes = compact.collect { it.findAll { k, v -> k != 'code' || it.id?.toString() == focus } }; ctxMap.note = 'Code of non-focus nodes dropped to fit.'; json = JsonOutput.toJson(ctxMap) }",
        "return [found: true, name: (D.name ?: '').toString(), summaryState: state, context: json]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });

    return { found: out.result.found, name: out.result.name, summaryState: out.result.summaryState, context: out.result.context };
  },
);
