# Socrata API Toolkit - Quick Reference

**Master Script:** `socrata-api-runner.py` - All commands with editable variables  
**Documentation:** Open `CONFIGURATION_TOOLS_DOCS.html` in browser (🔐 to save cookie, ▶ for commands)

---

## Setup

```bash
# Save your cookie (get from DevTools → Application → Cookies)
export SOCRATA_COOKIE='_core_session_id=...;socrata-csrf-token=...;...'

# Or use the HTML guide (click 🔐 in top-right)
```

---

## Commands by Category

### 🔌 Gateway & Schedules

```bash
# List all Gateway agents
python3 socrata-api-runner.py get-agents --domain tyler-edp.demo.socrata.com

# Get agent details
python3 socrata-api-runner.py get-agent \
  --domain tyler-edp.demo.socrata.com \
  --agent-uid "12345678-abcd-1234-abcd-1234567890ab"

# List all schedules
python3 socrata-api-runner.py get-schedules \
  --domain tyler-edp.demo.socrata.com \
  --format table

# Get schedule for dataset
python3 socrata-api-runner.py get-schedule \
  --domain tyler-edp.demo.socrata.com \
  --dataset-4x4 nc67-uf89

# Update schedule cadence (daily 2 PM PT)
python3 socrata-api-runner.py update-schedule \
  --domain tyler-edp.demo.socrata.com \
  --dataset-4x4 nc67-uf89 \
  --cron "0 14 * * *" \
  --timezone "America/Los_Angeles"

# Request immediate run
python3 socrata-api-runner.py run-schedule \
  --domain tyler-edp.demo.socrata.com \
  --dataset-4x4 nc67-uf89

# Transfer ownership
python3 socrata-api-runner.py transfer-schedule \
  --domain tyler-edp.demo.socrata.com \
  --dataset-4x4 nc67-uf89 \
  --user-4x4 "user-id"
```

### 🔧 Configurations

```bash
# List all configurations
python3 socrata-api-runner.py get-configs --domain tyler-edp.demo.socrata.com

# Create Okta SSO
python3 socrata-api-runner.py create-config \
  --domain tyler-edp.demo.socrata.com \
  --type okta \
  --name "Okta" \
  --default

# Create TID Gateway
python3 socrata-api-runner.py create-config \
  --domain orleans.data.socrata.com \
  --type tid_gateway \
  --name "TID Gateway" \
  --default

# Update property (suppress robots)
python3 socrata-api-runner.py update-property \
  --domain orleans.data.socrata.com \
  --config-id 1234 \
  --name "suppress_robots" \
  --value "true"

# Update property (native JSON connections)
python3 socrata-api-runner.py update-property \
  --domain tyler-edp.demo.socrata.com \
  --config-id 1685321 \
  --name "connections" \
  --value '[{"id":"okta-prod"}]'
```

### 👥 Users

```bash
# List users on domain (as table)
python3 socrata-api-runner.py get-users \
  --domain tyler-edp.demo.socrata.com \
  --format table

# List with pagination
python3 socrata-api-runner.py get-users \
  --domain tyler-edp.demo.socrata.com \
  --offset 0 \
  --limit 1000 \
  --format json

# Add users to a role (invite)
python3 socrata-api-runner.py add-users \
  --domain orleans.data.socrata.com \
  --role-id 24626 \
  --emails "user1@example.com,user2@example.com"

# Or semicolon-separated
python3 socrata-api-runner.py add-users \
  --domain orleans.data.socrata.com \
  --role-id 24626 \
  --emails "user1@example.com; user2@example.com"
```

### 📊 Data

```bash
# List all datasets
python3 socrata-api-runner.py get-datasets \
  --domain tyler-edp.demo.socrata.com \
  --format table

# Search stories
python3 socrata-api-runner.py search-stories \
  --domain tyler-edp.demo.socrata.com \
  --query "budget" \
  --format table

# Get Socrata cases (from Informatics dataset)
python3 socrata-api-runner.py get-cases --format table

# Get cases assigned to specific user
python3 socrata-api-runner.py get-cases-for-user \
  --username "John Doe" \
  --format table
```

### ✅ Approvals

```bash
# Get all approval workflows
python3 socrata-api-runner.py get-approvals \
  --domain tyler-edp.demo.socrata.com

# Update approval policy (make pending)
python3 socrata-api-runner.py update-approval \
  --domain orleans.data.socrata.com \
  --task-id 183970 \
  --preset-state pending

# Options: approved, pending, rejected
```

---

## Output Formats

```bash
--format json      # Pretty-printed JSON (default for creates)
--format table     # Columnar table (default for lists, 20-row limit)
--format summary   # Brief summary (count, keys)
```

---

## Editable Variables Reference

| Argument | Purpose | Example |
|----------|---------|---------|
| `--domain` | Target Socrata domain | `tyler-edp.demo.socrata.com` |
| `--type` | Config type (okta, tid_gateway, site_theme) | `okta` |
| `--name` | Config name or property name | `"Okta"` or `"suppress_robots"` |
| `--value` | Property value (string or JSON) | `"true"` or `'[{"id":"x"}]'` |
| `--default` | Make config default | flag only |
| `--config-id` | Configuration ID to update | `1234` |
| `--task-id` | Approval task ID | `183970` |
| `--preset-state` | Approval policy (approved/pending/rejected) | `pending` |
| `--query` | Search query | `"budget"` |
| `--offset` | Pagination start | `0` |
| `--limit` | Pagination size | `10000` |
| `--format` | Output format (json/table/summary) | `json` |
| `--cookie` | Session cookie (optional, use env var instead) | (long string) |
| `--csrf` | CSRF token (optional, auto-extracted) | (token) |

---

## Common Patterns

### Get configuration ID before updating property
```bash
# 1. List all configs to find ID
python3 socrata-api-runner.py get-configs --domain orleans.data.socrata.com --format json

# 2. Find "site_theme" in results, note its ID
# 3. Update a property
python3 socrata-api-runner.py update-property \
  --domain orleans.data.socrata.com \
  --config-id <ID-from-step-2> \
  --name "suppress_robots" \
  --value "true"
```

### Create and configure SSO in steps
```bash
# 1. Create Okta config
python3 socrata-api-runner.py create-config \
  --domain tyler-edp.demo.socrata.com \
  --type okta \
  --name "Okta" \
  --default

# 2. Add connections (from previous command output, note config ID)
python3 socrata-api-runner.py update-property \
  --domain tyler-edp.demo.socrata.com \
  --config-id <ID-from-step-1> \
  --name "connections" \
  --value '[{"id":"okta-prod","clientId":"xxx","domain":"okta.com"}]'
```

### Discover and update approvals
```bash
# 1. See all approval workflows
python3 socrata-api-runner.py get-approvals \
  --domain orleans.data.socrata.com \
  --format json

# 2. Find task ID for official scope, update it
python3 socrata-api-runner.py update-approval \
  --domain orleans.data.socrata.com \
  --task-id <task-id> \
  --preset-state pending

# 3. Verify
python3 socrata-api-runner.py get-approvals \
  --domain orleans.data.socrata.com
```

---

## Tips

- **Cookie expires?** Get a fresh one and update `SOCRATA_COOKIE` env var or use the 🔐 button on the HTML guide
- **Property not updating?** Use native JSON for objects: `'[{"id":"x"}]'` not `'"[{\\"id\\":\\"x\\"}]"'`
- **Large result set?** Use `--limit 1000` with `--offset` for pagination
- **Want JSON output?** Add `--format json` to any command
- **Need just counts?** Use `--format summary` for a quick overview
- **Combining multiple updates?** Run each command separately; output from one is input to the next

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| 403 CSRF_CHECK_FAILED | Cookie or CSRF token expired; get fresh ones from DevTools |
| 404 Not Found | Config/resource doesn't exist; use `get-configs` to verify ID first |
| Property not saving | Make sure value is native JSON `[...]` not stringified `"[...]"` |
| Command hangs | Check domain is accessible; verify COOKIE env var is set |
| Table output truncated | Use `--format json` for full data; table limits to 20 rows |

---

For full documentation, see **CONFIGURATION_TOOLS_DOCS.html** (open in browser)  
For detailed script reference, see **SCRIPTS_INVENTORY.md**
