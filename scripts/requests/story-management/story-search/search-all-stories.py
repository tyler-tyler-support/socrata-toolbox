#!/usr/bin/env python3

import os
import re
import requests
import argparse
import json
import time
from typing import List, Dict

# Define API credentials and identifiers
DOMAIN = "data.ny.gov"
API_KEY = os.environ.get("API_KEY", "")
API_SECRET = os.environ.get("API_SECRET", "")


def get_all_story_uids(domain, api_key, api_secret, limit=None):
    """
    Fetch all story UIDs from a Socrata domain using the catalog API.

    Returns:
        List of dicts with 'uid', 'title', and 'url' keys
    """
    print(f"🔍 Fetching story list from {domain}...\n")

    endpoint = f"https://{domain}/api/catalog/v1"
    stories = []
    offset = 0
    batch_limit = 1000

    while True:
        params = {
            'limit': batch_limit,
            'offset': offset,
            'only': 'story'
        }

        try:
            response = requests.get(
                endpoint,
                auth=(api_key, api_secret),
                params=params,
                headers={'Accept': 'application/json'},
                timeout=30
            )

            if response.status_code != 200:
                print(f"❌ Failed to fetch catalog: {response.status_code}")
                break

            data = response.json()
            results = data.get('results', [])

            # No more results to fetch
            if not results:
                break

            # Filter for stories that actually belong to this domain
            batch_stories = [
                r for r in results
                if r.get('resource', {}).get('type') == 'story'
                and r.get('metadata', {}).get('domain') == domain
            ]

            # Extract story info (even if batch is empty, we continue to next batch)
            for story in batch_stories:
                resource = story.get('resource', {})
                stories.append({
                    'uid': resource.get('id'),
                    'title': resource.get('name', 'Untitled'),
                    'url': f"https://{domain}/stories/s/{resource.get('id')}"
                })

            if batch_stories:
                print(f"  Fetched {len(batch_stories)} stories (total: {len(stories)})")

            # Check if we should continue or if we hit the limit
            if limit and len(stories) >= limit:
                stories = stories[:limit]
                break

            # Continue if there are more results to fetch (check total results, not filtered)
            if len(results) < batch_limit:
                break

            offset += batch_limit
            time.sleep(0.5)  # Small delay to avoid overwhelming the server

        except requests.exceptions.RequestException as e:
            print(f"❌ Request error: {str(e)}")
            break

    print(f"\n✅ Found {len(stories)} stories total\n")
    return stories


def search_story_content(domain, uid, api_key, api_secret, search_string):
    """
    Fetch a story's draft content (like story-url-search.py) and search for a string.

    Returns:
        Number of matches found, or None if story couldn't be fetched
    """
    # Use the draft API endpoint with authentication (like story-url-search.py)
    url = f"https://{domain}/stories/api/v1/stories/{uid}/drafts/latest"

    try:
        response = requests.get(url, auth=(api_key, api_secret), timeout=30)

        if response.status_code == 200:
            story_json = response.json()
            # Convert JSON to string for searching (like story-url-search.py)
            content_str = str(story_json)

            # Use case-insensitive search
            matches = re.findall(re.escape(search_string), content_str, flags=re.IGNORECASE)
            return len(matches)
        else:
            return None

    except requests.exceptions.RequestException:
        return None


def search_all_stories(domain, api_key, api_secret, search_string, limit=None):
    """
    Search all stories on a domain for a specific string.
    """
    print("=" * 70)
    print(f"Searching for: {search_string}")
    print("=" * 70)
    print()

    # Get all story UIDs
    stories = get_all_story_uids(domain, api_key, api_secret, limit)

    if not stories:
        print("❌ No stories found to search")
        return

    # Search each story
    print(f"🔎 Searching {len(stories)} stories for '{search_string}'...\n")

    matches_found = []
    errors = 0

    for i, story in enumerate(stories, 1):
        uid = story['uid']
        title = story['title']

        # Show progress every 50 stories
        if i % 50 == 0 or i == 1:
            print(f"  Progress: {i}/{len(stories)} stories searched...", flush=True)

        match_count = search_story_content(domain, uid, api_key, api_secret, search_string)

        if match_count is None:
            errors += 1
        elif match_count > 0:
            matches_found.append({
                'uid': uid,
                'title': title,
                'url': story['url'],
                'match_count': match_count
            })

    # Display results
    print("\n" + "=" * 70)
    print("SEARCH RESULTS")
    print("=" * 70)
    print()

    if matches_found:
        print(f"✅ Found '{search_string}' in {len(matches_found)} stories:\n")

        for match in matches_found:
            print(f"UID: {match['uid']}")
            print(f"Title: {match['title']}")
            print(f"Matches: {match['match_count']}")
            print(f"URL: {match['url']}")
            print()
    else:
        print(f"⚠️ String '{search_string}' not found in any stories")

    if errors > 0:
        print(f"\n⚠️ {errors} stories could not be accessed")

    print(f"\nTotal searched: {len(stories)} stories")
    print(f"Stories with matches: {len(matches_found)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description='Search all stories on a Socrata domain for a specific string',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "data.ny.gov/submit-app"                    # Search all stories
  %(prog)s "https://example.com" --limit 100          # Search first 100 stories
  %(prog)s "my-string" -d data.seattle.gov            # Search different domain
        """
    )

    parser.add_argument(
        'search_string',
        help='String to search for in story content'
    )

    parser.add_argument(
        '-d', '--domain',
        default=DOMAIN,
        help=f'Socrata domain to query (default: {DOMAIN})'
    )

    parser.add_argument(
        '--limit',
        type=int,
        help='Limit number of stories to search (for testing)'
    )

    parser.add_argument(
        '-k', '--api-key',
        default=API_KEY,
        help='API key for authentication'
    )

    parser.add_argument(
        '-s', '--api-secret',
        default=API_SECRET,
        help='API secret for authentication'
    )

    args = parser.parse_args()

    search_all_stories(
        domain=args.domain,
        api_key=args.api_key,
        api_secret=args.api_secret,
        search_string=args.search_string,
        limit=args.limit
    )
