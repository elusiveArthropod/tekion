import { and, automation, callable, eq, op } from "@ua/automations";

export default automation(
  {
    name: "sentinel · tool-record-answer",
    description: "Sentry agent tool: records a human's answer about a Sentinel Issue and applies it: expected, known (tracked in Atlas), working (with a date), needs_devs, fixed, not_sure, or owner. Writes Issue state, Known Issue, Decision Log and the automation's owner list (add, remove or replace). Tag: alert-monitoring.",
    settings: { enableRunLogging: true, enableNodeLevelLogging: true, enableVariableLogging: true },
    trigger: callable({
      setup: {
        type: "object",
        properties: {
          issueId: { type: "string", title: "Issue Id", description: "Sentinel Issue record id (e_...)." },
          answer: { type: "string", title: "Answer", description: "One of: expected, known, working, needs_devs, fixed, not_sure, owner" },
          reason: { type: "string", title: "Reason", description: "The human's words, short." },
          atlasLink: { type: "string", title: "Atlas Link", description: "Atlas task URL or id when the answer is known or needs_devs." },
          etaDate: { type: "string", title: "ETA Date", description: "yyyy-MM-dd when the answer is working. Optional." },
          ownerSlackId: { type: "string", title: "Owner Slack Ids", description: "One or more Slack user ids (U...), comma separated, when the answer is owner (or to add owners alongside another answer)." },
          ownerAction: { type: "string", title: "Owner Action", description: "With answer owner: add (default), remove, or set (replace the whole list)." },
          actorSlackId: { type: "string", title: "Actor Slack Id", description: "Slack user id of the person who answered." },
          source: { type: "string", title: "Source", description: "thread or button" },
        },
        required: ["issueId", "answer"],
      },
      result: {
        type: "object",
        properties: {
          ok: { type: "boolean", title: "Ok" },
          recorded: { type: "string", title: "Recorded" },
          newState: { type: "string", title: "New State" },
        },
      },
    }),
  },
  (t) => {
    const issue = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
      object_type: "sentinel_issue",
      numberOfRecordsToFetch: "MULTIPLE",
      triggerInputCondition: eq("id", t.issueId),
      page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
    });

    // Work out what the answer means
    const plan = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
      input: { type: "object", properties: {
        issue: { type: "array", title: "Issue", items: { type: "object" } }, answer: { type: "string", title: "Answer" }, reason: { type: "string", title: "Reason" },
        atlasLink: { type: "string", title: "Atlas Link" }, etaDate: { type: "string", title: "ETA Date" }, ownerSlackId: { type: "string", title: "Owner Slack Id" }, ownerAction: { type: "string", title: "Owner Action" },
        actorSlackId: { type: "string", title: "Actor Slack Id" }, source: { type: "string", title: "Source" },
      } },
      output: { type: "object", additionalProperties: false, properties: {
        ok: { type: "boolean", title: "Ok" }, recorded: { type: "string", title: "Recorded" }, issueId: { type: "string", title: "Issue Id" }, fingerprint: { type: "string", title: "Fingerprint" }, automationId: { type: "string", title: "Automation Id" },
        newState: { type: "string", title: "New State" }, suppressionType: { type: "string", title: "Suppression Type" }, suppressedUntil: { type: "integer", title: "Suppressed Until" },
        knownType: { type: "string", title: "Known Type" }, writeKnown: { type: "boolean", title: "Write Known" }, setOwner: { type: "boolean", title: "Set Owner" }, ownerSlackId: { type: "string", title: "Owner Slack Id" }, ownerAction: { type: "string", title: "Owner Action" },
        escalationLevel: { type: "string", title: "Escalation Level" }, resetCount: { type: "boolean", title: "Reset Count" }, reason: { type: "string", title: "Reason" }, atlasLink: { type: "string", title: "Atlas Link" },
        actor: { type: "string", title: "Actor" }, src: { type: "string", title: "Src" }, now: { type: "integer", title: "Now" }, payload: { type: "string", title: "Payload" }, answerKey: { type: "string", title: "Answer Key" },
      }, required: ["ok", "recorded", "issueId", "fingerprint", "automationId", "newState", "suppressionType", "suppressedUntil", "knownType", "writeKnown", "setOwner", "ownerSlackId", "ownerAction", "escalationLevel", "resetCount", "reason", "atlasLink", "actor", "src", "now", "payload", "answerKey"] },
      parameters: { issue: issue.objects, answer: t.answer, reason: t.reason, atlasLink: t.atlasLink, etaDate: t.etaDate, ownerSlackId: t.ownerSlackId, ownerAction: t.ownerAction, actorSlackId: t.actorSlackId, source: t.source },
      code: [
        "import groovy.json.JsonOutput",
        "def v = { n -> binding.hasVariable(n) && binding.getVariable(n) != null ? binding.getVariable(n).toString().trim() : '' }",
        "def I = (binding.hasVariable('issue') && issue instanceof List && issue && issue[0] instanceof Map) ? issue[0] : null",
        "def now = System.currentTimeMillis()",
        "def a = v('answer').toLowerCase().replace(' ', '_').replace('-', '_')",
        "def aliases = [expected: 'expected', known: 'known', tracked: 'known', working: 'working', being_worked_on: 'working', in_progress: 'working', needs_devs: 'needs_devs', needs_dev: 'needs_devs', dev: 'needs_devs', fixed: 'fixed', resolved: 'fixed', not_sure: 'not_sure', unsure: 'not_sure', owner: 'owner']",
        "def key = aliases[a] ?: ''",
        "def base = [ok: false, recorded: '', issueId: '', fingerprint: '', automationId: '', newState: '', suppressionType: '', suppressedUntil: 0L, knownType: '', writeKnown: false, setOwner: false, ownerSlackId: ((v('ownerSlackId') =~ /U[A-Z0-9]{6,}/).collect { it } as LinkedHashSet).join(','), ownerAction: (v('ownerAction').toLowerCase() in ['add','remove','set'] ? v('ownerAction').toLowerCase() : 'add'), escalationLevel: '', resetCount: false, reason: v('reason').take(1000), atlasLink: v('atlasLink'), actor: v('actorSlackId'), src: (v('source') in ['thread','button','tool']) ? v('source') : 'tool', now: now, payload: '', answerKey: key]",
        "if (!I) { base.recorded = 'No Sentinel Issue found with id ' + v('issueId') + '.'; return base }",
        "if (!key) { base.recorded = 'Unknown answer \"' + v('answer') + '\". Use one of: expected, known, working, needs_devs, fixed, not_sure, owner.'; base.issueId = I.id.toString(); return base }",
        "def p = I.properties ?: [:]",
        "base.issueId = I.id.toString(); base.fingerprint = (p.fingerprint ?: '').toString(); base.automationId = (p.automationId ?: '').toString(); base.escalationLevel = (p.escalationLevel ?: 'L0').toString()",
        "def until = 0L; def etaTxt = v('etaDate')",
        "if (key == 'working') { try { until = etaTxt ? java.time.LocalDate.parse(etaTxt.take(10)).atStartOfDay(java.time.ZoneId.of('Asia/Kolkata')).plusDays(1).toInstant().toEpochMilli() : 0L } catch (Exception e) { until = 0L }; if (!until) until = now + 3L*24*3600*1000 }",
        "switch (key) {",
        "  case 'expected': base.newState = 'suppressed'; base.suppressionType = 'expected'; base.suppressedUntil = 0L; base.knownType = 'expected'; base.writeKnown = true; base.resetCount = true; base.escalationLevel = 'L4'; base.recorded = 'Recorded as expected. This failure stays silent from now on' + (base.reason ? (' (reason: ' + base.reason + ')') : '') + '. Say \"not expected\" later to undo.'; break",
        "  case 'known': base.newState = 'tracked'; base.knownType = 'known'; base.writeKnown = true; base.resetCount = true; base.escalationLevel = 'L4'; base.recorded = 'Recorded as known and tracked' + (base.atlasLink ? (' in ' + base.atlasLink) : ' (no Atlas link given yet)') + '.'; break",
        "  case 'working': base.newState = 'suppressed'; base.suppressionType = 'eta'; base.suppressedUntil = until; base.knownType = 'working'; base.writeKnown = true; base.resetCount = true; base.escalationLevel = 'L4'; base.recorded = 'Recorded as tracked / being fixed' + (base.atlasLink ? (' (' + base.atlasLink + ')') : '') + '. Silent until ' + java.time.Instant.ofEpochMilli(until).atZone(java.time.ZoneId.of('Asia/Kolkata')).toLocalDate().toString() + (etaTxt ? '' : ' (no date given, so 3 days)') + '; if it still fails after that I will come back with the history.'; break",
        "  case 'needs_devs': base.newState = 'tracked'; base.resetCount = true; base.escalationLevel = 'L1'; base.recorded = 'Recorded as needing devs' + (base.atlasLink ? (', tracked in ' + base.atlasLink) : '. No Atlas task yet: share the link when it exists') + '.'; break",
        "  case 'fixed': base.newState = 'resolved'; base.resetCount = true; base.escalationLevel = 'L0'; base.recorded = 'Recorded as fixed. If the same failure comes back I will reopen it.'; break",
        "  case 'not_sure': base.newState = (p.state ?: 'triaging').toString(); base.suppressionType = (p.suppressionType ?: '').toString(); base.suppressedUntil = (p.suppressedUntil instanceof Number) ? (p.suppressedUntil as Long) : 0L; base.resetCount = false; base.recorded = 'Noted. I will keep the question open and tag the manager if it keeps failing.'; break",
        "  case 'owner': base.newState = (p.state ?: 'triaging').toString(); base.suppressionType = (p.suppressionType ?: '').toString(); base.suppressedUntil = (p.suppressedUntil instanceof Number) ? (p.suppressedUntil as Long) : 0L; base.setOwner = base.ownerSlackId.length() > 0; def tags = base.ownerSlackId.split(',').findAll { it }.collect { '<@' + it + '>' }.join(', '); base.recorded = !base.setOwner ? 'No Slack user was tagged as owner; nothing changed.' : (base.ownerAction == 'remove' ? ('Removed ' + tags + ' from the owners of this automation.') : (base.ownerAction == 'set' ? ('Owners of this automation are now ' + tags + '.') : ('Added ' + tags + ' as owner' + (tags.contains(',') ? 's' : '') + ' of this automation.'))); break",
        "}",
        "if (key != 'owner' && base.ownerSlackId) base.setOwner = true",
        "base.ok = true",
        "base.payload = JsonOutput.toJson([answer: key, reason: base.reason, atlasLink: base.atlasLink, etaDate: etaTxt, ownerSlackIds: base.ownerSlackId, ownerAction: base.ownerAction, previousState: p.state, newState: base.newState])",
        "return base",
      ].join("\n"),
      compile_static: false, captureStdOutput: false,
    });

    if (eq(plan.result.ok, true)) {
      // Issue
      op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
        object_type: "sentinel_issue",
        recordId: plan.result.issueId,
        updateFields: [
          { fieldName: "properties.state", actionType: "SET", setValue: plan.result.newState },
          { fieldName: "properties.suppressionType", actionType: "SET", setValue: plan.result.suppressionType },
          { fieldName: "properties.suppressedUntil", actionType: "SET", setValue: `${plan.result.suppressedUntil}` },
          { fieldName: "properties.escalationLevel", actionType: "SET", setValue: plan.result.escalationLevel },
          { fieldName: "properties.lastAckAt", actionType: "SET", setValue: `${plan.result.now}` },
          { fieldName: "properties.lastAckBy", actionType: "SET", setValue: plan.result.actor },
          { fieldName: "properties.needsPost", actionType: "SET", setValue: "false" },
          { fieldName: "properties.postKind", actionType: "SET", setValue: "none" },
        ],
      });
      // A new "being worked on" date starts a new ETA cycle: the sweeper asks "is it fixed?" again once it passes
      if (eq(plan.result.knownType, "working")) {
        op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
          object_type: "sentinel_issue",
          recordId: plan.result.issueId,
          updateFields: [
            { fieldName: "properties.etaKnowledgeAskedAt", actionType: "SET", setValue: "0" },
            { fieldName: "properties.etaFollowupAt", actionType: "SET", setValue: "0" },
            { fieldName: "properties.etaFollowupCount", actionType: "SET", setValue: "0" },
          ],
        }, { onError: "CONTINUE" });
      }
      if (eq(plan.result.resetCount, true)) {
        op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
          object_type: "sentinel_issue",
          recordId: plan.result.issueId,
          updateFields: [{ fieldName: "properties.countSinceLastAck", actionType: "SET", setValue: "0" }],
        });
      }
      // A new decision replaces the old ones: switch off earlier Known Issue rows for this fingerprint
      if (eq(plan.result.resetCount, true)) {
        op("storage_by_unifyapps", "storage_by_unifyapps_update_records", {
          object_type: "sentinel_known_issue",
          numberOfRecordsToUpdate: "MULTIPLE",
          triggerInputCondition: and(eq("properties_fingerprint", plan.result.fingerprint), eq("properties_active", true)),
          updateFields: [{ fieldName: "properties.active", actionType: "SET", setValue: "false" }],
          page: { limit: 50, offset: 0 },
        }, { onError: "CONTINUE" });
      }
      // Known Issue
      if (eq(plan.result.writeKnown, true)) {
        op("storage_by_unifyapps", "storage_by_unifyapps_create_record", {
          object_type: "sentinel_known_issue",
          record: { fingerprint: plan.result.fingerprint, automationId: plan.result.automationId, type: plan.result.knownType, reason: plan.result.reason, atlasLink: plan.result.atlasLink, etaAt: plan.result.suppressedUntil, setBySlackId: plan.result.actor, setAt: plan.result.now, active: true },
        }, { onError: "CONTINUE" });
      }
      // Owners: a list per automation on its registry row (add / remove / replace)
      if (eq(plan.result.setOwner, true)) {
        const reg = op("storage_by_unifyapps", "storage_by_unifyapps_fetch_records", {
          object_type: "sentinel_workflow_registry",
          numberOfRecordsToFetch: "MULTIPLE",
          triggerInputCondition: eq("properties_automationId", plan.result.automationId),
          page: { paginateBy: "OFFSET", limit: 1, offset: 0 },
        });
        const owners = op("code_by_unifyapps", "code_by_unifyapps_groovy", {
          input: { type: "object", properties: { reg: { type: "array", title: "Reg", items: { type: "object" } }, ids: { type: "string", title: "Ids" }, action: { type: "string", title: "Action" } } },
          output: { type: "object", additionalProperties: false, properties: {
            exists: { type: "boolean", title: "Exists" }, regId: { type: "string", title: "Reg Id" },
            list: { type: "array", title: "List", items: { type: "string" } },
          }, required: ["exists", "regId", "list"] },
          parameters: { reg: reg.objects, ids: plan.result.ownerSlackId, action: plan.result.ownerAction },
          code: [
            "def R = (binding.hasVariable('reg') && reg instanceof List && reg && reg[0] instanceof Map) ? reg[0] : null",
            "def cur = (R && R.properties instanceof Map && R.properties.ownerSlackIds instanceof List) ? R.properties.ownerSlackIds.collect { it.toString() } : []",
            "def ids = (binding.hasVariable('ids') && ids) ? ids.toString().split(',').findAll { it } : []",
            "def act = binding.hasVariable('action') ? action.toString() : 'add'",
            "def out = act == 'set' ? ids : (act == 'remove' ? cur.findAll { !(it in ids) } : (cur + ids))",
            "return [exists: R != null, regId: R ? R.id.toString() : '', list: (out as LinkedHashSet).toList()]",
          ].join("\n"),
          compile_static: false, captureStdOutput: false,
        });
        if (eq(owners.result.exists, true)) {
          op("storage_by_unifyapps", "storage_by_unifyapps_update_record_fields_by_id", {
            object_type: "sentinel_workflow_registry",
            recordId: owners.result.regId,
            updateFields: [
              { fieldName: "properties.ownerSlackIds", actionType: "SET", setValue: owners.result.list },
              { fieldName: "properties.source", actionType: "SET", setValue: "human" },
            ],
          }, { onError: "CONTINUE" });
        } else {
          op("storage_by_unifyapps", "storage_by_unifyapps_create_record", {
            object_type: "sentinel_workflow_registry",
            record: { automationId: plan.result.automationId, ownerSlackIds: owners.result.list, source: "human", active: true },
          }, { onError: "CONTINUE" });
        }
      }
      // Decision log
      op("storage_by_unifyapps", "storage_by_unifyapps_create_record", {
        object_type: "sentinel_decision_log",
        record: { issueId: plan.result.issueId, action: plan.result.answerKey, reason: plan.result.reason, decidedBy: "human", actorSlackId: plan.result.actor, source: plan.result.src, at: plan.result.now, payload: plan.result.payload },
      }, { onError: "CONTINUE" });
    }

    return { ok: plan.result.ok, recorded: plan.result.recorded, newState: plan.result.newState };
  },
);
