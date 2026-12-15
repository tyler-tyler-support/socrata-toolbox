# Socrata Browser Cookie Authentication

Complete guide to understanding and using browser cookie authentication with Socrata APIs.

## 📚 Table of Contents

1. [Overview](#overview)
2. [How It Works](#how-it-works)
3. [The Modular Authentication System](#the-modular-authentication-system)
4. [Usage Examples](#usage-examples)
5. [Technical Deep Dive](#technical-deep-dive)
6. [Troubleshooting](#troubleshooting)

---

## Overview

### Why Browser Cookie Authentication?

Socrata APIs support two authentication methods:

1. **HTTP Basic Auth** (API Key + Secret)
   - ✅ Works for: GET requests (read-only)
   - ❌ Fails for: POST/PUT/PATCH/DELETE (state-changing operations)
   - Returns: `403 Invalid username or password`

2. **Browser Cookie Auth** (Session + CSRF Token)
   - ✅ Works for: ALL operations including DELETE/POST/PUT/PATCH
   - ✅ Uses your existing browser login session
   - ✅ No need to manage API credentials

This project uses **browser cookie authentication** because we need to make DELETE requests to remove users from roles.

---

## How It Works

### The Authentication Flow

```
┌─────────────────────────────────────────────────────────────────┐
│ Step 1: Extract Browser Cookies                                │
│                                                                 │
│  Your Browser                         Python Script            │
│  ┌──────────────┐                    ┌──────────────┐          │
│  │ Chrome       │                    │ auth-script  │          │
│  │              │                    │              │          │
│  │ Cookies DB   │◄───────reads───────│ browser_     │          │
│  │ (SQLite)     │                    │ cookie3      │          │
│  │              │                    │              │          │
│  │ • _frontend  │                    │ Decrypts     │          │
│  │ • _core_ses  │                    │ using OS     │          │
│  │ • csrf-token │                    │ Keychain     │          │
│  └──────────────┘                    └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ Step 2: Get CSRF Token                                         │
│                                                                 │
│  Two methods:                                                   │
│  A) Extract from cookie: "socrata-csrf-token" (fast)           │
│  B) API request: GET /api/users/current → X-CSRF-Token header  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ Step 3: Make Authenticated Request                             │
│                                                                 │
│  DELETE /api/roles/7/users/abc-123                             │
│                                                                 │
│  Headers:                                                       │
│  Cookie: _frontend=xyz; _core_session_id=abc; ...              │
│  X-CSRF-Token: HhpqzxiHXOuyEjL5cZ9p...                         │
│  Accept: application/json                                       │
│                                                                 │
│  Response: 200 OK ✓                                            │
└─────────────────────────────────────────────────────────────────┘
```

### What Are These Cookies?

When you log into a Socrata site in your browser, it sets several cookies:

| Cookie Name | Purpose |
|-------------|---------|
| `_frontend_session` | Main session identifier |
| `_core_session_id` | Core platform session |
| `logged_in` | Boolean flag (true/false) |
| `socrata-csrf-token` | CSRF protection token |
| `_ga`, `_gid` | Google Analytics (not needed for auth) |

### Browser Cookie Storage Locations

#### macOS
- **Chrome**: `~/Library/Application Support/Google/Chrome/Default/Cookies`
- **Firefox**: `~/Library/Application Support/Firefox/Profiles/*/cookies.sqlite`
- **Safari**: `~/Library/Cookies/Cookies.binarycookies`

#### Windows
- **Chrome**: `%LOCALAPPDATA%\Google\Chrome\User Data\Default\Cookies`
- **Firefox**: `%APPDATA%\Mozilla\Firefox\Profiles\*.default\cookies.sqlite`

#### Linux
- **Chrome**: `~/.config/google-chrome/Default/Cookies`
- **Firefox**: `~/.mozilla/firefox/*.default/cookies.sqlite`

### Cookie Encryption & Decryption

Browsers encrypt cookies for security. The `browser_cookie3` library handles decryption:

- **macOS**: Uses Keychain Access API
  - You may see a popup: "Python wants to access key 'Chrome Safe Storage' in your keychain"
  - Click "Always Allow" to avoid repeated prompts

- **Windows**: Uses DPAPI (Data Protection API)
  - Automatically decrypts using your Windows user account

- **Linux**: Uses `libsecret` or hardcoded Chrome key
  - May require `python3-secretstorage` package

---

## The Modular Authentication System

### Files Overview

```
scripts/requests/user-management/remove-roles/
│
├── auth-script.py                    # Modular authentication class
├── example-using-auth.py             # Usage examples
├── remove-users-modular-auth.py      # Refactored removal script
│
└── Legacy scripts (still functional):
    ├── remove-users-maryland-cookie-auth.py
    └── verify-roles-removed.py
```

### The `SocrataAuth` Class

**auth-script.py** provides a reusable authentication class:

```python
from auth_script import SocrataAuth

# Initialize
auth = SocrataAuth("opendata.maryland.gov")

# Get cookies (automatic browser detection)
cookies = auth.get_cookies()

# Get CSRF token (tries cookie first, then API)
csrf_token = auth.get_csrf_token()

# Build headers for requests
headers = auth.build_headers(include_csrf=True)

# Make authenticated request
import requests
response = requests.delete(url, headers=headers)
```

### Key Features

✅ **Automatic Browser Detection**: Tries Chrome → Firefox → Safari
✅ **Cookie Caching**: Extracts once, reuses for multiple requests
✅ **CSRF Token Management**: Handles extraction and header formatting
✅ **Error Handling**: Graceful fallbacks and informative messages
✅ **Verbose Mode**: Optional detailed logging for debugging

---

## Usage Examples

### Example 1: Simple GET Request

```python
from auth_script import SocrataAuth
import requests

auth = SocrataAuth("opendata.maryland.gov")

# Build headers (CSRF not needed for GET)
headers = auth.build_headers(include_csrf=False)

# Make request
response = requests.get(
    "https://opendata.maryland.gov/api/roles",
    headers=headers
)

print(response.json())
```

### Example 2: DELETE Request

```python
from auth_script import SocrataAuth
import requests

auth = SocrataAuth("opendata.maryland.gov")

# Build headers WITH CSRF token (required for DELETE)
headers = auth.build_headers(include_csrf=True)

# Make request
response = requests.delete(
    "https://opendata.maryland.gov/api/roles/7/users/abc-123",
    headers=headers
)

if response.status_code in [200, 204]:
    print("✓ User removed successfully")
```

### Example 3: Batch Operations

```python
from auth_script import SocrataAuth
import requests

auth = SocrataAuth("opendata.maryland.gov")

# Get authentication once
headers = auth.build_headers(include_csrf=True)

# Reuse for multiple requests
users = ["user1", "user2", "user3"]
for user_id in users:
    url = f"https://opendata.maryland.gov/api/roles/7/users/{user_id}"
    response = requests.delete(url, headers=headers)
    print(f"Removed {user_id}: {response.status_code}")
```

### Example 4: Error Handling

```python
from auth_script import SocrataAuth

auth = SocrataAuth("opendata.maryland.gov", verbose=False)

# Check authentication
cookies = auth.get_cookies()
if not cookies:
    print("ERROR: Not logged in to browser")
    exit(1)

csrf_token = auth.get_csrf_token()
if not csrf_token:
    print("WARNING: No CSRF token (OK for GET requests)")

# Test authentication
if auth.test_authentication():
    print("✓ Ready to make API requests")
else:
    print("✗ Authentication failed")
```

---

## Technical Deep Dive

### How browser_cookie3 Works

The `browser_cookie3` library performs these steps:

1. **Locate Cookie Database**
   ```python
   # macOS Chrome example
   cookie_file = "~/Library/Application Support/Google/Chrome/Default/Cookies"
   ```

2. **Open SQLite Database**
   ```python
   import sqlite3
   conn = sqlite3.connect(cookie_file)
   cursor = conn.cursor()
   cursor.execute("""
       SELECT name, encrypted_value, host_key
       FROM cookies
       WHERE host_key LIKE '%opendata.maryland.gov%'
   """)
   ```

3. **Decrypt Cookie Values**
   ```python
   # macOS uses Keychain
   from Crypto.Cipher import AES
   # ... decryption logic using OS-specific key
   ```

4. **Return Cookie Objects**
   ```python
   cookies = [Cookie(name=name, value=decrypted_value, ...)]
   ```

### CSRF Token Explained

**What is CSRF?**
- Cross-Site Request Forgery: An attack where a malicious site makes requests to another site using your cookies
- Example: evil.com tricks your browser into DELETing data on socrata.com

**How CSRF Protection Works:**
1. Server generates unique token for your session
2. Token stored in cookie: `socrata-csrf-token`
3. For state-changing requests, you must send the token back
4. Server validates: "Does Cookie match X-CSRF-Token header?"
5. If match → allow request; if mismatch → reject with CSRF_CHECK_FAILED

**Why This Stops Attacks:**
- evil.com can trigger requests using your cookies
- But evil.com can't read your cookies (same-origin policy)
- So evil.com can't get the CSRF token
- So the request is rejected ✓

### Cookie Header Format

Cookies must be formatted as a single string with semicolon separators:

```
Cookie: name1=value1; name2=value2; name3=value3
```

**Example:**
```
Cookie: _frontend_session=abc123; _core_session_id=xyz789; logged_in=true; socrata-csrf-token=token123
```

**Common Mistake:**
```python
# ❌ WRONG - Each cookie as separate header
headers = {
    'Cookie': '_frontend_session=abc123',
    'Cookie': '_core_session_id=xyz789'  # Overwrites previous!
}

# ✅ CORRECT - All cookies in one string
headers = {
    'Cookie': '_frontend_session=abc123; _core_session_id=xyz789'
}
```

### Why XMLHttpRequest Instead of fetch()?

In the Chrome extension, we use `XMLHttpRequest` instead of `fetch()`:

```javascript
// ❌ DOESN'T WORK - Cookie is a forbidden header
fetch(url, {
    headers: {
        'Cookie': cookieString  // Ignored by browser!
    }
})

// ✅ WORKS - XMLHttpRequest allows forbidden headers in extensions
const xhr = new XMLHttpRequest();
xhr.open('DELETE', url);
xhr.setRequestHeader('Cookie', cookieString);
xhr.send();
```

**Why?**
- Browsers have a list of "forbidden headers" including Cookie
- `fetch()` silently ignores these headers for security
- `XMLHttpRequest` allows them in browser extensions
- Python `requests` library doesn't have this restriction

---

## Troubleshooting

### "No cookies found in any browser"

**Possible causes:**
1. Not logged into the domain in your browser
2. Logged in to wrong browser (script found cookies in Chrome, but you use Firefox)
3. Browser database is locked (browser is running)

**Solutions:**
```bash
# 1. Verify you're logged in
# Open browser → Visit https://opendata.maryland.gov
# You should see your account name in top right

# 2. Close browser and try again
# Sometimes helps with database locks

# 3. Specify which browser
# The script tries all browsers automatically
```

### "CSRF_CHECK_FAILED"

**Cause:** Missing or incorrect CSRF token in request

**Solution:**
```python
# Make sure you're including the CSRF token
headers = auth.build_headers(include_csrf=True)  # ← Must be True!

# Verify token is present
print(headers.get('X-CSRF-Token'))  # Should print a token
```

### "403 Invalid username or password"

**Cause:** Using HTTP Basic Auth instead of cookie auth

**Solution:**
```python
# ❌ WRONG - Basic Auth
response = requests.delete(url, auth=(api_key, api_secret))

# ✅ CORRECT - Cookie Auth
headers = auth.build_headers(include_csrf=True)
response = requests.delete(url, headers=headers)
```

### macOS Keychain Popup

**Symptom:** Popup saying "Python wants to access key 'Chrome Safe Storage'"

**Why:** Chrome encrypts cookies using macOS Keychain

**Solution:**
1. Click "Always Allow" to avoid repeated prompts
2. Or grant access each time you run the script

### "User is not authorized to search users"

**Cause:** Your account doesn't have permission for that endpoint

**Solution:**
- Use a different endpoint that you have access to
- Or log in with an admin account in your browser

### Cookies Expired

**Symptom:** Cookies found, but requests return 401 Unauthorized

**Solution:**
```bash
# 1. Log out and log back in to refresh session
# 2. Run script again to get fresh cookies

# 3. Check cookie expiration (advanced)
python3 auth-script.py opendata.maryland.gov
# Look for expiration dates in cookie details
```

---

## Best Practices

### ✅ DO

- Run `auth-script.py` standalone first to verify authentication
- Use `--dry-run` mode before executing state-changing operations
- Cache the `SocrataAuth` object for multiple requests
- Handle authentication errors gracefully
- Log out and back in if cookies seem stale

### ❌ DON'T

- Share cookie values (they're like passwords!)
- Commit scripts with hardcoded cookies
- Re-extract cookies for every request (use caching)
- Use Basic Auth for DELETE/POST/PUT/PATCH operations
- Run scripts against production without testing first

---

## Security Considerations

### Cookie Security

**Cookies are sensitive!**
- They provide full access to your account
- Treat them like passwords
- Don't log full cookie values
- Don't commit them to git

**In the scripts:**
```python
# ✅ Safe - Truncates cookies
print(f"Cookie: {cookie_value[:20]}...")

# ❌ Dangerous - Exposes full cookie
print(f"Cookie: {cookie_value}")
```

### Script Permissions

**What the script can do:**
- Read cookies from **your** browser
- Make API requests as **you**
- Only works on **your** computer (can't access other users' cookies)

**What it can't do:**
- Access other users' sessions
- Bypass Socrata's permission system
- Work on another computer without re-authentication

### Chrome Extension vs Python

| Aspect | Chrome Extension | Python Script |
|--------|------------------|---------------|
| Cookie Access | Via `chrome.cookies.getAll()` API | Via browser_cookie3 library |
| Decryption | Browser does it | OS Keychain access needed |
| Permissions | Requires `cookies` permission | Requires user's file permissions |
| Cross-Origin | Restricted by CORS | No CORS restrictions |

---

## Related Files

- **auth-script.py**: Main authentication module
- **example-using-auth.py**: Detailed usage examples
- **remove-users-modular-auth.py**: Production script using modular auth
- **verify-roles-removed.py**: Verification script
- **AUTH_README.md**: This file

---

## Questions?

Common questions answered:

**Q: Why not just use API key and secret?**
A: Socrata's API doesn't accept Basic Auth for DELETE/POST/PUT/PATCH operations. Returns 403.

**Q: Is this secure?**
A: Yes, it's using your legitimate browser session. Same as if you made the request through the browser.

**Q: Do I need to be logged in every time?**
A: Only when your session expires (usually 30+ days). As long as you're logged in to your browser, the script works.

**Q: Can I use this on a server?**
A: Not easily. This approach requires a browser with an active session. For servers, you'd need a different authentication method.

**Q: What if I use multiple browsers?**
A: The script tries all browsers. Log in with whichever browser you prefer.

---

**Last Updated:** February 2026
**Author:** Claude Code
**License:** MIT
