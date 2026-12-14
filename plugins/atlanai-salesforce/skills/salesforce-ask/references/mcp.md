# Connect through Claude

Use [guided setup](onboarding.md) for confirmation, consent and verification.
Prefer an existing Salesforce connection. When a matching connector is already
listed, have the user choose it in `/mcp` and authenticate if needed. For an
account connector use [Claude Connectors](https://claude.ai/customize/connectors).
Never register a duplicate. If SOQL is available, go straight to verification.

## Start the form

For a new connection ask **Production or sandbox?** if unknown. Do not ask
the user to find a URL. Pick the matching read-only SObject Reads endpoint.
Ask **Start Salesforce setup for [environment] on your Claude account?**
Use this confirmation only, adapted to the environment. No commands yet.

> **Start sandbox setup on your Claude account?**
> Claude can fill in the connector name and address. Review the form and
> finish sign-in in your browser. SObject Reads can read objects your account can
> see. I’ll only check the data you requested.
> **Start** · **Cancel**

After approval in Claude Code, use only the corresponding command below.
It requests the web form. Never add a local server, pass secrets, use an
endpoint from chat or replace a managed connector.

Production

    claude mcp add --web salesforce-reads https://api.salesforce.com/platform/mcp/v1/platform/sobject-reads

Sandbox or scratch

    claude mcp add --web salesforce-reads-sandbox https://api.salesforce.com/platform/mcp/v1/sandbox/platform/sobject-reads

If already connected, skip to reload. When the command returns a form instead
of opening it, ask them to expand the command result and open the form.
Never echo account details or dynamic URLs. If a policy, permission or Owner
blocks setup, stop and follow **When blocked**. Only for an unsupported
`--web` option or absent shell, give the manual path below.

## Finish in Claude

Show only the current screen. Stop and wait after each. Link directly to
[Claude Connectors](https://claude.ai/customize/connectors).
For manual setup, look for Salesforce first. If absent, choose **Add → Add
custom connector**. Give the exact name and server address from the chosen
command as two copyable values. Never show both environments.

For a custom form, check the address, continue and select **Use your own
OAuth client**. Enter the registered public client ID only in Claude's form.
If they lack a registration or the form requires a secret, stop and involve
their Salesforce admin. Choose **Connect** and complete Salesforce sign-in and
approval for the intended org. Do not collect browser output.

Ask the user to type `/reload-plugins` in Claude Code, then **ready** to
confirm the intended org. Follow
[verify and resume](onboarding.md#verify-and-resume). Discover the selected
connector's schema and read-only SOQL tool, often `soqlQuery`. If missing,
ask them to check the connector's status in `/mcp`. In Claude web, use
Connectors and return to the chat. Never equate adding a form with access.

## When blocked

Give only the relevant next action. Draft a request when helpful, never send it.

- **Managed account**. Ask a Claude Owner to make the chosen Salesforce
  SObject Reads connector available. Do not work around policy.
- **No registration**. Ask the Salesforce admin to activate SObject Reads
  and register Claude in Headless Toolkit with redirect
  `https://claude.ai/api/mcp/auth_callback` for this environment. Request the public client ID
  privately for Claude’s form. Use the
  [Salesforce admin guide](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/setup-overview.html).
- **My Domain required**. Ask the admin for the approved connector via
  [Salesforce's server guide](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/server-urls.html).
  Never build a custom command from a supplied URL.
- **No Claude account connectors**. Ask the admin for a configured local
  read-only Salesforce MCP connector for Claude Code. Do not reuse a web
  registration with a local callback.

See [Salesforce setup for Claude](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/claude.html),
[SObject Reads](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/references/reference/sobject-reads.html)
and [Claude Code connector setup](https://code.claude.com/docs/en/mcp#add-a-connector-from-your-terminal).
