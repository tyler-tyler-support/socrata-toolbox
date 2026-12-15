#!/usr/bin/env python3

"""
Socrata Browser Cookie Authentication Module

This module provides authentication for Socrata API requests by extracting
cookies from your browser (Chrome, Firefox, or Safari) and obtaining CSRF tokens.

HOW IT WORKS:
-------------
1. Browser Cookie Extraction:
   - Browsers store cookies in local SQLite databases
   - Chrome (macOS): ~/Library/Application Support/Google/Chrome/Default/Cookies
   - Firefox (macOS): ~/Library/Application Support/Firefox/Profiles/*/cookies.sqlite
   - Safari (macOS): ~/Library/Cookies/Cookies.binarycookies

2. Decryption:
   - Browsers encrypt cookie values for security
   - macOS: Uses Keychain Access API for decryption
   - Windows: Uses DPAPI (Data Protection API)
   - Linux: Uses libsecret or hardcoded key

3. CSRF Token:
   - Required for state-changing operations (POST/PUT/PATCH/DELETE)
   - Can be found in cookies (socrata-csrf-token) or API response headers
   - Must be included as X-CSRF-Token header in requests

USAGE:
------
As a standalone script:
    python3 auth-script.py opendata.maryland.gov

As an imported module:
    from auth_script import SocrataAuth

    auth = SocrataAuth("opendata.maryland.gov")
    cookies = auth.get_cookies()
    csrf_token = auth.get_csrf_token()

    # Use in requests
    import requests
    headers = auth.build_headers(include_csrf=True)
    response = requests.delete(url, headers=headers)

REQUIREMENTS:
-------------
    pip install browser_cookie3 requests
"""

import browser_cookie3
import requests
from typing import Optional, Tuple, Dict, List
import sys


class SocrataAuth:
    """
    Handles authentication for Socrata API requests using browser cookies.

    This class extracts session cookies from your browser and obtains CSRF
    tokens needed for authenticated API requests.
    """

    def __init__(self, domain: str, verbose: bool = True):
        """
        Initialize the authentication handler.

        Args:
            domain: The Socrata domain (e.g., "opendata.maryland.gov")
            verbose: Whether to print status messages
        """
        self.domain = domain
        self.verbose = verbose
        self._cookie_string = None
        self._csrf_token = None
        self._cookies_list = None

    def get_cookies(self, force_refresh: bool = False) -> Optional[str]:
        """
        Extract cookies from browser for the configured domain.

        This method tries browsers in order: Chrome → Firefox → Safari

        HOW BROWSER COOKIES WORK:
        -------------------------
        1. browser_cookie3 library opens the browser's SQLite database
        2. Queries for cookies matching the domain
        3. Decrypts cookie values using OS-specific APIs:
           - macOS: Keychain Access (you may see a permission prompt)
           - Windows: DPAPI (Data Protection API)
           - Linux: libsecret or fallback key
        4. Returns cookie objects with name/value pairs

        Args:
            force_refresh: If True, re-extract cookies even if cached

        Returns:
            Cookie string in format "name1=value1; name2=value2; ..."
            or None if no cookies found
        """
        # Return cached cookies unless force refresh
        if self._cookie_string and not force_refresh:
            return self._cookie_string

        if self.verbose:
            print(f"Extracting cookies for {self.domain}...")

        # Try each browser in sequence
        browsers = [
            ("Chrome", browser_cookie3.chrome),
            ("Firefox", browser_cookie3.firefox),
            ("Safari", browser_cookie3.safari)
        ]

        for browser_name, browser_func in browsers:
            try:
                if self.verbose:
                    print(f"  → Trying {browser_name}...")

                # Extract cookies for this domain
                # This opens the browser's cookie database and reads it
                cj = browser_func(domain_name=self.domain)
                cookies = list(cj)

                if cookies:
                    # Format cookies as "name=value; name=value; ..."
                    # This matches the Cookie header format that HTTP expects
                    self._cookie_string = '; '.join(
                        [f"{cookie.name}={cookie.value}" for cookie in cookies]
                    )
                    self._cookies_list = cookies

                    if self.verbose:
                        print(f"  ✓ Found {len(cookies)} cookies from {browser_name}")
                        self._print_cookie_details(cookies)

                    return self._cookie_string

            except Exception as e:
                if self.verbose:
                    print(f"  ✗ {browser_name} failed: {str(e)}")
                continue

        if self.verbose:
            print("  ✗ No cookies found in any browser")

        return None

    def _print_cookie_details(self, cookies: List):
        """
        Print detailed information about extracted cookies (for debugging).

        Args:
            cookies: List of cookie objects
        """
        print("  → Cookie details:")
        for cookie in cookies:
            # Truncate value for security (don't print full session tokens)
            value_preview = cookie.value[:20] + "..." if len(cookie.value) > 20 else cookie.value
            print(f"     • {cookie.name}: {value_preview}")

    def extract_csrf_from_cookies(self) -> Optional[str]:
        """
        Extract CSRF token from the cookies if present.

        Socrata stores CSRF tokens in cookies with names:
        - socrata-csrf-token
        - csrf-token

        This is often faster than making an API call to get the token.

        Returns:
            CSRF token string or None if not found in cookies
        """
        if not self._cookies_list:
            # Need to get cookies first
            self.get_cookies()

        if not self._cookies_list:
            return None

        # Look for CSRF token in cookies
        csrf_cookie_names = ['socrata-csrf-token', 'csrf-token']

        for cookie in self._cookies_list:
            if cookie.name in csrf_cookie_names:
                if self.verbose:
                    print(f"  ✓ Found CSRF token in cookie: {cookie.name}")
                return cookie.value

        return None

    def get_csrf_token_from_api(self, cookies: Optional[str] = None) -> Optional[str]:
        """
        Fetch CSRF token from the API by making a request.

        HOW CSRF TOKENS WORK:
        ---------------------
        1. CSRF (Cross-Site Request Forgery) tokens prevent unauthorized requests
        2. The server generates a unique token for your session
        3. You must include this token in state-changing requests (POST/DELETE/etc)
        4. The token is returned in the X-CSRF-Token response header
        5. Common endpoints that return CSRF tokens:
           - /api/users/current (user info endpoint)
           - Any authenticated GET request

        Args:
            cookies: Optional cookie string (uses cached if not provided)

        Returns:
            CSRF token string or None if request failed
        """
        if cookies is None:
            cookies = self._cookie_string

        if not cookies:
            if self.verbose:
                print("  ✗ No cookies available for CSRF token request")
            return None

        url = f"https://{self.domain}/api/users/current"

        if self.verbose:
            print(f"  → Fetching CSRF token from {url}")

        try:
            # Make authenticated GET request
            response = requests.get(
                url,
                headers={'Cookie': cookies},
                timeout=30
            )

            # CSRF token is in response header
            csrf_token = (
                response.headers.get('X-CSRF-Token') or
                response.headers.get('x-csrf-token')
            )

            if csrf_token:
                if self.verbose:
                    token_preview = csrf_token[:20] + "..." if len(csrf_token) > 20 else csrf_token
                    print(f"  ✓ Got CSRF token from API: {token_preview}")
                return csrf_token
            else:
                if self.verbose:
                    print("  ✗ No CSRF token in response headers")
                return None

        except requests.exceptions.RequestException as e:
            if self.verbose:
                print(f"  ✗ Error fetching CSRF token: {e}")
            return None

    def get_csrf_token(self, force_api: bool = False) -> Optional[str]:
        """
        Get CSRF token, trying cookies first, then API.

        This method implements a two-stage strategy:
        1. First, check if CSRF token exists in cookies (fast, no network call)
        2. If not in cookies, fetch from API (slower, requires network call)

        Args:
            force_api: If True, skip cookie check and fetch from API

        Returns:
            CSRF token string or None if unavailable
        """
        # Return cached token if available
        if self._csrf_token and not force_api:
            return self._csrf_token

        if self.verbose:
            print(f"Getting CSRF token for {self.domain}...")

        # Strategy 1: Try extracting from cookies (fast)
        if not force_api:
            csrf_token = self.extract_csrf_from_cookies()
            if csrf_token:
                self._csrf_token = csrf_token
                return csrf_token

        # Strategy 2: Fetch from API (slower but reliable)
        csrf_token = self.get_csrf_token_from_api()
        if csrf_token:
            self._csrf_token = csrf_token
            return csrf_token

        if self.verbose:
            print("  ⚠️  No CSRF token available")

        return None

    def build_headers(
        self,
        include_csrf: bool = False,
        additional_headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, str]:
        """
        Build HTTP headers for API requests with authentication.

        This is a convenience method that combines cookies and CSRF token
        into properly formatted HTTP headers.

        HEADER FORMAT:
        --------------
        Cookie: name1=value1; name2=value2; name3=value3
        X-CSRF-Token: abc123def456...
        Accept: application/json

        Args:
            include_csrf: Whether to include X-CSRF-Token header
            additional_headers: Optional dict of extra headers to include

        Returns:
            Dictionary of HTTP headers ready for requests
        """
        headers = {
            'Accept': 'application/json'
        }

        # Add cookies if available
        if self._cookie_string:
            headers['Cookie'] = self._cookie_string

        # Add CSRF token if requested
        if include_csrf:
            if not self._csrf_token:
                # Try to get CSRF token if not cached
                self.get_csrf_token()

            if self._csrf_token:
                headers['X-CSRF-Token'] = self._csrf_token

        # Add any additional headers
        if additional_headers:
            headers.update(additional_headers)

        return headers

    def test_authentication(self) -> bool:
        """
        Test if authentication is working by calling /api/users/current.

        This makes a test request to verify:
        1. Cookies are valid and not expired
        2. You're properly authenticated
        3. You can make API requests

        Returns:
            True if authentication is working, False otherwise
        """
        if self.verbose:
            print(f"\nTesting authentication for {self.domain}...")

        # Get cookies first
        cookies = self.get_cookies()
        if not cookies:
            if self.verbose:
                print("  ✗ No cookies available")
            return False

        # Try to make an authenticated request
        url = f"https://{self.domain}/api/users/current"

        try:
            response = requests.get(
                url,
                headers={'Cookie': cookies},
                timeout=30
            )

            if response.status_code == 200:
                user_data = response.json()
                if self.verbose:
                    print(f"  ✓ Authentication successful!")
                    print(f"  → Logged in as: {user_data.get('screen_name', 'Unknown')}")
                    print(f"  → Email: {user_data.get('email', 'Unknown')}")
                    print(f"  → Role: {user_data.get('role_name', 'Unknown')}")
                return True
            else:
                if self.verbose:
                    print(f"  ✗ Authentication failed: {response.status_code}")
                    print(f"  → Response: {response.text[:200]}")
                return False

        except requests.exceptions.RequestException as e:
            if self.verbose:
                print(f"  ✗ Request failed: {e}")
            return False

    def get_full_auth(self) -> Tuple[Optional[str], Optional[str]]:
        """
        Get both cookies and CSRF token in one call.

        This is a convenience method for scripts that need both values.

        Returns:
            Tuple of (cookie_string, csrf_token)
            Either or both may be None if unavailable
        """
        cookies = self.get_cookies()
        csrf_token = self.get_csrf_token() if cookies else None
        return cookies, csrf_token


def main():
    """
    Standalone usage example and testing.
    """
    if len(sys.argv) < 2:
        print("Usage: python3 auth-script.py <domain>")
        print("Example: python3 auth-script.py opendata.maryland.gov")
        sys.exit(1)

    domain = sys.argv[1]

    print("=" * 70)
    print("SOCRATA BROWSER AUTHENTICATION TEST")
    print("=" * 70)
    print(f"Domain: {domain}")
    print("=" * 70)
    print()

    # Create authentication handler
    auth = SocrataAuth(domain, verbose=True)

    # Step 1: Get cookies
    print("\n" + "=" * 70)
    print("STEP 1: Extract Browser Cookies")
    print("=" * 70)
    cookies = auth.get_cookies()

    if not cookies:
        print("\n❌ Failed to get cookies. Please ensure:")
        print("  1. You're logged into the domain in your browser")
        print("  2. browser_cookie3 is installed: pip install browser_cookie3")
        print("  3. On macOS, you may need to allow Keychain access")
        sys.exit(1)

    # Step 2: Get CSRF token
    print("\n" + "=" * 70)
    print("STEP 2: Get CSRF Token")
    print("=" * 70)
    csrf_token = auth.get_csrf_token()

    if not csrf_token:
        print("\n⚠️  No CSRF token available (may not be needed for GET requests)")

    # Step 3: Test authentication
    print("\n" + "=" * 70)
    print("STEP 3: Test Authentication")
    print("=" * 70)
    success = auth.test_authentication()

    # Step 4: Show usage example
    print("\n" + "=" * 70)
    print("USAGE EXAMPLE")
    print("=" * 70)
    print("\nTo use this in your scripts:\n")
    print("```python")
    print("from auth_script import SocrataAuth")
    print("import requests")
    print()
    print(f'auth = SocrataAuth("{domain}")')
    print()
    print("# For GET requests (read-only)")
    print("headers = auth.build_headers()")
    print('response = requests.get(url, headers=headers)')
    print()
    print("# For POST/PUT/DELETE (state-changing)")
    print("headers = auth.build_headers(include_csrf=True)")
    print('response = requests.delete(url, headers=headers)')
    print("```")

    print("\n" + "=" * 70)
    if success:
        print("✅ Authentication is working correctly!")
    else:
        print("❌ Authentication test failed")
    print("=" * 70)


if __name__ == "__main__":
    main()
