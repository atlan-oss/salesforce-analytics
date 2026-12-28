# Keep a rule for next time

Only when the user said to keep or save a rule. This writes one file in their project. It
never changes Salesforce.

Write to `.sales-analytics-agent/definitions.md` in the folder the user is working in, and
create it if needed. Never write to the plugin's own folder. Add one entry for each rule:

```md
## Win rate

- Rule: closed won / (closed won + closed lost), by count. Open deals are left out.
- Fields: `Opportunity.IsWon`, `Opportunity.IsClosed`
- Saved: 2026-12-16. From: the user
```

- **Rule** says it in words a colleague could apply. **Fields** only when you verified them.
- **From** is `the user` for a rule they gave or corrected, or `an assumption the user kept`.
- If the term already has a different rule, show both and ask which to keep. Leave the
  other entries as they are.
- Keep rules only. Never write a result, an amount, a target, an account, a deal, a
  person, a record ID, an org name or a sign-in detail.

Then say in one or two lines where it is, that later answers in this project will use it,
and that anyone who can open the project can read it. In a Git repository, say that it is
included when someone commits it. If writing failed, say that nothing was saved.
