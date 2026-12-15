# Socrata API Requests

This directory contains **read and write operations** (GET, POST, PUT, DELETE) against Socrata API endpoints, organized by functional area.

## Directory Structure

```
requests/
├── configurations/           # Configuration API (GET/POST/PUT)
├── domain-management/        # Domain creation, features, contracts
├── user-management/          # User & role operations
│   ├── remove-roles/        # Remove users from roles
│   ├── get-community-users/ # List/query users
│   └── rdw/                 # RDW domain operations
├── data-management/          # Datasets, exports, imports
│   ├── dataset-exporter/    # Export all datasets
│   ├── dataset-lister/      # List datasets
│   ├── paged-csv-export/    # Large-scale export with paging
│   ├── revision-and-metadata/ # Update metadata/revisions
│   └── publish-datasets/    # Publish/import datasets
└── story-management/         # Story discovery and search
    └── story-search/        # Search/list stories
```

## Quick Start

### Configuration Management
```bash
cd configurations
# GET all configurations
SOCRATA_COOKIE='...' python3 get-configurations-cookie-auth.py

# POST new configuration
SOCRATA_COOKIE='...' python3 post-configuration-cookie-auth.py --data '{"type":"okta","name":"Okta"}'
```

### User Management
```bash
cd user-management/remove-roles
# Preview removal
SOCRATA_COOKIE='...' python3 remove-user-role-cookie-auth.py --dry-run

# Execute removal
SOCRATA_COOKIE='...' python3 remove-user-role-cookie-auth.py --execute
```

### Data Management
```bash
cd data-management/dataset-exporter
# Export all datasets
SOCRATA_COOKIE='...' python3 dataset-exporter-cookie-auth.py

# Large dataset export with paging
cd ../paged-csv-export
SOCRATA_COOKIE='...' python3 paged-export-cookie-auth.py --dataset nc67-uf89
```

### Story Management
```bash
cd story-management/story-search
# List all stories
API_KEY='...' API_SECRET='...' python3 list-story-uids.py

# Search stories
API_KEY='...' API_SECRET='...' python3 search-all-stories.py --query "term"
```

## Authentication

Most scripts support two authentication methods:

### Cookie-Based (Interactive)
```bash
SOCRATA_COOKIE='_core_session_id=...;socrata-csrf-token=...;...' python3 script.py
```

### HTTP Basic Auth (Automation)
```bash
API_KEY='xxx' API_SECRET='yyy' python3 script.py
```

**Cookie Priority:** Env var > hardcoded > browser fallback

See main documentation for details on each method.

## Important Notes

### JSON Values Gotcha
When adding complex properties, **send native objects, not stringified JSON**:

```python
# ❌ Wrong
{"name": "connections", "value": json.dumps([{"id": "123"}])}

# ✅ Correct
{"name": "connections", "value": [{"id": "123"}]}
```

### CSRF Token Requirements
Scripts with `-cookie-auth.py` suffix automatically extract CSRF tokens from cookies and send them as headers.

### Dry-Run Mode
Most destructive scripts (`remove-users-from-roles.py`, etc.) support `--dry-run` mode (often the default). Always test first:

```bash
python3 script.py --dry-run         # Preview
python3 script.py --execute         # Execute with confirmation
```

## Documentation

- **Full Reference:** See `../CONFIGURATION_TOOLS_DOCS.html`
- **Scripts Inventory:** See `../SCRIPTS_INVENTORY.md`
- **Domain Management Endpoints:** See `../Domain Management API Endpoint Reference.md`

## Common Errors

### 403 AUTHENTICATION.CSRF_CHECK_FAILED
Session expired or CSRF token not in header. Get fresh cookies from DevTools.

### 404 Not Found
Configuration/resource doesn't exist. Verify ID and domain name.

### Script Hangs on Export
Likely timeout. Try paged-csv-export variant or reduce page size.

---

**Updated:** December 9, 2026
