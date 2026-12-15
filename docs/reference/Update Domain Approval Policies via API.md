Use this workflow to discover and update approval policies for a Socrata domain. The task update call below was observed succeeding in the approvals settings interface. Select task IDs from the target domain each time.

# Prerequisites

Use an authenticated account with the **Manage and configure settings for the Approval workflow** right. The observed browser requests included `X-App-Token` and `X-CSRF-Token`; API key authentication for this specific endpoint has not been verified. The task endpoints are described as private in the engineering documentation, so confirm suitability before relying on them in automation.

# 1. Discover the workflows

```http
GET https://<domain>/api/approvals
Accept: application/json
```

The response is an array of workflows. Select the workflow by `targetAudience` (`public` or `internal`), then inspect its `steps[].tasks[]`. Select the task by `scope` (`official` or `community`) and record its `id` and current `presetState`. If the selection is missing or ambiguous, stop and inspect the response rather than choosing an ID by position. IDs are specific to the domain.

Example response shape (IDs are illustrative):

```json
[
  {
    "id": 7262,
    "targetAudience": "public",
    "steps": [{
      "tasks": [
        {"id": 183969, "scope": "community", "presetState": "rejected"},
        {"id": 183970, "scope": "official", "presetState": "approved"}
      ]
    }]
  }
]
```

# 2. Choose the policy

| `presetState` | Policy |
| - | - |
| `approved` | Automatically approve |
| `pending` | Require manual approval |
| `rejected` | Automatically reject |

The recorded update confirmed `approved` and `pending`. The documentation describes all three values; the recording did not capture an update to `rejected`.

# 3. Update the selected task

Replace `<task-id>` with the ID discovered in step 1 and set the desired state in the body:

```http
PUT https://<domain>/api/approvals?method=updateTask&taskId=<task-id>
Accept: application/json
Content-Type: application/json

{"presetState":"pending"}
```

A successful captured request returned HTTP 200 and the updated task object. Repeat for each audience and scope that needs a different setting. Changing a policy can affect assets already pending in the approval queue; review the [configuration guidance](https://support.socrata.com/hc/en-us/articles/360021671013-Configuring-Approvals) before applying it.

# 4. Verify

Call `GET /api/approvals` again on the same domain. Locate the same audience, scope, and task ID and confirm that `presetState` matches the intended policy. Review the response and approval settings in the UI if the value differs or the request fails.

# Asset update policy

The workflow also contains `approvedResubmissionPolicy`, which controls whether updates to previously approved assets retain their approved state (`maintain_state`) or are resubmitted (`resubmit`). Engineering documentation identifies `PUT /api/approvals/{workflow_id}` as a route for updating this field, but the recorded session did not capture that call. Validate its request format and behavior in a test environment before using it.

# References

- [Approvals architecture and policy values](https://socrata.atlassian.net/wiki/spaces/DOCS/pages/863241311/Approvals+on+transition+to+access+control)

- [Approvals API design](https://socrata.atlassian.net/wiki/spaces/PD/pages/2536800604/EN-51300+core+api+changes)

- [Configuring Approvals](https://support.socrata.com/hc/en-us/articles/360021671013-Configuring-Approvals)

- [Authentication](https://dev.socrata.com/docs/authentication.html)
