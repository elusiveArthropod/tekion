import { and, automation, callable, eq, op } from "@ua/automations";

// Diagnoser evidence tool: what Sentinel already knows about this failure.
// Reads sentinel_debug_knowledge: every active row for the automation (many Issues per
// automation), plus the active pattern rows (field-guide lessons), ranked by how well
// their error signature matches the error being debugged. Read-only.
export default automation(
  {
    name: "sentinel · tool-get-knowledge",
    description: "Sentinel diagnoser tool: past root causes for this automation (from earlier alert threads, #tekion-delivery threads and diagnoses) and general failure patterns, ranked against the current error. Call it FIRST when debugging. Read-only. Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: callable({
      setup: {
        type: "object",
        properties: {
          automationId: { type: "string", title: "Automation Id", description: "The failing automation's 24-character id." },
          fingerprint: { type: "string", title: "Fingerprint", description: "Optional: the Sentinel Issue fingerprint; rows with the same fingerprint are exact matches." },
          errorText: { type: "string", title: "Error Text", description: "Optional: the error message / code being debugged, used to rank rows." },
        },
        required: ["automationId"],
      },
      result: {
        type: "object",
        properties: {
          exactCount: { type: "integer", title: "Exact Matches" },
          automationCount: { type: "integer", title: "Rows For This Automation" },
          knowledge: { type: "string", title: "Knowledge (JSON)" },
        },
      },
    }),
  },
  (t) => {
    const mine = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_debug_knowledge",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: and(eq("properties_automationId", t.automationId), eq("properties_active", true)),
      sortBy: [{ field: "properties_capturedAt", order: "DESC" }],
      page: { paginateBy: "OFFSET", limit: 30, offset: 0 },
    });
    const patterns = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_debug_knowledge",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: and(eq("properties_scope", "pattern"), eq("properties_active", true)),
      page: { paginateBy: "OFFSET", limit: 100, offset: 0 },
    });
    const out = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {
        mine: { type: "array", title: "Mine", items: { type: "object" } },
        patterns: { type: "array", title: "Patterns", items: { type: "object" } },
        fingerprint: { type: "string", title: "Fingerprint" },
        errorText: { type: "string", title: "Error Text" },
      } },
      output: { type: "object", additionalProperties: false, properties: {
        exactCount: { type: "integer", title: "Exact Count" }, automationCount: { type: "integer", title: "Automation Count" }, knowledge: { type: "string", title: "Knowledge" },
      }, required: ["exactCount", "automationCount", "knowledge"] },
      parameters: { mine: mine.objects, patterns: patterns.objects, fingerprint: t.fingerprint, errorText: t.errorText },
      code: [
        "import groovy.json.JsonOutput",
        "def fp = (binding.hasVariable('fingerprint') && fingerprint) ? fingerprint.toString() : ''",
        "def err = (binding.hasVariable('errorText') && errorText) ? errorText.toString().toLowerCase() : ''",
        "def words = { String s -> (s ?: '').toLowerCase().split(/[^a-z0-9_.]+/).findAll { it.length() > 2 } as Set }",
        "def ew = words(err)",
        "def score = { Map p -> def w = words(((p.errorSignature ?: '') + ' ' + (p.symptom ?: '')).toString()); ew ? (w.intersect(ew).size() / (double) Math.max(1, ew.size())) : 0d }",
        "def keep = ['id','scope','automationName','fingerprint','issueId','nodeId','nodeName','errorSignature','symptom','rootCause','evidenceLabel','howFound','fix','resolution','ownerTeam','cluster','ticket','sourceType','sourceUrl','capturedAt']",
        "def row = { r, boolean mineRow -> def p = (r.properties ?: [:]) + [id: r.id]; def m = p.findAll { k, v -> k in keep && v != null && v != '' }; m.score = Math.round(score(p) * 100) / 100.0d; m.match = (mineRow && fp && p.fingerprint == fp) ? 'exact' : 'related'; m }",
        "def M = ((binding.hasVariable('mine') && mine instanceof List) ? mine : []).collect { row(it, true) }",
        "def exact = M.findAll { it.match == 'exact' }",
        "def other = (M - exact).sort { -(it.score as double) }",
        "def P = ((binding.hasVariable('patterns') && patterns instanceof List) ? patterns : []).collect { row(it, false) }.sort { -(it.score as double) }",
        "def topP = P.findAll { (it.score as double) > 0 }.take(5)",
        "def k = [exactMatches: exact, sameAutomation: other.take(10), patterns: topP,",
        "  note: (exact ? 'This exact failure was seen before: start from that root cause and check whether it still holds.' : (other ? 'This automation has past root causes: check whether any applies before investigating from scratch.' : 'No past knowledge for this automation.')) + (topP ? ' Related general patterns are listed.' : '')]",
        "return [exactCount: exact.size(), automationCount: M.size(), knowledge: JsonOutput.toJson(k)]",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });
    return { exactCount: out.result.exactCount, automationCount: out.result.automationCount, knowledge: out.result.knowledge };
  },
);
