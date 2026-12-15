This reference covers Gateway agents, their plugins, and dataset schedules on a Data & Insights domain. Use the agent endpoints to identify Gateways and plugins, and the schedule endpoints to connect those components to datasets and inspect or manage automated updates.

These endpoints require an authenticated account with appropriate domain, Gateway, plugin, and dataset access. The internal API inventory marks the Schedule API’s client-facing status as unclear; confirm with Support and Product before sharing it externally. Examples reflect documented responses and should be validated in the target environment.

# How the pieces fit together

A Gateway agent runs in an environment that can reach the source. Its plugins connect to particular source systems. A dataset schedule references an agent and a plugin namespace to perform an automated import.

A schedule-based inventory identifies datasets with configured schedules, including paused schedules if returned. It does not establish a complete history of one-time imports or datasets whose schedules were removed. Permissions can affect what the caller can see.

# Endpoint reference

Replace `{domain}` with the data domain hostname, `{agent_uid}` with the Gateway UUID, and `{4x4}` with the dataset or plugin view ID as indicated.

| Task | Method and path | Information or action |
| - | - | - |
| List agents | `GET /api/publishing/v1/connection_agent` | Agent IDs, names, status information, versions, and plugin namespaces. |
| Inspect an agent | `GET /api/publishing/v1/connection_agent/{agent_uid}` | Agent details and `resource.namespaces`, including plugin type, name, and plugin view ID where available. |
| Inspect a plugin view | `GET /api/views/{plugin_4x4}` | Internal properties of the plugin view. Obtain its ID from the namespace’s `lens_uid`. |
| List domain schedules | `GET /api/publishing/v1/schedule` | Schedule records, including dataset, source action, cadence, owner, and state. |
| Inspect one schedule | `GET /api/publishing/v1/schedule/{dataset_4x4}` | Current schedule configuration and status for the dataset. |
| Count a user’s schedules for a plugin | `GET /api/publishing/v1/schedule/count?plugin_name={name}&plugin_type={type}&user_id={user_4x4}` | Count for that user and plugin namespace; this is not a domain-wide dataset list. |
| Change cadence | `PUT /api/publishing/v1/schedule/{dataset_4x4}` | Update an existing schedule’s cadence; verify the returned configuration afterward. |
| Create a schedule | `POST /api/publishing/v1/schedule/{dataset_4x4}` | Create a schedule using an appropriate cadence and source action. See the scheduling research for payload examples. |
| Request a run | `PUT /api/publishing/v1/schedule/{dataset_4x4}/run` | Request an immediate run with an empty body; inspect the schedule afterward for state. |
| Transfer schedule ownership | `PATCH /api/publishing/v1/schedule/{dataset_4x4}/chown/{user_4x4}` | Transfer the schedule to the specified user; the troubleshooting reference specifies an empty JSON object as the body. |
| Latest Gateway version | `GET /api/publishing/v1/connection_agent/version` | Find the latest Gateway version; this is not necessarily the installed version of a particular agent. |

Sources: [Gateway permissions test plan](https://socrata.atlassian.net/wiki/spaces/PD/pages/906199247/Test+Plan+for+Gateway+Permissions+Enhancements+Project), [scheduling research and example responses](https://socrata.atlassian.net/wiki/spaces/DOCS/pages/2542733537/Rapid+Deploy+SPIKE+-+Dataset+Scheduling), [troubleshooting API calls](https://socrata.atlassian.net/wiki/spaces/support/pages/1406141071/Handy+API+Calls+for+Troubleshooting), and [cadence guide](https://socrata.atlassian.net/wiki/spaces/CSE/pages/741114487/Setting+Update+Cadences+with+the+Schedule+API).

# Find datasets scheduled through a Gateway

1. Retrieve agents from `https://{domain}/api/publishing/v1/connection_agent` and find the target agent’s `resource.agent_uid`. The Gateway admin page at `https://{domain}/admin/gateway` is another place to find agent IDs.

2. Retrieve schedules from `https://{domain}/api/publishing/v1/schedule`.

3. Select records where `resource.action.type` equals `connection_agent` and `resource.action.parameters.agent_uid` matches the target agent.

4. Read `resource.dataset_name` and `resource.fourfour` for the dataset. Read `resource.action.parameters.namespace.name` and `.type` for the plugin, and `human_path` for the selected source path when supplied.

5. Check `paused`, `paused_due_to_failure`, `last_run`, and `runstate` when determining whether the schedule is operating. A configured relationship alone does not prove a successful recent run.

For example, after saving the schedule response locally as `schedules.json`, this read-only filter prints matching dataset and plugin details:

```bash
jq --arg agent "YOUR-AGENT-UUID" '
  .[] | .resource
  | select(.action.type == "connection_agent"
      and .action.parameters.agent_uid == $agent)
  | {
      dataset_name, fourfour,
      plugin: .action.parameters.namespace,
      source_path: .action.parameters.human_path,
      paused, paused_due_to_failure, last_run, runstate
    }
' schedules.json
```

The example assumes the documented array response. Confirm the shape and any pagination or access limits in your environment before treating the output as complete. [Example response](https://socrata.atlassian.net/wiki/spaces/DOCS/pages/2542733537/Rapid+Deploy+SPIKE+-+Dataset+Scheduling)

# Gateway and plugin information

The agent response can include its `name`, `agent_uid`, version, owner, online/offline timestamps and reason, and `namespaces`. Each namespace identifies a plugin by `type` and `name`; `lens_uid` identifies its associated plugin view when present.

To inspect that view, open `https://{domain}/api/views/{lens_uid}`. The Gateway permissions test plan describes checking properties such as `displayType` and `viewType`. Namespace details and the plugin view do not, by themselves, establish every source credential or configuration parameter. For supported plugin types and parameters, see [Gateway available plugins](https://support.socrata.com/hc/en-us/articles/360033948453-Data-Insights-Gateway-Available-Plugins). [Gateway permissions test plan](https://socrata.atlassian.net/wiki/spaces/PD/pages/906199247/Test+Plan+for+Gateway+Permissions+Enhancements+Project)

# Schedule information and actions

A schedule response can include the dataset name and 4x4, owner, source action, cadence and timezone, last run, next run state, paused state, failure information, and quota-related fields. For Gateway schedules, the action’s parameters identify the agent and plugin namespace. URL-based schedules use a different action and do not require a Gateway.

## Change a cadence

Read the existing schedule first. The following documented request sets a daily 2:00 p.m. cadence in the specified timezone:

```json
{
  "cadence": {
    "cron": "0 14 * * *",
    "timezone": "America/Los_Angeles"
  },
  "cron_in_timezone": true
}
```

Send it as JSON in a `PUT` to `/api/publishing/v1/schedule/{dataset_4x4}`, then GET the schedule to confirm the cadence and timezone. The documented successful response is HTTP 202; confirm the resulting state rather than assuming completion. The cadence guide notes that `cron_in_timezone` appears inside `cadence` in GET responses but is a sibling of `cadence` in this PUT payload. Omitting it can cause the cron value to be interpreted as UTC. [Cadence guide](https://socrata.atlassian.net/wiki/spaces/CSE/pages/741114487/Setting+Update+Cadences+with+the+Schedule+API)

## Create, run, or transfer a schedule

- **Create:** POST a valid schedule definition to the dataset endpoint. The [scheduling research](https://socrata.atlassian.net/wiki/spaces/DOCS/pages/2542733537/Rapid+Deploy+SPIKE+-+Dataset+Scheduling) provides URL and Gateway examples; use the appropriate agent, plugin namespace, source path, and cadence for the target domain.

- **Run:** PUT an empty body to the dataset’s `/run` endpoint. Check `run_requested`, `runstate`, and later results; a request to run is not proof of a successful update. [Scheduling examples](https://socrata.atlassian.net/wiki/spaces/DOCS/pages/2568454215/Copy+of+Tickets+Associated+and+related+information)

- **Transfer ownership:** PATCH the `/chown/{user_4x4}` endpoint with `{}`, then read the schedule and verify the owner. [Troubleshooting API calls](https://socrata.atlassian.net/wiki/spaces/support/pages/1406141071/Handy+API+Calls+for+Troubleshooting)

# Troubleshooting links

- Gateway administration: `https://{domain}/admin/gateway`

- Gateway logs: `https://{domain}/admin/gateway/{agent_uid}/logs`

- Schedules: `https://{domain}/admin/schedules`

- Activity feed: `https://{domain}/admin/activity_feed`

- Revision history: `GET https://{domain}/api/publishing/v1/revision/{dataset_4x4}`

The [Gateway troubleshooting guide](https://socrata.atlassian.net/wiki/spaces/SD/pages/2920644817/Common+Gateway+Failures+and+How+to+Troubleshoot+Them) covers agent, source, plugin, platform, and quota failure points. The [Publishing API guide](https://socrata.atlassian.net/wiki/spaces/support/pages/4152557612/How+to+read+the+Publishing+API) explains revision and schedule fields; revision history is not a complete record of older non-Publishing API import methods.

# Additional references

- [Main Platform APIs and client-facing status](https://socrata.atlassian.net/wiki/spaces/support/pages/2460287017/Main+Platform+APIs)

- [Schedule API specification](https://socrata.github.io/apis/schedule.yaml)

- [Informatics schedules dataset](https://informatics.data.socrata.com/d/53ss-ufuf/)
