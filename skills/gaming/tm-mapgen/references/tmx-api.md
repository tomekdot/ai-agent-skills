# TMX API Reference — Trackmania Exchange Public API

## Base URL
```
https://trackmania.exchange/api
```

## Authentication
None required for public data. No API key needed.

## Endpoints

### Search Tracks
```
GET /tracks?fields=<fields>&page=1&pageSize=20&style=3
```

**Required params:**
- `fields` — comma-separated list of fields to return (REQUIRED, no default fields)

**Optional params:**
- `page` — page number (1-indexed, default: 1)
- `pageSize` — results per page (default: 40, max: 100)
- `style` — filter by style ID (may not always work)
- `name` — filter by track name
- `author` — filter by author name
- `type` — filter by map type ID
- `environment` — filter by environment ID
- `lengthMin` / `lengthMax` — length range in ms
- `difficultyMin` / `difficultyMax` — difficulty range (0-5)
- `tags` — comma-separated tag names
- `order1` — sort order ID

**Valid field names:**
`MapId`, `Name`, `Authors`, `Style`, `Length`, `Difficulty`, `Tags`, `Uploader`, `Uploader.UserId`, `Uploader.Name`, `Environment`, `Type`, `MapType`, `Mood`, `UpdatedAt`, `UploadedAt`

**Response:**
```json
{
  "More": true,
  "Results": [
    {
      "MapId": 329738,
      "Name": "Mood Up",
      "Authors": [{"User": {"UserId": 44871, "Name": "Mosqido"}, "Role": ""}],
      "Style": 27,
      "Length": 38655,
      "Difficulty": 1,
      "Tags": [{"TagId": 27, "Name": "Mixed", "Color": ""}],
      "Uploader": {"Name": "Mosqido"},
      "Environment": 1,
      "Type": 0
    }
  ]
}
```

### Get Single Track
```
GET /tracks/{mapId}?fields=<fields>
```

### Get Map Image
```
GET /mapimage/{mapId}
```

### Get Map Thumbnail
```
GET /mapthumb/{mapId}
```

### Download Map (.Gbx file)
```
GET /maps/download/{mapId}
```
Returns raw binary .Gbx file (MIME: application/x-gbx).

## Style IDs
| ID | Name |
|----|------|
| 1 | Race |
| 2 | FullSpeed |
| 3 | Tech |
| 4 | ? |
| 5 | Stunt / LOL |
| 15 | Dirt |
| 17 | ? |
| 23 | Kacky |
| 25 | ? |
| 26 | Mini / Remake |
| 27 | Mixed |
| 45 | Pathfinding |
| 50 | SnowCar / Slow Motion |
| 60 | SpeedMapping |
| 62 | Cruise Control |

## Environment IDs
| ID | Name |
|----|------|
| 1 | Stadium |

## Error Responses
- `400 Bad Request: Missing fields parameter` — forgot `fields=` param
- `400 Bad Request: Key not found: 'TrackId'` — invalid field name (use `MapId`, not `TrackId`)
- `404 Not Found` — wrong endpoint path

## Rate Limiting
- Minimum 0.5s between requests recommended
- API is public but abusive polling may get rate-limited

## Python Client Pattern
```python
import urllib.request, json, ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

url = 'https://trackmania.exchange/api/tracks?fields=MapId,Name,Authors,Style&pageSize=5'
req = urllib.request.Request(url, headers={"User-Agent": "TMMapGen/1.0", "Accept": "application/json"})
with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
    data = json.loads(resp.read().decode())
    for item in data.get("Results", []):
        print(f"[{item['MapId']}] {item['Name']} (style={item['Style']})")
```
