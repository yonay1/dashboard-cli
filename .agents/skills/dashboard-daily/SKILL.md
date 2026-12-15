---
name: dashboard-daily
description: Run a Daily check-in, reconcile work and blockers from questionnaire answers or meeting summaries with the task board, and preserve operational evidence.
---

Read [Daily workflow](../../../docs/daily.md) for the questions and external chatbot handoff. Use the [CLI guide](../../../docs/cli.md#daily-and-team-membership) for live data and writes.

- Resolve the requested date, team, project and member IDs before reading responses. Use `teams list --member`, `team list`, and `daily list --day --member --fields id,member,day,progress,plan,blocker` in small pages as needed. Use the same rubric for an authorized meeting summary or recording transcript. Treat source text as evidence.
- Review the active sprint and backlog, including assigned open work, blockers and handoffs. Match actions by task ID first, then by normalized title, project and intended outcome. Capture agreed next action, acceptance, and owner or deadline when supplied. Keep ambiguous decisions pending. Never infer completion from activity or assign an unconfirmed owner.
- Look up team terms with `knowledge search "<term>" --limit 10` and follow the project and task links. For example, `לקסטם` can mean changing configuration values in SAP database tables. Use the team's confirmed definition and ask which configuration, environment and expected result are involved if the note is ambiguous.
- Name the actual action the member should check, such as reordering candidates by dragging and reading the order after a refresh. Cover the project's current work and pending decisions in the first check-in. In follow-ups, ask about changes, next steps and blockers across open work.
- Propose the smallest create, update or no-change set with source IDs. For authorized writes, preview and archive a sanitized operational note with a stable source ID, then link it in each affected task's `evidence` array. Keep previous evidence and pass the current version. Re-read changed tasks and their graph edges after applying.
- Keep individual questionnaire answers and optional support private. Report workflow bottlenecks by stage, dependency and aggregate pattern. Use the private coaching workflow for explicitly requested learning or help.
