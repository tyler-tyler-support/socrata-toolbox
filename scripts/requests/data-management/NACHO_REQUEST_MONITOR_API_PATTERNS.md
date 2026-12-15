# Nacho Request Monitor - API Patterns & Analysis

**Reference Project:** `/Users/tyler.cooper/Documents/GitHub/nacho-request-refactor`  
**Purpose:** Chrome extension for monitoring failed HTTP requests on Socrata-powered data portals  
**Status:** MVP Complete - 60 passing tests, 80%+ coverage

---

## Overview

The Nacho Request Monitor extension provides intelligent request monitoring, categorization, and debugging for Socrata API calls. It captures and analyzes all requests across data portals and provides structured data about API versions, resource types, operations, and errors.

---

## API Endpoints Monitored

### Core Socrata APIs

| Endpoint Pattern | API Version | Resource Type | Purpose |
|---|---|---|---|
| `/api/views/{4x4}` | v3 | View metadata | Dataset metadata access |
| `/api/views/{4x4}/rows` | v3 | Query | SoQL queries |
| `/api/views/{4x4}/rows.{format}` | v3 | Export | Export data (CSV, JSON, GeoJSON) |
| `/api/views/{4x4}.{format}` | v3 | Data | Direct format access |
| `/resource/{4x4}` | v2.1 | Data | Resource endpoint |
| `/resource/{4x4}.{format}` | v2.1 | Data | Resource exports |
| `/api/catalog/v1` | v2.1 | Catalog | Catalog API access |
| `/api/catalog/v1/users` | v2.1 | Catalog | User management |
| `/api/publishing/v1/schedule` | Publishing | Publish | Dataset schedules |
| `/api/publishing/v1/connection_agent` | Publishing | Publish | Gateway agents |

---

## API Version Detection

The extension categorizes requests into API versions based on URL patterns:

```typescript
parseApiVersion(url: string): 'v3' | 'v2.1' | 'v2.0' | 'unknown'

// v3: Contains /api/views/
if (url.includes('/api/views/')) return 'v3';

// v2.1: Contains /resource/ or /api/catalog/v1
if (url.includes('/resource/')) return 'v2.1';
if (url.includes('/api/catalog/v1')) return 'v2.1';

// v2.0: Contains /api/catalog/ (older catalog)
if (url.includes('/api/catalog/')) return 'v2.0';

// Unknown: No pattern match
return 'unknown';
```

---

## Resource Type Classification

```typescript
parseResourceType(url: string): 'query' | 'export' | 'data' | 'view' | 'catalog' | 'publish' | 'other'

// Query: /rows endpoint
if (url.includes('/rows')) return 'query';

// Export: /rows.{format} endpoint
if (url.includes('/rows.csv') || url.includes('/rows.json')) return 'export';

// Data: /resource/ endpoint or format extensions
if (url.includes('/resource/') || url.match(/\.(json|csv|geojson|rdf)$/)) return 'data';

// View: /api/views/ metadata
if (url.includes('/api/views/')) return 'view';

// Catalog: /api/catalog/ endpoints
if (url.includes('/api/catalog/')) return 'catalog';

// Publishing: /api/publishing/ endpoints
if (url.includes('/api/publishing/')) return 'publish';

// Other: Unrecognized patterns
return 'other';
```

---

## Operation Classification

```typescript
parseOperation(method: string, url: string): 'read' | 'query' | 'create' | 'update' | 'delete'

// GET: Read or query depending on URL
if (method === 'GET') {
  return url.includes('/rows') ? 'query' : 'read';
}

// POST: Create
if (method === 'POST') return 'create';

// PUT/PATCH: Update
if (method === 'PUT' || method === 'PATCH') return 'update';

// DELETE: Delete
if (method === 'DELETE') return 'delete';

// Default
return 'read';
```

---

## Data Format Detection

```typescript
parseFormat(url: string): 'json' | 'csv' | 'geojson' | 'rdf' | null

// Based on URL extension
.json     → 'json'
.csv      → 'csv'
.geojson  → 'geojson'
.rdf      → 'rdf'
(none)    → null
```

---

## Error Classification

```typescript
categorizeError(status: number): 'auth' | 'rate-limit' | 'client' | 'server' | null

// Authentication/Authorization errors
401, 403  → 'auth'

// Rate limiting
429       → 'rate-limit'

// Client errors
400-499   → 'client'

// Server errors
500-599   → 'server'

// Success (no error)
200-299   → null
```

---

## Request Logging & Capture

### Captured Data per Request

```typescript
interface LogEntry {
  url: string;                    // Full request URL
  method: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH';
  status: number;                 // HTTP status code
  ts: number;                     // Timestamp (ms)
  requestId: string;              // X-Socrata-RequestId header
  domain: string;                 // Domain hostname
  duration: number | null;        // Request duration (ms)
  sessionCookie: string | null;   // _frontend_session value
  csrfToken: string | null;       // socrata-csrf-token value
  
  // Parsed classification fields:
  apiVersion: 'v3' | 'v2.1' | 'v2.0' | 'unknown';
  resourceType: 'query' | 'export' | 'data' | 'view' | 'catalog' | 'publish' | 'other';
  operation: 'read' | 'query' | 'create' | 'update' | 'delete';
  format: 'json' | 'csv' | 'geojson' | 'rdf' | null;
  errorCategory: 'auth' | 'rate-limit' | 'client' | 'server' | null;
}
```

### Logging Logic

1. **Capture trigger**: Only requests with `X-Socrata-RequestId` response header
2. **Status filter**: Initially captures all 3xx+ status codes (errors)
3. **Domain validation**: Only log requests from active tab's domain (security)
4. **Denylist support**: Skip domains in user's denylist
5. **Storage**: Retained for configurable period (default: 7 days)
6. **Quota handling**: Prunes oldest entries if storage quota exceeded

---

## Cookie & CSRF Token Capture

The extension captures authentication credentials from request headers:

```typescript
// From request Cookie header
_frontend_session: string;    // Session identifier
socrata-csrf-token: string;   // CSRF protection token

// Storage location
domainCookies.set(domain, {
  cookies: { _frontend_session, 'socrata-csrf-token': ... },
  timestamp: Date.now()
});
```

**Security note:** Credentials stored in extension storage, not transmitted externally.

---

## Socrata Cases API Integration

### Dataset Used

- **Domain:** `informatics.data.socrata.com`
- **Dataset ID:** `83s7-gkvh`
- **Endpoint:** `https://informatics.data.socrata.com/resource/83s7-gkvh.json`

### Query Parameters

```typescript
// Built via SocrataService.buildApiUrl()

$limit: 1000              // Max rows per request
$order: modifiedon DESC   // Sort by modified date, newest first
$where: ...              // Optional filter conditions
```

### Case Data Mapping

| API Field | Display Field | Type |
|---|---|---|
| `tyl_id` | Case ID | string |
| `title` | Case Title | string |
| `statuscode` | Status | string |
| `prioritycode` | Priority | string |
| `owneridname` | Assigned To | string |
| `customeridname` | Customer | string |
| `tyl_productmoduleproductidname` | Product | string |
| `case_created_on` | Created Date | ISO-8601 |
| `modifiedon` | Modified Date | ISO-8601 |

### Fetch Methods

```typescript
// All cases
await service.fetchCases()

// Cases for specific user
await service.fetchCasesForUser(username)

// With optional filters
service.buildApiUrl({ assigned_to: 'user@example.com' })
```

---

## Request Monitoring Workflow

### Phase 1: Request Initiation
```
chrome.webRequest.onBeforeRequest
  ↓
Record request start time
  ↓
requestStartTimes.set(requestId, timestamp)
```

### Phase 2: Headers Captured
```
chrome.webRequest.onBeforeSendHeaders
  ↓
Extract Cookie header
  ↓
Parse cookie pairs (name=value)
  ↓
Store in domainCookies map per domain
```

### Phase 3: Request Completion
```
chrome.webRequest.onCompleted
  ↓
Check for X-Socrata-RequestId header
  ↓
Parse URL for API classification
  ↓
Calculate duration (now - startTime)
  ↓
Create LogEntry with all metadata
  ↓
Store in chrome.storage.local by domain
```

### Phase 4: Maintenance
```
Daily alarm triggers (purgeOldLogs)
  ↓
Scan all domain logs (logs:{domain} keys)
  ↓
Filter out entries older than retention period
  ↓
Update storage with pruned data
```

---

## Error Handling Patterns

### Request Errors

```typescript
// 401/403: Authentication/authorization failure
errorCategory: 'auth'
Suggests: Cookie expired, insufficient permissions

// 429: Rate limiting
errorCategory: 'rate-limit'
Suggests: Too many requests, backoff needed

// 4xx: Client errors (other)
errorCategory: 'client'
Suggests: Invalid request, bad parameters, not found

// 5xx: Server errors
errorCategory: 'server'
Suggests: Server problem, retry recommended
```

### Storage Errors

```typescript
// Quota exceeded
→ Prune to most recent 100 entries
→ Retry storage write
→ Log error if second attempt fails

// Tab closed/not found
→ Clean up tab mappings
→ Continue monitoring other tabs
```

---

## Usage in Our Tooling

### Potential Master Script Commands

```bash
# Analyze request patterns from captured logs
python3 socrata-api-runner.py analyze-requests --domain tyler-edp.demo.socrata.com

# Export request history
python3 socrata-api-runner.py export-logs --domain tyler-edp.demo.socrata.com --format csv

# Get cases from Informatics dataset
python3 socrata-api-runner.py get-cases --domain informatics.data.socrata.com
```

### Integration Points

1. **Request Analysis** - Use captured X-Socrata-RequestId for debugging
2. **Case Tracking** - Pull Socrata case data for reference
3. **Error Patterns** - Analyze captured error categories
4. **API Testing** - Use captured CSRF tokens for scripting

---

## API Response Format

### Standard SoQL Query Response

```json
[
  {
    "field1": "value1",
    "field2": "value2",
    "field3": 123
  }
]
```

### Catalog API Response

```json
{
  "resultSetSize": 1000,
  "results": [
    {
      "id": "abc-123",
      "name": "Dataset Name",
      "type": "dataset"
    }
  ]
}
```

### Case Data Structure (Informatics)

```json
{
  "tyl_id": "CASE-12345",
  "title": "Issue Description",
  "statuscode": "Active",
  "prioritycode": "High",
  "owneridname": "John Doe",
  "case_created_on": "2026-01-01T12:00:00",
  "modifiedon": "2026-12-10T14:30:00"
}
```

---

## Security Considerations

1. **Same-Origin Policy**: Only log requests from active tab's domain
2. **Credential Storage**: Cookies stored locally, not sent to external services
3. **Denylist Support**: Users can exclude sensitive domains
4. **Storage Isolation**: Per-domain logs in isolated storage keys
5. **Data Retention**: Auto-purge after configured retention period

---

## Performance Optimization

- **Request tracking**: Map-based storage (1000 max requests before pruning)
- **Cookie caching**: Per-domain caching with timestamps
- **Storage quota**: Monitor and prune when quota exceeded
- **Async logging**: Non-blocking writes to storage
- **Minimal overhead**: < 1ms per request on average

---

## See Also

- Nacho Request Monitor project: `/Users/tyler.cooper/Documents/GitHub/nacho-request-refactor`
- Socrata API documentation: https://dev.socrata.com/
- Chrome Web Request API: https://developer.chrome.com/docs/extensions/reference/webRequest/
- Chrome Storage API: https://developer.chrome.com/docs/extensions/reference/storage/
