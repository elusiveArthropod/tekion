# Run history

One JSON file per sanity run, `<env>-<YYYYMMDD-HHMM>.json`, written by
`scripts/sanity_state.py <state> export-history .claude/skills/tekion-sanity/history`.

Used for three things:

- **Retention expiry**: each file lists the assets a run kept for debugging, with `expires`. The next run on the same tenant deletes expired ones (SKILL.md step 0) and fills in `deleted`.
- **Signature comparison**: before a run calls an error "new", it searches these files and the alert channel for the same signature.
- **Flakiness baseline**: per-check outcomes across runs show whether a failure is a regression or normal variance.

Runs write files here and to `references/platform-api.md` only. Nothing else in the skill is changed by a run.
