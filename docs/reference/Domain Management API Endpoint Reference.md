This reference groups domain management API calls found in internal documentation and Teams. Verify current behavior, access requirements, and HTTP methods in the target environment before use; several references are historical or describe planned work.

# Organizations and domain creation

| Call | Purpose and notes | Source |
| --- | --- | --- |
| `POST /api/organizations` | Create an organization. The 2021 example requires superadmin and accepts Basic auth. | [Domain API inventory](https://socrata.atlassian.net/wiki/spaces/PD/pages/1383794348/API+Endpoints+for+Adding+Configuring+Domain) |
| `POST /api/domains` | Create a domain with `organizationId`, `shortName`, `name`, and `cname`. The source notes an old Core PR blocker; verify current status. | [Domain API inventory](https://socrata.atlassian.net/wiki/spaces/PD/pages/1383794348/API+Endpoints+for+Adding+Configuring+Domain) |
| `DomainsService.createAndInitialize` | Service method described as creating a domain and initial configuration records. The source does not provide a complete HTTP request. | [Rapid Deploy spike](https://socrata.atlassian.net/wiki/spaces/PD/pages/2543550620/Rapid+Deploy+SPIKE+-+Create-Update-Delete+Domain+APIs) |

# Configuration sets and properties

| Call | Purpose and notes | Source |
| --- | --- | --- |
| `GET /api/configurations.json?type={type}&defaultOnly=true&merge=false` | Read the domain’s default configuration of a given type without merging parent configurations. | [Configuration overview](https://socrata.atlassian.net/wiki/spaces/PD/pages/2413396105/How+are+Domains+Configured) |
| `POST /configurations` | Create a configuration set. A Teams example uses local Core at `localhost:8081` and domain-admin credentials. | [Teams example](https://teams.microsoft.com/l/message/19%3A51865b3bbe5c497c9bf37fc1e88a6da7%40thread.tacv2/1782850692002?groupId=102da3ef-c928-4a59-afe5-f0d51e6443dd&tenantId=7cc5f0f9-ee5b-4106-a62d-1b9f7be46118&createdTime=1782850692002&parentMessageId=1782850692002) |
| `POST /configurations/{id}/properties` | Add a property with `name` and `value` to a configuration set; shown against local Core. | [Teams example](https://teams.microsoft.com/l/message/19%3A51865b3bbe5c497c9bf37fc1e88a6da7%40thread.tacv2/1782850692002?groupId=102da3ef-c928-4a59-afe5-f0d51e6443dd&tenantId=7cc5f0f9-ee5b-4106-a62d-1b9f7be46118&createdTime=1782850692002&parentMessageId=1782850692002) |
| `PUT /configurations/{id}/properties/{property}.json` | Update a property. An older example uses internal Core, `X-Socrata-Host`, VPN, and superadmin credentials. | [Domain Configuration](https://socrata.atlassian.net/wiki/spaces/~92228439/pages/1075315219/Domain+Configuration) |

# Approval workflows

| Call | Purpose and notes | Source |
| --- | --- | --- |
| `GET /api/approvals` | List domain workflows. A direct-Core example uses `/approvals.json` with `X-Socrata-Host`. | [Approvals inventory](https://socrata.atlassian.net/wiki/spaces/PD/pages/2536800604/EN-51300+core+api+changes), [internal approvals ticket](https://socrata.atlassian.net/browse/EN-99122) |
| `GET /api/approvals/{workflowId}` | Read a workflow. | [Approvals inventory](https://socrata.atlassian.net/wiki/spaces/PD/pages/2536800604/EN-51300+core+api+changes) |
| `POST /api/approvals` | Create a workflow directly. | [Approvals inventory](https://socrata.atlassian.net/wiki/spaces/PD/pages/2536800604/EN-51300+core+api+changes) |
| `POST /api/approvals?method=createApprovalsWorkflow` | Create a workflow from `communityState`, `officialState`, and `targetAudience`. Internal audience requires the `strict_permissions` flag, according to the ticket. | [Public approvals](https://socrata.atlassian.net/browse/EN-99119), [internal approvals](https://socrata.atlassian.net/browse/EN-99122) |
| `PUT /api/approvals/{workflowId}` | Update workflow attributes. The source does not confirm that this updates community or official task states. | [Approvals inventory](https://socrata.atlassian.net/wiki/spaces/PD/pages/2536800604/EN-51300+core+api+changes) |
| `GET /api/views/{4x4}/approvals?method=guidance` | Retrieve guidance for an individual asset, rather than domain-wide defaults. | [Approvals inventory](https://socrata.atlassian.net/wiki/spaces/PD/pages/2536800604/EN-51300+core+api+changes) |

Example direct-Core workflow creation request. Check whether a workflow already exists before creating one. `approved` means auto-approve, `pending` means manual review, and `rejected` means auto-reject. [Public approvals ticket](https://socrata.atlassian.net/browse/EN-99119)

```http
POST {CORE}/approvals.json?method=createApprovalsWorkflow
X-Socrata-Host: {domainCname}
Content-Type: application/json

{"communityState":"approved","officialState":"approved","targetAudience":"public"}
```

# Modules

The configuration overview lists these routes but does not specify their HTTP methods.

| Call | Purpose | Source |
| --- | --- | --- |
| `/api/modules` | List domain modules and descriptions. | [Configuration overview](https://socrata.atlassian.net/wiki/spaces/PD/pages/2413396105/How+are+Domains+Configured) |
| `/api/modules/{moduleName}` | List domains where a module is enabled. | [Configuration overview](https://socrata.atlassian.net/wiki/spaces/PD/pages/2413396105/How+are+Domains+Configured) |
| `/api/domains/{cnameOrId}/modules` | Report module enablement states for a domain. | [Configuration overview](https://socrata.atlassian.net/wiki/spaces/PD/pages/2413396105/How+are+Domains+Configured) |
| `/api/domains/{cnameOrId}/modules/{moduleName}?method=enable` or `method=disable` | Enable or disable a module on a domain. | [Configuration overview](https://socrata.atlassian.net/wiki/spaces/PD/pages/2413396105/How+are+Domains+Configured) |
| `/api/cohorts/{cohortShortName}/modules/{moduleName}` | Report module state across a cohort. | [Configuration overview](https://socrata.atlassian.net/wiki/spaces/PD/pages/2413396105/How+are+Domains+Configured) |
| `/api/cohorts/{cohortShortName}/modules/{moduleName}?method=enable` or `method=disable` | Enable or disable a module across a cohort. | [Configuration overview](https://socrata.atlassian.net/wiki/spaces/PD/pages/2413396105/How+are+Domains+Configured) |

The older [domain API inventory](https://socrata.atlassian.net/wiki/spaces/PD/pages/1383794348/API+Endpoints+for+Adding+Configuring+Domain) also lists a call for adding a module, but the method name is malformed in the source and needs verification.

# Feature flags and contracts

| Call | Purpose and notes | Source |
| --- | --- | --- |
| `GET /api/domains/{cname}/feature_flags.json` | Read a domain’s feature flags. | [Teams feature flags](https://teams.microsoft.com/l/message/19%3a50214abba6324729a41177a8a791dd86%40thread.tacv2/1680920097294?groupId=102da3ef-c928-4a59-afe5-f0d51e6443dd&createdTime=1704110215000) |
| `POST /internal/domains/{targetCname}/set_feature_flags.json` | Set one or more flags. An older example uses a superadmin browser session, CSRF token, and session cookies. | [Domain API inventory](https://socrata.atlassian.net/wiki/spaces/PD/pages/1383794348/API+Endpoints+for+Adding+Configuring+Domain) |
| `/api/domains/{cname}/expectations` | Domain contract expectations. The Teams reference gives the path but not its full response or HTTP method. | [Teams domain expectations](https://teams.microsoft.com/l/message/19%3a1c4aa48aaac84f758d68aa5554f45a8f%40thread.tacv2/1660845529885?groupId=102da3ef-c928-4a59-afe5-f0d51e6443dd&createdTime=1701537132000) |

The [manual domain creation guide](https://socrata.atlassian.net/wiki/spaces/support/pages/5210144876/Manual+Domain+Creation) provides a current operational checklist for configurations, contracts, approvals, and users. The [auto-create technical design](https://socrata.atlassian.net/wiki/spaces/PD/pages/4559273989/Auto-create+domains+-+Technical+Design+Document) describes a newer domain-management service; its proposed routes and deployment status require separate verification.

# Configuration contracts and enforcement

A configuration contract specifies desired domain settings. A **provision** is an individual setting, and an **expectation** associates a contract with a domain. A **variance** is a mismatch between the contract and current settings; a configuration gate records an intentional variance. The supervisor audits and caches variances, but does not itself enforce them. [Supervisor overview](https://socrata.atlassian.net/wiki/spaces/ONCALL/pages/4189519873/Configuration+Contracts+Supervisor+Overview)

| Surface or call | Purpose and limitations | Source |
| --- | --- | --- |
| `/internal/config_contracts` | Internal panel for the contract list and editing; the 2026 project spec describes it as superadmin-only. This is a UI route. | [Bulk push specification](https://socrata.atlassian.net/wiki/spaces/HW/pages/5194809486/Configuration+Contracts+Bulk+Push+Visibility+and+Rollback), [Teams discussion](https://teams.microsoft.com/l/message/19%3af2d8d7140f324bc1bc8d5930cce49199%40thread.tacv2/1576886135037?groupId=1594f860-4f20-40b5-9977-28f814ecaedc&createdTime=1697903926000) |
| `/internal/domains/{cname}/config_contracts` | Domain-specific internal-panel view to select and enforce contracts. This is a UI route, not a documented API call. | [HIPAA and CJIS instructions](https://socrata.atlassian.net/wiki/spaces/support/pages/1055555816/Configuring+domains+for+HIPAA+CJIS) |
| `/api/domains/{cname}/expectations` | Domain expectation lookup referenced in Teams; HTTP method and response details were not established. | [Teams expectations reference](https://teams.microsoft.com/l/message/19%3a1c4aa48aaac84f758d68aa5554f45a8f%40thread.tacv2/1660845529885?groupId=102da3ef-c928-4a59-afe5-f0d51e6443dd&createdTime=1701537132000) |
| `ConfigContractsController#enforce` → `enforce!` | The November 2026 specification identifies this as the single-domain enforcement path. It does not give the full HTTP route, method, or payload. | [Bulk push specification](https://socrata.atlassian.net/wiki/spaces/HW/pages/5194809486/Configuration+Contracts+Bulk+Push+Visibility+and+Rollback) |
| `enforce_on_multiple_domains!`, `enforce_on_cohort!` | Library methods, not verified production API calls. The November 2026 spec says bulk methods were mock-tested but failed against real Core and identifies gate-related issues. Confirm current status before relying on them. | [Bulk push specification](https://socrata.atlassian.net/wiki/spaces/HW/pages/5194809486/Configuration+Contracts+Bulk+Push+Visibility+and+Rollback) |

## Operational notes

- Attach the appropriate contract and explicitly enforce it; editing a contract does not automatically update domains that already hold it. The [manual creation guide](https://socrata.atlassian.net/wiki/spaces/support/pages/5210144876/Manual+Domain+Creation) identifies the applicable TIR tier contracts and says to ask the implementer if the tier is unknown.

- The November 2026 specification says single-domain enforcement writes provisions one at a time and records no prior values. It warns that this can pin defaults, and that conflicts between contracts can make the last applied setting win. Gates should be respected; inspect conflicts and intended exceptions before enforcement. [Bulk push specification](https://socrata.atlassian.net/wiki/spaces/HW/pages/5194809486/Configuration+Contracts+Bulk+Push+Visibility+and+Rollback)

- A later [Hackweek update](https://socrata.atlassian.net/wiki/spaces/HW/pages/5210538120/Hackweek+Projects+2026) says “Enforce on Domains” shipped November 18 and reports a successful staging run. The earlier specification describes future rollback and background processing as later phases, so do not assume those features are available without checking the current implementation.

- A [Teams support discussion](https://teams.microsoft.com/l/message/19%3a1c4aa48aaac84f758d68aa5554f45a8f%40thread.tacv2/1758036833034?groupId=102da3ef-c928-4a59-afe5-f0d51e6443dd&createdTime=1758036834000) illustrates troubleshooting a failed enforcement with a request ID; use the Sumo reference to trace the request.
