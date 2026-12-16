# Socrata API Scripts Inventory

**Updated:** December 9, 2026  
**Base Repository:** `<repo-root>/`

---

## Table of Contents

1. [Requests (Read & Write)](#requests)
   - [Configuration Management](#configuration-management)
   - [Domain Management](#domain-management)
   - [User Management](#user-management)
   - [Data Management](#data-management)
   - [Story Management](#story-management)
2. [Workflows](#workflows)
3. [Utilities](#utilities)
4. [Authentication Patterns](#authentication-patterns)

---

## Approvals Workflow

**Reference:** `Update Domain Approval Policies via API.md`

### Update Approval Policies

**Workflow:** Discover and update approval policies for a domain

**Prerequisites:**
- Account with "Manage and configure settings for the Approval workflow" right
- Use `X-App-Token` and `X-CSRF-Token` headers
- These are private API endpoints

**Steps:**

1. **Discover workflows** - GET `/api/approvals` to list all workflows
2. **Choose policy** - Select task by `scope` (community/official) and policy (`approved`/`pending`/`rejected`)
3. **Update task** - PUT `/api/approvals?method=updateTask&taskId={id}` with new `presetState`
4. **Verify** - GET `/api/approvals` again to confirm change

**Policy Values:**
- `approved` - Automatically approve
- `pending` - Require manual approval
- `rejected` - Automatically reject

**Asset Update Policy:**
- `maintain_state` - Updates retain approved status
- `resubmit` - Updates are resubmitted for approval

**Status:** ✅ Documented (no scripts yet)

---

## Master Script: socrata-api-runner.py

**Location:** `/api/socrata-api-runner.py`

This parameterized script provides a unified interface for all common Socrata API operations. All variables (domain, config-id, properties, etc.) are editable via command-line arguments.

### Features
- Cookie-based authentication (from env var `SOCRATA_COOKIE`)
- Multiple output formats: JSON, table, summary
- Single entry point for 8+ API operations
- Error handling with detailed messages
- No hardcoded credentials

### Available Commands

| Command | Purpose | Editable Variables |
|---------|---------|-------------------|
| `get-configs` | List all configurations | domain, format |
| `create-config` | Create new configuration | domain, type, name, default |
| `update-property` | Add/update config property | domain, config-id, name, value |
| `get-users` | List users on domain | domain, offset, limit, format |
| `add-users` | Invite/add users to role | domain, role-id, emails |
| `get-datasets` | List all datasets | domain, format |
| `search-stories` | Search stories by query | domain, query, format |
| `get-approvals` | List approval workflows | domain, format |
| `update-approval` | Update approval policy | domain, task-id, preset-state |
| `get-agents` | List Gateway agents | domain, format |
| `get-agent` | Get agent details | domain, agent-uid, format |
| `get-schedules` | List all dataset schedules | domain, format |
| `get-schedule` | Get schedule for dataset | domain, dataset-4x4, format |
| `update-schedule` | Update schedule cadence | domain, dataset-4x4, cron, timezone |
| `run-schedule` | Request immediate schedule run | domain, dataset-4x4 |
| `transfer-schedule` | Transfer schedule ownership | domain, dataset-4x4, user-4x4 |

### Quick Examples

```bash
# List configurations
python3 socrata-api-runner.py get-configs --domain tyler-edp.demo.socrata.com

# Create Okta config
python3 socrata-api-runner.py create-config \
  --domain tyler-edp.demo.socrata.com \
  --type okta \
  --name "Okta" \
  --default

# Update property
python3 socrata-api-runner.py update-property \
  --domain tyler-edp.demo.socrata.com \
  --config-id 1234 \
  --name "suppress_robots" \
  --value "true"

# Get users as table
python3 socrata-api-runner.py get-users \
  --domain tyler-edp.demo.socrata.com \
  --format table

# Update approval policy
python3 socrata-api-runner.py update-approval \
  --domain tyler-edp.demo.socrata.com \
  --task-id 183970 \
  --preset-state pending
```

### Authentication

Set environment variable:
```bash
export SOCRATA_COOKIE='_core_session_id=...;socrata-csrf-token=...;...'
```

Or pass via arguments:
```bash
python3 socrata-api-runner.py get-configs \
  --domain tyler-edp.demo.socrata.com \
  --cookie '...' \
  --csrf '...'
```

### Output Formats

- `--format json` (default for creates) - Pretty-printed JSON
- `--format table` (default for lists) - Columnar table with 20-row limit
- `--format summary` - Brief summary (item count, keys)

### Implementation Notes

- Automatically extracts CSRF token from cookie string
- Handles native JSON objects in property values (not stringified)
- Implements pagination for user lists (default: offset=0, limit=10000)
- Returns HTTP 200+ on success, HTTP 4xx/5xx on error
- Stdin/stdout friendly for piping and scripting

---

## Nacho Request Monitor - API Patterns

**Location:** `requests/data-management/NACHO_REQUEST_MONITOR_API_PATTERNS.md`  
**Status:** 📋 Analyzed and documented  
**Purpose:** Chrome extension for capturing and analyzing Socrata API requests

### Overview

The Nacho Request Monitor extension captures HTTP requests on Socrata data portals and classifies them by:
- API version (v3, v2.1, v2.0)
- Resource type (view, query, export, catalog, publish)
- Operation (read, query, create, update, delete)
- Data format (JSON, CSV, GeoJSON, RDF)
- Error category (auth, rate-limit, client, server)

### Key Findings

#### Monitored Endpoints

| Pattern | Version | Type | Purpose |
|---------|---------|------|---------|
| `/api/views/{4x4}` | v3 | View | Dataset metadata |
| `/api/views/{4x4}/rows` | v3 | Query | SoQL queries |
| `/api/views/{4x4}/rows.{fmt}` | v3 | Export | Data export |
| `/resource/{4x4}` | v2.1 | Data | Resource endpoint |
| `/api/catalog/v1` | v2.1 | Catalog | Catalog API |
| `/api/publishing/v1` | Pub | Publish | Schedules & agents |

#### Request Capture Logic

1. **Trigger**: Request has `X-Socrata-RequestId` response header
2. **Filter**: Only non-200 status codes logged
3. **Cookies**: Captures `_frontend_session` and `socrata-csrf-token`
4. **Duration**: Measures elapsed time from request start
5. **Domain**: Verifies request matches active tab domain
6. **Retention**: Configurable (default 7 days)

#### Socrata Cases Integration

- **Dataset**: `informatics.data.socrata.com/resource/83s7-gkvh`
- **Query**: `$limit=1000&$order=modifiedon DESC`
- **Fields**: Case ID, title, status, priority, assignee, dates
- **Methods**: `fetchCases()` and `fetchCasesForUser(username)`

### Data Captured Per Request

```
{
  url, method, status, timestamp,
  X-Socrata-RequestId,
  domain, duration (ms),
  _frontend_session cookie,
  socrata-csrf-token,
  apiVersion, resourceType, operation, format, errorCategory
}
```

### Error Classification

```
401/403    → auth (authentication/authorization)
429        → rate-limit (too many requests)
4xx        → client (bad request)
5xx        → server (server error)
```

---

## Gateway & Schedule API

**Location:** `requests/data-management/GATEWAY_SCHEDULE_API_REFERENCE.md`  
**Status:** 📋 Documented and integrated into master script

### Overview

Gateway agents run in environments that reach data sources. Their plugins connect to source systems. Dataset schedules reference agents and plugins to perform automated imports on a cadence.

### Commands Available (via socrata-api-runner.py)

#### Agent Operations

**List all Gateway agents:**
```bash
python3 socrata-api-runner.py get-agents --domain tyler-edp.demo.socrata.com
```

**Get details for specific agent:**
```bash
python3 socrata-api-runner.py get-agent \
  --domain tyler-edp.demo.socrata.com \
  --agent-uid "12345678-abcd-1234-abcd-1234567890ab"
```

#### Schedule Operations

**List all schedules on domain:**
```bash
python3 socrata-api-runner.py get-schedules --domain tyler-edp.demo.socrata.com --format table
```

**Get schedule for specific dataset:**
```bash
python3 socrata-api-runner.py get-schedule \
  --domain tyler-edp.demo.socrata.com \
  --dataset-4x4 nc67-uf89
```

**Update schedule cadence (daily at 2 PM PT):**
```bash
python3 socrata-api-runner.py update-schedule \
  --domain tyler-edp.demo.socrata.com \
  --dataset-4x4 nc67-uf89 \
  --cron "0 14 * * *" \
  --timezone "America/Los_Angeles"
```

**Request immediate schedule run:**
```bash
python3 socrata-api-runner.py run-schedule \
  --domain tyler-edp.demo.socrata.com \
  --dataset-4x4 nc67-uf89
```

**Transfer schedule ownership:**
```bash
python3 socrata-api-runner.py transfer-schedule \
  --domain tyler-edp.demo.socrata.com \
  --dataset-4x4 nc67-uf89 \
  --user-4x4 "user-4x4-id"
```

### Endpoints Reference

| Task | Method & Path | Purpose |
|------|---------------|---------|
| List agents | `GET /api/publishing/v1/connection_agent` | All Gateway agents, names, status, plugins |
| Get agent | `GET /api/publishing/v1/connection_agent/{agent_uid}` | Agent details, namespaces, plugin info |
| Inspect plugin view | `GET /api/views/{plugin_4x4}` | Plugin internal properties |
| List schedules | `GET /api/publishing/v1/schedule` | All schedules, cadence, state |
| Get schedule | `GET /api/publishing/v1/schedule/{dataset_4x4}` | Specific dataset schedule config |
| Update cadence | `PUT /api/publishing/v1/schedule/{dataset_4x4}` | Change cron schedule |
| Request run | `PUT /api/publishing/v1/schedule/{dataset_4x4}/run` | Immediate execution |
| Transfer ownership | `PATCH /api/publishing/v1/schedule/{dataset_4x4}/chown/{user_4x4}` | Ownership transfer |

### Cadence Format

Schedules use cron expressions with timezone support:

```json
{
  "cadence": {
    "cron": "0 14 * * *",
    "timezone": "America/Los_Angeles"
  },
  "cron_in_timezone": true
}
```

**Common cadences:**
- `0 14 * * *` - Daily at 2 PM
- `0 0 * * 0` - Weekly Sunday at midnight
- `0 0 1 * *` - Monthly on 1st at midnight
- `0 */6 * * *` - Every 6 hours

### Key Concepts

- **Agent**: Gateway running in customer environment
- **Plugin**: Connection type (Salesforce, SQL Server, etc.)
- **Schedule**: Automated import cadence for a dataset
- **Action type**: `connection_agent` for Gateway imports
- **Runstate**: Current schedule execution state (running, succeeded, failed, etc.)

### Troubleshooting URLs

```
Gateway admin: https://{domain}/admin/gateway
Gateway logs:  https://{domain}/admin/gateway/{agent_uid}/logs
Schedules:     https://{domain}/admin/schedules
Activity feed: https://{domain}/admin/activity_feed
```

### See Also

- Full reference: `requests/data-management/GATEWAY_SCHEDULE_API_REFERENCE.md`
- Schedule API spec: https://socrata.github.io/apis/schedule.yaml
- Gateway troubleshooting: Confluence (internal)

---

## Requests

### Configuration Management

**Directory:** `requests/configurations/`

#### `get-configurations-cookie-auth.py`
- **Purpose:** Fetch all configurations from a Socrata domain
- **Method:** GET `/api/configurations/`
- **Auth:** Cookie-based (hardcoded or env var `SOCRATA_COOKIE`)
- **Input:** `--domain`, `--path`, `--out` (optional)
- **Output:** JSON with 15+ default configurations, properties
- **Status:** ✅ Working
- **Example:**
  ```bash
  python3 get-configurations-cookie-auth.py --out /tmp/configs.json
  ```

#### `post-configuration-cookie-auth.py`
- **Purpose:** Create new configuration or add/update properties
- **Methods:** POST `/api/configurations/`, POST `/api/configurations/{id}/properties`, PUT `/api/configurations/{id}/properties/{property}`
- **Auth:** Cookie-based with automatic CSRF token extraction
- **Input:** `--domain`, `--data` (inline JSON or `@file.json`)
- **Output:** Created configuration or property object
- **Status:** ✅ Working (Note: Use native objects for complex values, not JSON strings)
- **Example:**
  ```bash
  python3 post-configuration-cookie-auth.py --data '{"type":"okta","name":"Okta","default":true}'
  ```

---

### Domain Management

**Directory:** `requests/domain-management/`  
**Status:** 🔄 Endpoints documented, scripts not yet implemented

Endpoints available but not yet scripted:
- `POST /api/organizations` - Create organization
- `POST /api/domains` - Create domain
- `GET /api/domains/{cname}/feature_flags.json` - Read feature flags
- `POST /internal/domains/{cname}/set_feature_flags.json` - Set feature flags
- `GET /api/domains/{cname}/expectations` - View contracts
- Configuration contract enforcement methods

**Reference:** See main documentation for endpoint details and requirements.

---

### User Management

**Directory:** `requests/user-management/`

#### Remove Roles

**Directory:** `requests/user-management/remove-roles/`

##### `remove-user-role-cookie-auth.py`
- **Purpose:** Remove a single user from a role
- **Method:** DELETE `/api/roles/{role_id}/users/{user_id}`
- **Auth:** Cookie-based with CSRF header
- **Features:** Dry-run mode (default), confirmation prompt
- **Status:** ✅ Working
- **Example:**
  ```bash
  python3 remove-user-role-cookie-auth.py --dry-run  # Preview
  python3 remove-user-role-cookie-auth.py --execute  # Execute with confirmation
  ```

##### `remove-users-from-roles.py`
- **Purpose:** Batch remove users from roles
- **Method:** DELETE `/api/roles/{role_id}/users/{user_id}` (per user)
- **Auth:** HTTP Basic (API key/secret)
- **Input:** `users/users-with-roles.json` (batch file)
- **Features:** Dry-run, confirmation, error recovery, summary report
- **Status:** ✅ Working, production tested
- **Example:**
  ```bash
  python3 remove-users-from-roles.py --dry-run --test-one
  python3 remove-users-from-roles.py --execute
  ```

##### `remove-users-maryland-cookie-auth.py`
- **Purpose:** Batch remove users (Maryland domain specific)
- **Method:** DELETE (batch)
- **Auth:** Browser cookies via `browser_cookie3`
- **Input:** Domain-specific users list
- **Features:** Dry-run, confirmation, browser cookie fallback
- **Status:** ✅ Working
- **Notes:** Domain-specific configuration; duplicates core remove-users-from-roles logic

##### `verify-roles-removed.py` / `verify-users-removed.py`
- **Purpose:** Verify user removals were successful
- **Method:** GET `/api/users`
- **Auth:** HTTP Basic
- **Status:** ✅ Available for verification

#### Get Community Users

**Directory:** `requests/user-management/get-community-users/`

##### `catalog-users-cookie-auth.py`
- **Purpose:** Get users from catalog API (all users on a domain)
- **Method:** GET `/api/catalog/v1/users`
- **Auth:** Cookie-based
- **Input:** `--domain`, `--offset`, `--limit`, `--out`
- **Output:** JSON array of users (1,000+ per domain)
- **Status:** ✅ Working
- **Data Returned:**
  ```json
  {
    "id": "user_id",
    "screen_name": "username",
    "email": "user@example.com",
    "flags": ["siteMember", "disabled"],
    "role_name": "Role Name",
    "role_id": 12345,
    "site_member": true,
    "community_member": false,
    "last_authenticated_at": 1796688241,
    "disabled_at": 1755626532
  }
  ```
- **Example:**
  ```bash
  python3 catalog-users-cookie-auth.py --out users.json
  python3 catalog-users-cookie-auth.py --domain datahub.austintexas.gov
  ```

##### `get-community-users.py` / `get-community-users-simple.py`
- **Purpose:** Get community/portal users
- **Status:** ⚠️ Check if still in use

#### Add Users to Role

**Using Master Script:**

##### `add-users` (via socrata-api-runner.py)
- **Purpose:** Invite and add users to a role
- **Method:** POST `/api/future_accounts?method=createMultiple`
- **Auth:** Cookie-based with CSRF token
- **Input:** `--role-id`, `--emails` (comma or semicolon-separated)
- **Output:** JSON with created email addresses
- **Status:** ✅ Working
- **Example:**
  ```bash
  python3 socrata-api-runner.py add-users \
    --domain orleansparishsdla-impl.data.socrata.com \
    --role-id 24626 \
    --emails "user1@example.com,user2@example.com"
  ```
- **Response:**
  ```json
  {
    "created": [
      "user1@example.com",
      "user2@example.com"
    ]
  }
  ```
- **Notes:** 
  - Invites users to specified role
  - Accepts comma or semicolon-separated emails
  - Returns array of successfully created addresses
  - Requires admin/user-management permission

#### RDW User Management

**Directory:** `requests/user-management/rdw/`

##### `update_user_access.py` / `update_user_access-paging.py`
- **Purpose:** Update user access levels on RDW domain
- **Auth:** HTTP Basic
- **Features:** Paging support (suffix `-paging`)
- **Status:** ✅ Available for RDW-specific operations
- **Notes:** Domain-specific to RDW; check if applicable to other domains

---

### Data Management

**Directory:** `requests/data-management/`

#### Dataset Export

**Directory:** `requests/data-management/dataset-exporter/`

##### `dataset-exporter-cookie-auth.py`
- **Purpose:** Export all datasets from a domain to CSV files
- **Method:** GET `/api/datasets.json`
- **Auth:** Cookie-based with browser_cookie3 fallback
- **Features:** Automatic file naming by domain/date, batch export
- **Status:** ✅ Working
- **Output:** CSV files per domain, metadata log
- **Example:**
  ```bash
  python3 dataset-exporter-cookie-auth.py
  ```

##### `dataset-exporter.py`
- **Purpose:** Export datasets (HTTP Basic variant)
- **Status:** ⚠️ Older version; use cookie-auth version if possible

#### Dataset Lister

**Directory:** `requests/data-management/dataset-lister/`

##### `dataset-lister-cookie-auth.py`
- **Purpose:** GET/list datasets from domain
- **Method:** GET `/api/datasets.json`
- **Auth:** Cookie-based
- **Features:** Optional filtering, output to file
- **Status:** ✅ Working
- **Example:**
  ```bash
  python3 dataset-lister-cookie-auth.py --out datasets.json
  ```

##### `dataset-lister.py`
- **Purpose:** Dataset lister (HTTP Basic variant)
- **Status:** ⚠️ Older version

#### Paged CSV Export

**Directory:** `requests/data-management/paged-csv-export/`

##### `paged-export-cookie-auth.py`
- **Purpose:** Large-scale CSV export with paging (handles 50GB+ datasets)
- **Method:** GET `/resource/{4x4}.csv` with `$offset` and `$limit`
- **Auth:** Cookie-based
- **Features:** Automatic pagination, resume capability, large file handling
- **Status:** ✅ Working, production tested
- **Notes:** Use for very large exports; standard export may timeout
- **Example:**
  ```bash
  python3 paged-export-cookie-auth.py --dataset nc67-uf89 --out large_export.csv
  ```

##### `paged-export.py`
- **Purpose:** Paged export (HTTP Basic variant)
- **Status:** ⚠️ Older version

#### Revision & Metadata

**Directory:** `requests/data-management/revision-and-metadata/`

##### `create_simple_dataset.py`
- **Purpose:** Create a new dataset with metadata
- **Method:** POST `/api/views`
- **Auth:** HTTP Basic
- **Input:** Metadata fields, data source
- **Status:** ✅ Working
- **Example:** Create dataset with name, description, tags

##### `create_new_dataset_customer.py` / `customer_original.py`
- **Purpose:** Customer-specific dataset creation workflows
- **Status:** ✅ Available for specialized workflows
- **Notes:** May be customer-specific; check requirements

##### `socrata_py_metadata_update.py`
- **Purpose:** Update existing dataset metadata (description, tags, columns)
- **Method:** PUT `/api/views/{4x4}`
- **Auth:** HTTP Basic
- **Status:** ✅ Working

#### Publish/Import Datasets

**Directory:** `requests/data-management/publish-datasets/` (formerly `m-smith/`)

##### `publish_to_open_data.py`
- **Purpose:** Publish/import dataset to Socrata
- **Method:** POST `/api/views` with CSV data
- **Auth:** HTTP Basic
- **Input:** CSV file, metadata
- **Status:** ✅ Core publishing script
- **Example:**
  ```bash
  python3 publish_to_open_data.py --file data.csv --domain data.example.com
  ```

##### `publish_to_open_data_updated.py`
- **Purpose:** Updated publisher with enhanced features
- **Status:** ✅ Recommended over original

##### `publish_to_open_data_csv_revision.py`
- **Purpose:** Publish/update with CSV revision support
- **Method:** PUT to revision endpoint
- **Status:** ✅ For updating existing datasets via CSV

##### `get_schema.py`
- **Purpose:** Retrieve dataset schema/column structure
- **Method:** GET `/api/views/{4x4}`
- **Status:** ✅ Useful for schema inspection

##### `test_complexity_limit.py` / `test_complexity_limit_10m.py`
- **Purpose:** Test SoQL query complexity limits
- **Status:** ✅ Available for performance testing
- **Notes:** Useful when debugging query timeouts

---

### Story Management

**Directory:** `requests/story-management/story-search/`

##### `list-story-uids.py`
- **Purpose:** Enumerate all story UIDs on a domain
- **Method:** GET `/api/stories`
- **Auth:** HTTP Basic
- **Status:** ✅ Working
- **Output:** List of story IDs
- **Example:**
  ```bash
  python3 list-story-uids.py > story_ids.txt
  ```

##### `search-all-stories.py`
- **Purpose:** Full-text search across all story content
- **Method:** GET `/api/stories` with search filters
- **Auth:** HTTP Basic
- **Status:** ✅ Working
- **Example:**
  ```bash
  python3 search-all-stories.py --query "budget"
  ```

##### `search-stories-from-json.py`
- **Purpose:** Batch search stories from JSON input file
- **Method:** GET (batch)
- **Auth:** HTTP Basic
- **Input:** JSON file with search queries
- **Status:** ✅ Working
- **Example:** Search multiple terms or conditions at once

##### `story-url-search.py`
- **Purpose:** Find stories by URL pattern matching
- **Method:** GET with URL pattern filter
- **Auth:** HTTP Basic
- **Status:** ✅ Working
- **Example:** Find stories containing specific URL path

---

## Workflows

**Directory:** `workflows/`

### Domain Creation

**Directory:** `workflows/domain-creation/`  
**Status:** 📋 Documented in main HTML docs; scripts not yet implemented

Steps:
1. Create organization
2. Create domain
3. Attach configuration contract
4. Enforce contract
5. Create approval workflows
6. Set feature flags
7. Add administrators

### Data Import

**Directory:** `workflows/data-import/`  
**Status:** 📋 Workflow available; combine publish + metadata scripts

Typical sequence:
1. Create dataset via `publish_to_open_data.py`
2. Update metadata via `socrata_py_metadata_update.py`
3. Create revisions via `publish_to_open_data_csv_revision.py`
4. Verify via dataset-lister

### User Provisioning

**Directory:** `workflows/user-provisioning/`  
**Status:** 📋 Workflow available; combine user scripts

Typical operations:
1. List users via `catalog-users-cookie-auth.py`
2. Remove from roles via `remove-users-from-roles.py`
3. Verify via `verify-users-removed.py`

---

## Utilities

**Directory:** `utilities/`

### 4x4 Swap

**Directory:** `utilities/4x4-swap/`

##### `4x4-swap.py`
- **Purpose:** Convert between dataset IDs and 4x4 codes
- **Input:** Dataset ID or 4x4 code
- **Output:** Converted ID in opposite format
- **Status:** ✅ Working
- **Example:**
  ```bash
  python3 4x4-swap.py nc67-uf89  # → converts between formats
  ```

### Shared / Auth Helpers

**Directory:** `utilities/shared/`

##### `auth-script.py`
- **Purpose:** Shared authentication module
- **Used By:** dataset-exporter, others
- **Status:** ✅ Core auth utilities

##### `example-using-auth.py`
- **Purpose:** Example of using auth-script.py
- **Status:** 📖 Reference

##### `user-list-template.py`
- **Purpose:** Template for processing user lists
- **Status:** 📖 Template/example

---

## Authentication Patterns

### Cookie-Based (Recommended for Interactive Use)

**Method:** Use session cookies from browser DevTools

```bash
SOCRATA_COOKIE='_core_session_id=...;socrata-csrf-token=...;...' python3 script.py
```

**Advantages:**
- No hardcoded credentials
- Interactive/session-based
- Automatic CSRF token extraction available

**Disadvantages:**
- Cookies expire
- Requires browser login first
- Not suitable for long-running automation

**Scripts Using This:** 
- All `-cookie-auth.py` scripts
- `get-configurations-cookie-auth.py`
- `catalog-users-cookie-auth.py`
- `dataset-exporter-cookie-auth.py`

### HTTP Basic Auth

**Method:** API Key + Secret pair

```python
auth = (API_KEY, API_SECRET)
requests.get(url, auth=auth)
```

**Advantages:**
- Programmatic authentication
- Long-lived credentials
- Suitable for automation
- Works with CI/CD

**Disadvantages:**
- Hardcoded credentials (must protect)
- Visible in network logs if not HTTPS
- Requires separate API key generation

**Scripts Using This:**
- `remove-users-from-roles.py`
- `list-story-uids.py`
- `search-all-stories.py`
- `publish_to_open_data.py`
- Dataset metadata scripts

### Browser Cookie Fallback

**Method:** Automatic extraction via `browser_cookie3`

```python
import browser_cookie3
cookies = list(browser_cookie3.chrome(domain_name="example.com"))
```

**Status:** ⚠️ Requires macOS Keychain/Safari permissions or explicit browser cookie export

**Scripts Using This:**
- `dataset-exporter-cookie-auth.py` (fallback)
- `remove-users-maryland-cookie-auth.py` (fallback)

---

## Common Operations Quick Reference

### Get List of Users
```bash
cd requests/user-management/get-community-users
SOCRATA_COOKIE='...' python3 catalog-users-cookie-auth.py --out users.json
```

### Remove User from Role
```bash
cd requests/user-management/remove-roles
SOCRATA_COOKIE='...' python3 remove-user-role-cookie-auth.py --dry-run
SOCRATA_COOKIE='...' python3 remove-user-role-cookie-auth.py --execute
```

### Export All Datasets
```bash
cd requests/data-management/dataset-exporter
SOCRATA_COOKIE='...' python3 dataset-exporter-cookie-auth.py
```

### Export Large Dataset with Paging
```bash
cd requests/data-management/paged-csv-export
SOCRATA_COOKIE='...' python3 paged-export-cookie-auth.py --dataset nc67-uf89
```

### Create Configuration
```bash
cd requests/configurations
SOCRATA_COOKIE='...' python3 post-configuration-cookie-auth.py --data '{"type":"okta","name":"Okta","default":true}'
```

### Search Stories
```bash
cd requests/story-management/story-search
API_KEY='...' API_SECRET='...' python3 search-all-stories.py --query "term"
```

---

## Known Issues & Workarounds

### CSRF Token Stale (403 Error)
**Cause:** Session expired  
**Fix:** Get fresh `socrata-csrf-token` from DevTools; script auto-extracts if from cookie

### Complex JSON Values Not Storing Correctly
**Cause:** Sending stringified JSON instead of native objects  
**Fix:** Use native Python lists/dicts; `requests` handles JSON encoding
```python
# ❌ Wrong
"value": json.dumps([{"id": "123"}])

# ✅ Correct
"value": [{"id": "123"}]
```

### browser_cookie3 Can't Access Cookies
**Cause:** macOS Keychain permissions or cookies not persisted  
**Fix:** Manually copy from DevTools; use `SOCRATA_COOKIE` env var or hardcode

### Script Hangs on Large Export
**Cause:** Default export timeout or query complexity  
**Fix:** Use paged-csv-export variant with smaller page sizes

---

## Migration Notes

**Old Structure:**
- `/configurations` → `requests/configurations/`
- `/remove-roles` → `requests/user-management/remove-roles/`
- `/get-community-users` → `requests/user-management/get-community-users/`
- `/dataset-exporter` → `requests/data-management/dataset-exporter/`
- `/m-smith` → `requests/data-management/publish-datasets/`
- `/story-search` → `requests/story-management/story-search/`
- `/4x4-swap` → `utilities/4x4-swap/`

**Shared auth helpers:**
- `/remove-roles/auth-script.py` → `utilities/shared/auth-script.py`

---

## Status Legend

- ✅ **Working** - Tested and confirmed functional
- ⚠️ **Older Version** - Outdated; newer variant available
- 📋 **Documented** - Concept documented; scripts not yet implemented
- 🔄 **In Progress** - Under development
- 📖 **Reference** - Example or template only

---

**Last Updated:** December 9, 2026  
**Maintained By:** Tyler Cooper  
**Documentation:** See `CONFIGURATION_TOOLS_DOCS.html` for comprehensive guide

## API Troubleshooting Endpoints

Ported from nacho's API Troubleshooting tab. Data: `scripts/requests/troubleshooting/endpoints.json` (39 endpoints). Runner: `scripts/requests/troubleshooting/api-troubleshooter.py`.

Portal categories follow nacho: **Datasets, Publishing, Users & Roles, Admin, Other** (`portal/taxonomy.py`). Endpoints appear in the portal as `endpoint:<slug>` entries under each category's "API endpoints" subcategory.

```bash
python3 scripts/requests/troubleshooting/api-troubleshooter.py --list
python3 scripts/requests/troubleshooting/api-troubleshooter.py --endpoint "Revision History" --domain <domain> --param 4x4=abcd-1234
```

GET runs immediately. POST/PUT/PATCH/DELETE are a dry run unless `--execute` (portal: confirm dialog).

### Portal catalog metadata

- `scripts/catalog-meta.json`: per-script `title`, `status` (`legacy` / `helper` / `hidden`), `replaced_by`; `_docs` maps reference docs to `Category/Subcategory` prefixes.
- Risk tiers: `read` / `write` / `destructive`. Writes and destructive need Preview (`--dry-run`) or an explicit confirm; scripts that only prompt on stdin cannot run non-dry from the portal.
- Troubleshoot workflows (`kind: "troubleshoot"` in `scripts/workflows/workflows.json`) chain endpoint steps; set domain and 4x4 once in the header bar.
