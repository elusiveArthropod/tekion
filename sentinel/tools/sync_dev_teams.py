"""Sync sentinel_dev_team records with data/dev_teams_<date>.json (the team sheet export).
Usage: python3 sync_dev_teams.py <json> dry|apply   (needs UA_AT; uses the scratchpad mcp/st helpers on sys.path)"""
import json, re, sys
import mcp, st
src, mode = sys.argv[1], sys.argv[2]
S = json.load(open(src))
cur = st.recs('sentinel_dev_team', 200)['records']
byid = {}
for x in cur:
    for g in x['properties'].get('slackGroupIds') or []:
        byid.setdefault(g, x)
ids = lambda code: re.findall(r'S[A-Z0-9]{8,}', code or '')
creates, updates, seen = [], [], set()
def put(gids, props):
    row = next((byid[g] for g in gids if g in byid), None)
    seen.update(x['id'] for x in [row] if row)
    if row:
        old = row['properties']
        diff = {k: v for k, v in props.items() if old.get(k) != v}
        if diff: updates.append({'op': 'update', 'recordId': row['id'], 'properties': diff})
    else:
        creates.append({'op': 'create', 'properties': props})
for d in S['Dev teams']:
    g = ids(d['Team code'])
    route = d.get('Sentinel routing from PDF', '')
    route = '' if route in ('None', '') else route
    unclear = d['Team name'] in ('EB Devs',)  # area not confirmed in the sheet
    put(g, {'teamName': d['Team name'], 'handle': d['Handle'], 'slackGroupIds': g, 'kind': 'dev_team',
            'issueAreas': d['Issues raised to this team'], 'exampleIssues': d['Example issues'], 'routing': route,
            'certainty': 'unclear' if unclear else 'known', 'active': True})
for d in S['Other groups']:
    g = ids(d['Group code'])
    if not g: continue
    if any(x in {i for dd in S['Dev teams'] for i in ids(dd['Team code'])} for x in g): continue  # now a dev team
    row = next((byid[x] for x in g if x in byid), None)
    note = d.get('Sentinel routing note', '')
    if row and row['properties'].get('handle') == '@tekion-product':  # name corrected by the user on 8 Dec; keep it
        seen.add(row['id'])
        if note and row['properties'].get('routing') != note: updates.append({'op': 'update', 'recordId': row['id'], 'properties': {'routing': note}})
        continue
    put(g, {'teamName': d['What it is'], 'slackGroupIds': g, 'kind': 'other_group', 'issueAreas': d['What it gets tagged for'],
            'taggedIn': d['Tagged in'], 'routing': note, 'certainty': 'unclear' if d['What it is'].startswith('Unclear') else 'known', 'active': True})
retire = [{'op': 'update', 'recordId': x['id'], 'properties': {'active': False, 'certainty': 'retired'}}
          for x in cur if x['id'] not in seen and x['properties'].get('active') is not False]
print('create', len(creates), [c['properties']['teamName'] for c in creates])
print('update', len(updates))
print('retire', len(retire), [next(x['properties']['teamName'] for x in cur if x['id'] == r['recordId']) for r in retire])
if mode == 'apply':
    for batch in (creates, updates, retire):
        for i in range(0, len(batch), 25):
            r = mcp.tool_call('object', 'apply_record_edits', {'objectId': 'sentinel_dev_team', 'dryRun': False, 'edits': batch[i:i+25]})
            t = r['result']['content'][0]['text']; print('ok' if '"ok": false' not in t else t[:400])
