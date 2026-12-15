# Updated Workflow - With Role ID Support

## Summary of Changes

The script has been updated to work with **tyler-edp.demo.socrata.com** and now supports manually providing role IDs since the API credentials don't have permission to retrieve them automatically.

## Updated Configuration

**Domain:** `tyler-edp.demo.socrata.com`
**Test Users Added:**
- `49tx-4z4g` (Tyler Cooper)
- `cgtm-gfmz` (Tyler Test)

## How to Use

### Option 1: Provide Role ID Directly (Recommended)

If you know the role ID, add it directly in `USERS_TO_REMOVE`:

```python
USERS_TO_REMOVE = [
    {
        "userid": "49tx-4z4g",
        "roleid": "role-pub",  # <-- Provide the role ID here
        "email": "tyler.cooper@example.com",
        "note": "Test user"
    }
]
```

Then run:
```bash
python3 remove-users-from-roles.py --dry-run
```

### Option 2: Let Script Try to Find It (May Not Work)

Leave `roleid` blank and the script will attempt to fetch it from the API:

```python
USERS_TO_REMOVE = [
    {
        "userid": "49tx-4z4g",
        "roleid": "",  # Empty - script will try to fetch from API
        "email": "tyler.cooper@example.com",
        "note": "Test user"
    }
]
```

**Note:** With current API credentials, this may not find the role ID.

## Finding Role IDs

### Method 1: Use the Helper Script

```bash
python3 find-role-id.py 49tx-4z4g
```

This will test various endpoints including the correct `/api/users/{userid}/role` endpoint. If the API credentials don't have permission (403 error), follow the manual discovery steps below.

### Method 2: Manual Discovery

1. **Log into https://tyler-edp.demo.socrata.com as admin**

2. **Open Browser Dev Tools (F12)**
   - Go to the 'Network' tab

3. **Navigate to Settings → Users**

4. **Click on a user to view their details**

5. **In the Network tab, look for API calls with:**
   - `/api/users/{userid}/role` (correct endpoint)
   - `/api/roles`
   - `/api/users`
   - Role information in the response

6. **Role IDs can be:**
   - Numeric: `1`, `2`, `3` (common on some domains)
   - Named: `role-pub`, `role-viewer`, `role-designer`, `role-admin`, `role-editor`

### Method 3: Check Page Source

1. Log in as admin
2. View a user's page
3. Right-click → View Page Source
4. Search for "role" in the HTML
5. Look for role IDs in the page data

## Complete Workflow

### Step 1: Find Role IDs

```bash
# Try the helper script
python3 find-role-id.py 49tx-4z4g

# Or find manually in browser (see above)
```

### Step 2: Update USERS_TO_REMOVE

Edit `remove-users-from-roles.py`:

```python
USERS_TO_REMOVE = [
    {
        "userid": "cgtm-gfmz",
        "roleid": "1",  # ← Add the role ID you found (can be numeric or named)
        "email": "tyler.test@example.com",
        "note": "Removing test user"
    }
]
```

### Step 3: Dry Run

```bash
python3 remove-users-from-roles.py --dry-run
```

Expected output:
```
[1/1] Processing user: tyler.test@example.com (cgtm-gfmz)
  → Using provided role ID: 1
  → Removing user from role...
  ✅ DRY RUN: Would DELETE https://tyler-edp.demo.socrata.com/api/roles/1/users/cgtm-gfmz
```

### Step 4: Execute

```bash
python3 remove-users-from-roles.py --execute
```

Type `CONFIRM` when prompted.

## Current Test Users

The script is currently configured with these test users:

| User ID | Email | Role ID | Note |
|---------|-------|---------|------|
| 49tx-4z4g | tyler.cooper@example.com | (empty) | Test user for tyler-edp |
| cgtm-gfmz | tyler.test@example.com | 1 | Test user - ready to remove |

**Note:** User cgtm-gfmz has role ID configured and is ready for testing. Add role ID for 49tx-4z4g before removing that user.

## API Endpoints Used

### To Remove User:
```
DELETE https://tyler-edp.demo.socrata.com/api/roles/{roleid}/users/{userid}
Auth: HTTP Basic (API_KEY, API_SECRET)
```

### To Get Role ID:
```
GET https://tyler-edp.demo.socrata.com/api/users/{userid}/role
Auth: HTTP Basic (API_KEY, API_SECRET)
Response: { "id": "1", ... }  (role ID is in 'id' field)
```

**Note:** Role ID lookup endpoint requires appropriate API permissions. With current credentials, this returns 403 Forbidden, so manual role ID entry is recommended.

## Files

- `remove-users-from-roles.py` - Main script (updated)
- `find-role-id.py` - Helper to find role IDs (new)
- `README.md` - Full documentation
- `QUICKSTART.md` - 5-minute guide
- `UPDATED-WORKFLOW.md` - This file

## Example: Complete Run

```bash
# 1. Find role ID
$ python3 find-role-id.py cgtm-gfmz
# (Follow instructions to find role ID manually if needed)

# 2. Edit remove-users-from-roles.py
# Add roleid: "1" to the user entry (already configured for cgtm-gfmz)

# 3. Test with dry run
$ python3 remove-users-from-roles.py --dry-run

# Output:
# [2/2] Processing user: tyler.test@example.com (cgtm-gfmz)
#   → Using provided role ID: 1
#   → Removing user from role...
#   ✅ DRY RUN: Would DELETE .../api/roles/1/users/cgtm-gfmz

# 4. Execute if dry run looks good
$ python3 remove-users-from-roles.py --execute
# Type: CONFIRM
```

## Need Help?

Run the helper script for detailed instructions:
```bash
python3 find-role-id.py <user-id>
```

Or check the main documentation:
```bash
python3 remove-users-from-roles.py --help
```
