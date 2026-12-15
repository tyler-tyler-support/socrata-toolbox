#!/usr/bin/env python3
"""
Socrata API Runner - Parameterized script for all common API operations
Supports cookie-based authentication with formatted response output
"""

import argparse
import json
import sys
import os
import requests
from urllib.parse import urljoin
from datetime import datetime

class SocrataAPIRunner:
    def __init__(self, domain, cookie=None, csrf=None):
        self.domain = domain
        self.base_url = f"https://{domain}"

        # Try to get credentials from environment or parameters
        if not cookie:
            cookie = os.environ.get('SOCRATA_COOKIE', '').strip()
        if not csrf:
            csrf = os.environ.get('SOCRATA_CSRF', '').strip()

        if not cookie:
            raise ValueError("Cookie required. Set SOCRATA_COOKIE env var or pass --cookie")

        self.cookie = cookie
        self.csrf = csrf or self._extract_csrf_from_cookie(cookie)

    def _extract_csrf_from_cookie(self, cookie_string):
        """Extract CSRF token from cookie string"""
        for part in cookie_string.split(';'):
            if 'socrata-csrf-token=' in part:
                return part.split('socrata-csrf-token=')[1].strip()
        return None

    def _get_headers(self, include_csrf=True, content_type='application/json'):
        """Build request headers"""
        headers = {
            'Cookie': self.cookie,
            'Accept': 'application/json',
            'Content-Type': content_type,
        }
        if include_csrf and self.csrf:
            headers['X-CSRF-Token'] = self.csrf
        return headers

    def _format_response(self, response_text, format_type='json'):
        """Format response output"""
        try:
            data = json.loads(response_text)

            if format_type == 'json':
                return json.dumps(data, indent=2)
            elif format_type == 'table' and isinstance(data, list):
                return self._format_as_table(data)
            elif format_type == 'summary':
                return self._format_summary(data)
            else:
                return json.dumps(data, indent=2)
        except json.JSONDecodeError:
            return response_text

    def _format_as_table(self, data):
        """Format list of dicts as simple table"""
        if not data:
            return "No data"

        if isinstance(data[0], dict):
            keys = list(data[0].keys())
            # Limit columns for readability
            keys = keys[:6]

            lines = []
            lines.append(" | ".join(keys))
            lines.append("-" * (sum(len(k) for k in keys) + len(keys) * 3))

            for item in data[:20]:  # Limit rows
                values = [str(item.get(k, ''))[:30] for k in keys]
                lines.append(" | ".join(values))

            if len(data) > 20:
                lines.append(f"... and {len(data) - 20} more rows")

            return "\n".join(lines)
        else:
            return str(data)

    def _format_summary(self, data):
        """Format as summary (count, keys, etc)"""
        if isinstance(data, list):
            return f"Array with {len(data)} items"
        elif isinstance(data, dict):
            return f"Object with keys: {', '.join(list(data.keys())[:10])}"
        else:
            return str(type(data).__name__)

    def get_configurations(self, out_format='json'):
        """GET /api/configurations/"""
        url = urljoin(self.base_url, '/api/configurations/')
        resp = requests.get(url, headers=self._get_headers(include_csrf=False))
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def create_configuration(self, config_type, name, default=False, properties=None, out_format='json'):
        """POST /api/configurations/"""
        url = urljoin(self.base_url, '/api/configurations/')
        data = {
            'type': config_type,
            'name': name,
            'default': default,
        }
        if properties:
            data['properties'] = properties

        resp = requests.post(
            url,
            json=data,
            headers=self._get_headers(include_csrf=True)
        )
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def update_property(self, config_id, property_name, property_value, out_format='json'):
        """PUT /api/configurations/{id}/properties/{name}"""
        url = urljoin(self.base_url, f'/api/configurations/{config_id}/properties/{property_name}')

        # Handle native objects vs strings
        try:
            value = json.loads(property_value) if isinstance(property_value, str) else property_value
        except json.JSONDecodeError:
            value = property_value

        data = {'value': value}

        resp = requests.put(
            url,
            json=data,
            headers=self._get_headers(include_csrf=True)
        )
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def get_users(self, offset=0, limit=10000, out_format='table'):
        """GET /api/catalog/v1/users"""
        url = urljoin(self.base_url, '/api/catalog/v1/users')
        params = {
            'search_context': self.domain,
            'domain': self.domain,
            'offset': offset,
            'limit': limit,
        }
        resp = requests.get(
            url,
            params=params,
            headers=self._get_headers(include_csrf=False)
        )
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def get_approvals(self, out_format='json'):
        """GET /api/approvals"""
        url = urljoin(self.base_url, '/api/approvals')
        resp = requests.get(url, headers=self._get_headers(include_csrf=False))
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def update_approval_task(self, task_id, preset_state, out_format='json'):
        """PUT /api/approvals?method=updateTask&taskId={id}"""
        url = urljoin(self.base_url, f'/api/approvals?method=updateTask&taskId={task_id}')
        data = {'presetState': preset_state}

        resp = requests.put(
            url,
            json=data,
            headers=self._get_headers(include_csrf=True)
        )
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def get_datasets(self, out_format='table'):
        """GET /api/datasets.json"""
        url = urljoin(self.base_url, '/api/datasets.json')
        resp = requests.get(url, headers=self._get_headers(include_csrf=False))
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def search_stories(self, query, out_format='table'):
        """GET /api/stories with search"""
        url = urljoin(self.base_url, '/api/stories')
        params = {'search': query}
        resp = requests.get(url, params=params, headers=self._get_headers(include_csrf=False))
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def get_agents(self, out_format='json'):
        """GET /api/publishing/v1/connection_agent"""
        url = urljoin(self.base_url, '/api/publishing/v1/connection_agent')
        resp = requests.get(url, headers=self._get_headers(include_csrf=False))
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def get_agent(self, agent_uid, out_format='json'):
        """GET /api/publishing/v1/connection_agent/{agent_uid}"""
        url = urljoin(self.base_url, f'/api/publishing/v1/connection_agent/{agent_uid}')
        resp = requests.get(url, headers=self._get_headers(include_csrf=False))
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def get_schedules(self, out_format='table'):
        """GET /api/publishing/v1/schedule"""
        url = urljoin(self.base_url, '/api/publishing/v1/schedule')
        resp = requests.get(url, headers=self._get_headers(include_csrf=False))
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def get_schedule(self, dataset_4x4, out_format='json'):
        """GET /api/publishing/v1/schedule/{dataset_4x4}"""
        url = urljoin(self.base_url, f'/api/publishing/v1/schedule/{dataset_4x4}')
        resp = requests.get(url, headers=self._get_headers(include_csrf=False))
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def update_schedule_cadence(self, dataset_4x4, cron, timezone, out_format='json'):
        """PUT /api/publishing/v1/schedule/{dataset_4x4} - Update cadence"""
        url = urljoin(self.base_url, f'/api/publishing/v1/schedule/{dataset_4x4}')
        data = {
            'cadence': {
                'cron': cron,
                'timezone': timezone,
            },
            'cron_in_timezone': True,
        }
        resp = requests.put(
            url,
            json=data,
            headers=self._get_headers(include_csrf=True)
        )
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def run_schedule(self, dataset_4x4, out_format='json'):
        """PUT /api/publishing/v1/schedule/{dataset_4x4}/run"""
        url = urljoin(self.base_url, f'/api/publishing/v1/schedule/{dataset_4x4}/run')
        resp = requests.put(
            url,
            json={},
            headers=self._get_headers(include_csrf=True)
        )
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def transfer_schedule_ownership(self, dataset_4x4, user_4x4, out_format='json'):
        """PATCH /api/publishing/v1/schedule/{dataset_4x4}/chown/{user_4x4}"""
        url = urljoin(self.base_url, f'/api/publishing/v1/schedule/{dataset_4x4}/chown/{user_4x4}')
        resp = requests.patch(
            url,
            json={},
            headers=self._get_headers(include_csrf=True)
        )
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def get_cases(self, out_format='table'):
        """GET Socrata cases from informatics dataset"""
        url = 'https://informatics.data.socrata.com/resource/83s7-gkvh.json?$limit=1000&$order=modifiedon DESC'
        resp = requests.get(url, headers={'Accept': 'application/json'})
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def get_cases_for_user(self, username, out_format='table'):
        """GET Socrata cases filtered by assigned user"""
        url = f'https://informatics.data.socrata.com/resource/83s7-gkvh.json?$limit=1000&$order=modifiedon DESC&$where=owneridname="{username}"'
        resp = requests.get(url, headers={'Accept': 'application/json'})
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)

    def add_users_to_role(self, role_id, addresses, out_format='json'):
        """POST /api/future_accounts?method=createMultiple"""
        url = urljoin(self.base_url, '/api/future_accounts?method=createMultiple')

        # addresses can be a single email or comma-separated list
        if isinstance(addresses, list):
            # Join with comma + newline
            addresses_str = ',\n'.join(addresses)
        else:
            addresses_str = addresses

        data = {
            'addresses': addresses_str,
            'roleId': str(role_id),
        }

        resp = requests.post(
            url,
            data=data,  # requests will form-encode this
            headers=self._get_headers(include_csrf=True, content_type='application/x-www-form-urlencoded')
        )
        resp.raise_for_status()
        return self._format_response(resp.text, out_format)


def main():
    parser = argparse.ArgumentParser(
        description='Socrata API Runner - Execute common Socrata API operations',
        epilog="""
Examples:
  # Configurations
  python3 socrata-api-runner.py get-configs --domain tyler-edp.demo.socrata.com

  # Users
  python3 socrata-api-runner.py get-users --domain tyler-edp.demo.socrata.com
  python3 socrata-api-runner.py add-users --domain tyler-edp.demo.socrata.com --role-id 24626 --emails "user@example.com"

  # Gateways & Schedules
  python3 socrata-api-runner.py get-agents --domain tyler-edp.demo.socrata.com
  python3 socrata-api-runner.py get-schedules --domain tyler-edp.demo.socrata.com
  python3 socrata-api-runner.py get-schedule --domain tyler-edp.demo.socrata.com --dataset-4x4 nc67-uf89
  python3 socrata-api-runner.py update-schedule --domain tyler-edp.demo.socrata.com --dataset-4x4 nc67-uf89 --cron "0 14 * * *" --timezone "America/Los_Angeles"
  python3 socrata-api-runner.py run-schedule --domain tyler-edp.demo.socrata.com --dataset-4x4 nc67-uf89

  # Cases (from Informatics dataset)
  python3 socrata-api-runner.py get-cases
  python3 socrata-api-runner.py get-cases-for-user --username "John Doe"
        """
    )

    parser.add_argument('command', choices=[
        'get-configs', 'create-config', 'update-property',
        'get-users', 'add-users', 'get-datasets', 'search-stories',
        'get-approvals', 'update-approval',
        'get-agents', 'get-agent', 'get-schedules', 'get-schedule',
        'create-schedule', 'update-schedule', 'run-schedule', 'transfer-schedule',
        'get-cases', 'get-cases-for-user'
    ], help='API operation to perform')

    parser.add_argument('--domain', required=True, help='Socrata domain (e.g., tyler-edp.demo.socrata.com)')
    parser.add_argument('--cookie', help='Session cookie (default: SOCRATA_COOKIE env var)')
    parser.add_argument('--csrf', help='CSRF token (default: extracted from cookie)')
    parser.add_argument('--format', choices=['json', 'table', 'summary'], help='Output format')

    # Command-specific arguments
    parser.add_argument('--type', help='Configuration type (for create-config)')
    parser.add_argument('--name', help='Configuration name (for create-config) or property name (for update-property)')
    parser.add_argument('--value', help='Property value (for update-property)')
    parser.add_argument('--config-id', type=int, help='Configuration ID (for update-property)')
    parser.add_argument('--task-id', type=int, help='Task ID (for update-approval)')
    parser.add_argument('--preset-state', help='Preset state (for update-approval): approved/pending/rejected')
    parser.add_argument('--query', help='Search query (for search-stories)')
    parser.add_argument('--role-id', type=int, help='Role ID (for add-users)')
    parser.add_argument('--emails', help='Email addresses to add (comma-separated, for add-users)')
    parser.add_argument('--agent-uid', help='Gateway agent UUID (for get-agent)')
    parser.add_argument('--dataset-4x4', help='Dataset 4x4 ID (for schedule operations)')
    parser.add_argument('--cron', help='Cron expression (for update-schedule)')
    parser.add_argument('--timezone', help='Timezone (for update-schedule, e.g., America/Los_Angeles)')
    parser.add_argument('--user-4x4', help='User 4x4 ID (for transfer-schedule)')
    parser.add_argument('--username', help='Username (for get-cases-for-user)')
    parser.add_argument('--default', action='store_true', help='Set as default config')
    parser.add_argument('--offset', type=int, default=0, help='Offset for pagination')
    parser.add_argument('--limit', type=int, default=10000, help='Limit for pagination')

    args = parser.parse_args()

    try:
        runner = SocrataAPIRunner(args.domain, args.cookie, args.csrf)

        if args.command == 'get-configs':
            fmt = args.format or 'json'
            result = runner.get_configurations(fmt)

        elif args.command == 'create-config':
            if not args.type or not args.name:
                parser.error('--type and --name required for create-config')
            fmt = args.format or 'json'
            result = runner.create_configuration(args.type, args.name, args.default, out_format=fmt)

        elif args.command == 'update-property':
            if not args.config_id or not args.name or not args.value:
                parser.error('--config-id, --name, and --value required for update-property')
            fmt = args.format or 'json'
            result = runner.update_property(args.config_id, args.name, args.value, fmt)

        elif args.command == 'get-users':
            fmt = args.format or 'table'
            result = runner.get_users(args.offset, args.limit, fmt)

        elif args.command == 'add-users':
            if not args.role_id or not args.emails:
                parser.error('--role-id and --emails required for add-users')
            fmt = args.format or 'json'
            # Parse emails (comma or semicolon separated)
            emails = [e.strip() for e in args.emails.replace(';', ',').split(',')]
            result = runner.add_users_to_role(args.role_id, emails, fmt)

        elif args.command == 'get-datasets':
            fmt = args.format or 'table'
            result = runner.get_datasets(fmt)

        elif args.command == 'search-stories':
            if not args.query:
                parser.error('--query required for search-stories')
            fmt = args.format or 'table'
            result = runner.search_stories(args.query, fmt)

        elif args.command == 'get-approvals':
            fmt = args.format or 'json'
            result = runner.get_approvals(fmt)

        elif args.command == 'update-approval':
            if not args.task_id or not args.preset_state:
                parser.error('--task-id and --preset-state required for update-approval')
            fmt = args.format or 'json'
            result = runner.update_approval_task(args.task_id, args.preset_state, fmt)

        elif args.command == 'get-agents':
            fmt = args.format or 'json'
            result = runner.get_agents(fmt)

        elif args.command == 'get-agent':
            if not args.agent_uid:
                parser.error('--agent-uid required for get-agent')
            fmt = args.format or 'json'
            result = runner.get_agent(args.agent_uid, fmt)

        elif args.command == 'get-schedules':
            fmt = args.format or 'table'
            result = runner.get_schedules(fmt)

        elif args.command == 'get-schedule':
            if not args.dataset_4x4:
                parser.error('--dataset-4x4 required for get-schedule')
            fmt = args.format or 'json'
            result = runner.get_schedule(args.dataset_4x4, fmt)

        elif args.command == 'update-schedule':
            if not args.dataset_4x4 or not args.cron or not args.timezone:
                parser.error('--dataset-4x4, --cron, and --timezone required for update-schedule')
            fmt = args.format or 'json'
            result = runner.update_schedule_cadence(args.dataset_4x4, args.cron, args.timezone, fmt)

        elif args.command == 'run-schedule':
            if not args.dataset_4x4:
                parser.error('--dataset-4x4 required for run-schedule')
            fmt = args.format or 'json'
            result = runner.run_schedule(args.dataset_4x4, fmt)

        elif args.command == 'transfer-schedule':
            if not args.dataset_4x4 or not args.user_4x4:
                parser.error('--dataset-4x4 and --user-4x4 required for transfer-schedule')
            fmt = args.format or 'json'
            result = runner.transfer_schedule_ownership(args.dataset_4x4, args.user_4x4, fmt)

        elif args.command == 'create-schedule':
            parser.error('create-schedule requires complex payload; use curl or see documentation')

        elif args.command == 'get-cases':
            fmt = args.format or 'table'
            result = runner.get_cases(fmt)

        elif args.command == 'get-cases-for-user':
            if not args.username:
                parser.error('--username required for get-cases-for-user')
            fmt = args.format or 'table'
            result = runner.get_cases_for_user(args.username, fmt)

        print(result)

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
