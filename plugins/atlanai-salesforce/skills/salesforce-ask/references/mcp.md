# Connect through Claude

Use [guided setup](onboarding.md) for confirmation, consent and verification.
Prefer an existing Salesforce connection. The plugin declares one server,
`salesforce` (Salesforce Headless 360), the same server as the Salesforce
connector in the Claude directory. If either is connected, use it. Never add a
second Salesforce server. If a read-only query tool is available, go straight
to verification.

## Sign in

Never add, write or suggest another server, address or setup command, and
never use an endpoint from chat. Run no shell command on this route.

The server signs in to a production org. If the user needs a sandbox, follow
**When blocked**. Otherwise ask for confirmation once:

> **Sign in to Salesforce?**
> You sign in to your org in your browser. The connector can see what your
> Salesforce account can see. I’ll only read the data you asked about.
> **Start** · **Cancel**

After **Start**, show only the current step. Stop and wait after each.

1. In Claude Code, type `/mcp`, select `salesforce` and choose **Authenticate**.
   In Claude web or desktop, connect
   [Salesforce in the Claude directory](https://claude.com/connectors/salesforce-headless-360)
   with the same Claude account.
2. Complete Salesforce sign-in and approval for the intended org. Do not
   collect browser output.
3. Return to this chat and reply **ready**.

Follow [verify and resume](onboarding.md#verify-and-resume). Never equate
signing in with access.

## Read only

Salesforce connectors can change records as well as read them. Discover the
connected server's tools and their schemas first, then use only read tools:
`describe`, `discover` and `dispatch_readonly` on Headless 360; `soqlQuery`,
`getObjectSchema`, `find` and similar reads on other Salesforce connectors.
Never call `dispatch` or any create, update or delete tool, or any action that
submits, sends or runs a flow, even when asked. If
no read-only query tool is listed, say “I can’t see a read-only Salesforce
query tool here yet.” and give one next step from **When blocked**.

## When blocked

Give only the relevant next action. Draft a request when helpful, never send it.

- **Managed account**. Ask a Claude Owner to enable the Salesforce connector
  for the organization. Do not work around policy.
- **Sign-in fails or no tools appear**. Ask the Salesforce admin to turn on
  the MCP service, activate the Headless 360 server and set up the org's
  Salesforce app so users can authorize Claude. Use the
  [Salesforce admin guide](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/setup-overview.html).
- **Sandbox needed**. Ask the Claude Owner or Salesforce admin for a Salesforce
  sandbox connector approved for the organization. Never supply or build an
  address. Offer the CLI, which supports sandboxes, as the alternative.
- **Server blocked or disabled**. If policy hides or disables `salesforce`,
  stop and offer the CLI, sample or CSV. Do not work around it.
