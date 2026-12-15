# Quick Start Guide

## 5-Minute Setup

### 1. Edit the User List (2 minutes)

Open `remove-users-from-roles.py` and find this section around line 20:

```python
USERS_TO_REMOVE = [
    {
        "userid": "example-user-id-1",
        "email": "user1@example.com",
        "note": "Example user 1"
    },
    {
        "userid": "example-user-id-2",
        "email": "user2@example.com",
        "note": "Example user 2"
    }
    # Add more users here
]
```

**Replace the example users with your actual users:**

```python
USERS_TO_REMOVE = [
    {
        "userid": "abc1-2def",
        "email": "john.doe@example.com",
        "note": "Left company 2025-01"
    },
    {
        "userid": "xyz9-8hij",
        "email": "jane.smith@example.com",
        "note": "Contractor ended"
    }
]
```

**Save the file.**

### 2. Test with Dry Run (1 minute)

```bash
cd scripts/requests/user-management/remove-roles
python3 remove-users-from-roles.py --dry-run
```

**Review the output** - does it show the correct users?

### 3. Execute the Removal (2 minutes)

```bash
python3 remove-users-from-roles.py --execute
```

Type `CONFIRM` when prompted.

**Done!** ✅

## Common Commands

```bash
# Test without making changes (SAFE)
python3 remove-users-from-roles.py --dry-run

# Actually remove users (requires confirmation)
python3 remove-users-from-roles.py --execute

# Show help
python3 remove-users-from-roles.py --help
```

## Finding User IDs

### Method 1: From URL
When viewing a user's profile page, the URL contains their ID:
```
https://opendata.maryland.gov/admin/users/abc1-2def
                                           ^^^^^^^^^^^
                                           This is the user ID
```

### Method 2: From User Management
1. Log in as admin
2. Go to Settings → Users
3. User IDs are shown in the user list

### Method 3: From API
```bash
curl -u "API_KEY:API_SECRET" \
  "https://opendata.maryland.gov/api/catalog/v1/users?q=john.doe@example.com"
```

## Workflow Diagram

```
┌─────────────────────────────────────┐
│ 1. Edit USERS_TO_REMOVE list       │
│    (Add user IDs, emails, notes)    │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 2. Run with --dry-run               │
│    python3 script.py --dry-run      │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 3. Review output                    │
│    - Check user IDs found           │
│    - Verify role IDs correct        │
│    - Look for any errors            │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 4. Run with --execute               │
│    python3 script.py --execute      │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 5. Type CONFIRM when prompted       │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 6. Review summary                   │
│    - Check success count            │
│    - Review any failures            │
└─────────────────────────────────────┘
```

## What Happens Behind the Scenes

For each user:

1. **GET** `/api/catalog/v1/users?ids={userid}`
   - Fetch user info to get their role ID

2. **DELETE** `/api/roles/{roleid}/users/{userid}`
   - Remove user from the role

## Safety Checklist

Before running with `--execute`:

- [ ] Ran with `--dry-run` first
- [ ] Verified all user IDs are correct
- [ ] Checked that role IDs were found
- [ ] Reviewed any warnings or errors
- [ ] Confirmed this is the right domain
- [ ] Have backup of user list if needed
- [ ] Am authorized to make these changes

## If Something Goes Wrong

**User not found:**
- Double-check the user ID
- Verify user exists on this domain

**Permission denied:**
- Verify API credentials have admin access
- Check credentials are for the correct domain

**Need to undo:**
- You'll need to manually re-add users through the admin interface
- This script doesn't create backups automatically

## Tips

💡 **Start small** - Test with 1-2 users first

💡 **Document everything** - Use the `note` field

💡 **Run dry-run multiple times** - It's free and safe!

💡 **Check your work** - Log into the admin interface after to verify

💡 **Keep a backup** - Export user list before bulk changes
