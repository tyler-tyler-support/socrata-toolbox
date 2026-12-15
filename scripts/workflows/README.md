# Workflows

This directory contains documented **multi-step operational workflows** that combine multiple API requests and scripts to accomplish larger goals.

Workflows are **currently documented** in the HTML guide but can be expanded with example scripts and orchestration tools.

## Available Workflows

### Domain Creation (`domain-creation/`)

**Goal:** Create a new Socrata domain from scratch and initialize it.

**Steps:**
1. Create organization (via API)
2. Create domain with CNAME
3. Attach configuration contract
4. Enforce contract (apply provisions)
5. Create approval workflow
6. Set feature flags
7. Add administrators
8. Enable modules

**Key APIs:**
- `POST /api/organizations`
- `POST /api/domains`
- `POST /api/approvals?method=createApprovalsWorkflow`
- Configuration contract enforcement

**Reference:** See `../CONFIGURATION_TOOLS_DOCS.html` - Workflows section

---

### Domain Setup & Configuration (`domain-setup/`)

**Goal:** Configure an existing domain with SSO and customization.

**Steps:**
1. Get current configurations
2. Create Okta configuration
3. Add Okta connections (SSO details)
4. Create TID Gateway configuration
5. Add TID Gateway properties
6. Customize site theme

**Example:**
```bash
# Get current state
cd ../requests/configurations
python3 get-configurations-cookie-auth.py

# Add Okta configuration
python3 post-configuration-cookie-auth.py --data '{"type":"okta","name":"Okta"}'
```

**Reference:** See `../CONFIGURATION_TOOLS_DOCS.html` - Workflows section

---

### Configuration Contract Enforcement (`contract-enforcement/`)

**Goal:** Apply a configuration contract (set of provisions) to one or multiple domains.

**Key Concepts:**
- **Contract:** Specifies desired settings for a tier
- **Provision:** Individual setting
- **Expectation:** Contract attached to domain
- **Variance:** Mismatch (intentional or not)
- **Gate:** Records an intentional variance

**Steps:**
1. Select appropriate tier contract
2. Attach to domain via UI
3. Call enforcement endpoint
4. Monitor for variances
5. Inspect conflicts and exceptions

**Warnings:**
- Writes one provision at a time
- No prior values recorded
- Last setting wins in conflicts
- **Always check gates**

**Reference:** See `../CONFIGURATION_TOOLS_DOCS.html` - Workflows section

---

### Data Import (`data-import/`)

**Goal:** Import and configure a new dataset on a domain.

**Steps:**
1. Publish dataset via `publish_to_open_data.py`
2. Update metadata via `socrata_py_metadata_update.py`
3. Create revisions via `publish_to_open_data_csv_revision.py`
4. Verify via dataset-lister

**Example:**
```bash
# Publish dataset
cd ../requests/data-management/publish-datasets
python3 publish_to_open_data.py --file data.csv --domain data.example.com

# Update metadata
python3 socrata_py_metadata_update.py --id nc67-uf89 --description "..."

# Verify
cd ../dataset-lister
python3 dataset-lister-cookie-auth.py
```

---

### User Provisioning (`user-provisioning/`)

**Goal:** Manage user access and role assignment.

**Steps:**
1. List users via `catalog-users-cookie-auth.py`
2. Remove from roles via `remove-users-from-roles.py`
3. Verify removals via `verify-users-removed.py`

**Example:**
```bash
# Get user list
cd ../requests/user-management/get-community-users
python3 catalog-users-cookie-auth.py --out users.json

# Remove from role
cd ../remove-roles
python3 remove-users-from-roles.py --dry-run

# Verify
python3 verify-users-removed.py
```

---

## Extending Workflows

To add a new workflow:

1. Create a subdirectory: `workflows/my-workflow/`
2. Add `README.md` describing the workflow
3. Optionally add scripts or orchestration code
4. Document step-by-step operations
5. Cross-reference in main `../CONFIGURATION_TOOLS_DOCS.html`

---

## Implementation Status

- 📋 **Documented** - Workflows described; can be executed manually or via scripts
- 🔄 **Partial Scripts** - Some workflows have supporting scripts
- 📌 **Notes** - See `../CONFIGURATION_TOOLS_DOCS.html` for comprehensive workflow details

---

**Updated:** December 9, 2026
