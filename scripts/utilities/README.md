# Utilities

Helper scripts, shared modules, and tool libraries used across the Socrata API toolkit.

## Directory Structure

```
utilities/
├── 4x4-swap/     # Dataset ID conversion
└── shared/       # Shared authentication and helpers
```

## Shared Modules

### `shared/auth-script.py`
Shared authentication helper module used by multiple scripts.

```python
from shared import auth_script
auth = auth_script.get_auth()
```

### `shared/example-using-auth.py`
Example of how to import and use the authentication module.

### `shared/user-list-template.py`
Template for processing user lists from API responses.

## Tools

### `4x4-swap/4x4-swap.py`

Converts between Socrata dataset identifiers and 4x4 codes.

**Usage:**
```bash
cd 4x4-swap
python3 4x4-swap.py nc67-uf89
```

**Examples:**
- `nc67-uf89` ↔ Dataset ID format
- Useful for API requests and URL construction

---

**Updated:** December 9, 2026
