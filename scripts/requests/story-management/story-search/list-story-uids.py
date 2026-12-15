#!/usr/bin/env python3

import os
import requests
import sys
import json
import argparse

# Define API credentials and identifiers
DOMAIN = "data.ny.gov"
API_KEY = os.environ.get("API_KEY", "")
API_SECRET = os.environ.get("API_SECRET", "")

def list_all_stories(domain, api_key, api_secret, output_file=None, fetch_all=True):
    """
    Fetch all story UIDs from a Socrata domain using the catalog API.

    Args:
        domain: The Socrata domain (e.g., 'data.ny.gov')
        api_key: API key for authentication
        api_secret: API secret for authentication
        output_file: Optional file path to save results as JSON
        fetch_all: If True, fetch all stories with pagination. If False, only first 1000.
    """
    print(f"🔍 Searching for stories on {domain}...\n")

    # Use the catalog API to get all resources, then filter for stories
    endpoint = f"https://{domain}/api/catalog/v1"
    all_stories = []
    offset = 0
    limit = 1000

    try:
        while True:
            params = {
                'limit': limit,
                'offset': offset,
                'only': 'story'  # Filter for stories only
            }

            print(f"Fetching stories (offset: {offset}, limit: {limit})...")
            response = requests.get(
                endpoint,
                auth=(api_key, api_secret),
                params=params,
                headers={'Accept': 'application/json'},
                timeout=30
            )

            if response.status_code == 200:
                data = response.json()
                results = data.get('results', [])

                # Filter for stories based on resource type
                stories = [r for r in results if r.get('resource', {}).get('type') == 'story']

                if not stories and offset == 0:
                    print("⚠️ No stories found with 'only=story' filter. Trying without filter...\n")
                    # Try again without the 'only' filter
                    response = requests.get(
                        endpoint,
                        auth=(api_key, api_secret),
                        params={'limit': limit, 'offset': offset},
                        headers={'Accept': 'application/json'},
                        timeout=30
                    )

                    if response.status_code == 200:
                        data = response.json()
                        results = data.get('results', [])
                        stories = [r for r in results if r.get('resource', {}).get('type') == 'story']

                if stories:
                    all_stories.extend(stories)
                    print(f"  Found {len(stories)} stories in this batch (total: {len(all_stories)})")

                # Check if we should continue paginating
                if not fetch_all or len(stories) < limit:
                    break

                offset += limit

            elif response.status_code == 403:
                print("❌ Access forbidden (403)")
                print("The API credentials may not have permission to access the catalog.")
                return False
            elif response.status_code == 404:
                print("❌ Catalog endpoint not found (404)")
                return False
            else:
                print(f"❌ Error: {response.status_code}")
                if response.text:
                    print(f"Response: {response.text[:300]}")
                return False

        if all_stories:
            print(f"\n✅ Found {len(all_stories)} total stories!\n")

            # Prepare story data
            story_data = []
            for story in all_stories:
                resource = story.get('resource', {})
                story_info = {
                    'uid': resource.get('id'),
                    'title': resource.get('name', 'Untitled'),
                    'description': resource.get('description', ''),
                    'url': f"https://{domain}/stories/s/{resource.get('id')}"
                }
                story_data.append(story_info)

            # Save to file if requested
            if output_file:
                with open(output_file, 'w') as f:
                    json.dump(story_data, f, indent=2)
                print(f"💾 Saved results to: {output_file}\n")

            # Print summary
            print("Story UIDs:")
            print("=" * 60)

            for story_info in story_data:
                print(f"\nUID: {story_info['uid']}")
                print(f"Title: {story_info['title']}")
                if story_info['description']:
                    desc_preview = story_info['description'][:100] + "..." if len(story_info['description']) > 100 else story_info['description']
                    print(f"Description: {desc_preview}")
                print(f"URL: {story_info['url']}")

            print("\n" + "=" * 60)
            print(f"\nTotal: {len(all_stories)} stories")
            return True
        else:
            print("⚠️ No stories found in the catalog.")
            print("\nTip: Stories might require different permissions or may not be in the public catalog.")
            return False

    except requests.exceptions.RequestException as e:
        print(f"❌ Request error: {str(e)}")
        return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description='Fetch all story UIDs from a Socrata domain',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                                    # List all stories from data.ny.gov
  %(prog)s -d data.seattle.gov               # List stories from a different domain
  %(prog)s -o stories.json                   # Save results to JSON file
  %(prog)s --limit-1000                      # Only fetch first 1000 stories (faster)
        """
    )

    parser.add_argument(
        '-d', '--domain',
        default=DOMAIN,
        help=f'Socrata domain to query (default: {DOMAIN})'
    )

    parser.add_argument(
        '-o', '--output',
        help='Output file path to save results as JSON'
    )

    parser.add_argument(
        '--limit-1000',
        action='store_true',
        help='Only fetch first 1000 stories (faster, no pagination)'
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

    list_all_stories(
        domain=args.domain,
        api_key=args.api_key,
        api_secret=args.api_secret,
        output_file=args.output,
        fetch_all=not args.limit_1000
    )
