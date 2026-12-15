# Add Users to Role Workflow

**Reference:** `Add-Invite-Users.har`

Invite and add users to a role on a Socrata domain.

---

## Endpoint

```
POST /api/future_accounts?method=createMultiple
```

**Domain:** `{domain}.socrata.com` or `{domain}.data.socrata.com`

**Authentication:** 
- Cookie-based with CSRF token
- Requires admin permission to manage users

---

## Request

### Headers
```
Content-Type: application/x-www-form-urlencoded
X-CSRF-Token: {csrf_token}
Cookie: {session_cookie}
```

### Body (Form-encoded)
```
addresses=user1@example.com,user2@example.com&roleId=24626
```

**Parameters:**
- `addresses` - Comma or newline-separated email addresses
- `roleId` - Role ID to add users to

---

## Response

**Status:** 200 OK

```json
{
  "created": [
    "user1@example.com",
    "user2@example.com"
  ]
}
```

**Returns:** Array of successfully created/invited email addresses

---

## Usage

### Via socrata-api-runner.py

```bash
# Single user
python3 socrata-api-runner.py add-users \
  --domain orleansparishsdla-impl.data.socrata.com \
  --role-id 24626 \
  --emails "user@example.com"

# Multiple users (comma or semicolon separated)
python3 socrata-api-runner.py add-users \
  --domain orleansparishsdla-impl.data.socrata.com \
  --role-id 24626 \
  --emails "user1@example.com,user2@example.com,user3@example.com"

# Or semicolon separated
python3 socrata-api-runner.py add-users \
  --domain orleansparishsdla-impl.data.socrata.com \
  --role-id 24626 \
  --emails "user1@example.com; user2@example.com; user3@example.com"
```

### Via curl

```bash
curl -X POST \
  -H "X-CSRF-Token: azzTLBoYrCCZUdFnHNPCZEOEL19h-mthkVPSDmS-tKi_6Zl7WqZX_vGjvN03iLUuBD12voIdfUyROvH91PG4jA" \
  -H "Cookie: _core_session_id=...;frontend_session=...;socrata-csrf-token=..." \
  -d "addresses=user@example.com&roleId=24626" \
  "https://orleansparishsdla-impl.data.socrata.com/api/future_accounts?method=createMultiple"
```

---

## Steps

### 1. Get the Role ID

First, determine which role to add users to:

```bash
# Get all users (shows roles)
python3 socrata-api-runner.py get-users \
  --domain orleansparishsdla-impl.data.socrata.com \
  --format json | jq '.[] | {email: .email, role_id: .role_id, role_name: .role_name}'
```

Or look up roles in the Socrata admin interface: **Settings → Users & Roles → Roles**

### 2. Prepare Email Addresses

Gather the email addresses to invite. Can be:
- Single: `user@example.com`
- Multiple: `user1@example.com,user2@example.com`
- Newline-separated (in form): `user1@example.com\nuser2@example.com`

### 3. Add Users

```bash
export SOCRATA_COOKIE="_core_session_id=...;frontend_session=...;socrata-csrf-token=..."

python3 socrata-api-runner.py add-users \
  --domain orleansparishsdla-impl.data.socrata.com \
  --role-id 24626 \
  --emails "user1@example.com,user2@example.com"
```

### 4. Verify

Check that users were created:

```bash
# List users on domain
python3 socrata-api-runner.py get-users \
  --domain orleansparishsdla-impl.data.socrata.com \
  --format table | grep -E "user1|user2"
```

---

## Gotchas

- **Email format matters** - Addresses must be valid email format
- **Role must exist** - roleId must be valid for the domain
- **Duplicates** - Re-inviting an existing user will return success but not create duplicate
- **Permission required** - Caller must have "Manage Users" permission
- **Multiple domains** - roleId is domain-specific; use correct domain in URL

---

## Error Codes

| Status | Error | Cause |
|--------|-------|-------|
| 403 | Forbidden | Missing permission or invalid CSRF token |
| 400 | Bad Request | Invalid parameters (bad roleId, malformed emails) |
| 404 | Not Found | Role doesn't exist on this domain |

---

## See Also

- [[get-users-workflow]] - List users on domain
- [[remove-users-workflow]] - Remove users from roles
