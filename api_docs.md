# FlashFS REST API Documentation

All endpoints return JSON responses with standard HTTP status codes.

---

## 1. Health & Diagnostics

### `GET /api/health`
Returns system status and engine version.

**Response:**
```json
{
  "status": "HEALTHY",
  "system": "FlashFS Simulator",
  "version": "2.0.0",
  "author": "FlashFS Research Team"
}
```

### `GET /api/diagnostics/database`
Returns PostgreSQL connection status, table record counts, latency, and integrity.

---

## 2. File Operations

### `GET /api/files`
Lists all active (non-deleted) files.

**Query Parameters:**
- `search` *(optional)*: Substring search against file paths.

### `POST /api/files`
Creates and appends a new file to the active log head.

**Request Body:**
```json
{
  "file_path": "/docs/readme.txt",
  "content": "FlashFS documentation content...",
  "file_type": "txt"
}
```

### `GET /api/files/<file_id>`
Reads the latest valid content and metadata of a file.

### `PUT /api/files/<file_id>`
Appends an out-of-place UPDATE record and marks the prior version obsolete.

**Request Body:**
```json
{
  "content": "New updated file content..."
}
```

### `DELETE /api/files/<file_id>`
Appends a TOMBSTONE (`DELETE`) record. File disappears from active list.

### `GET /api/files/<file_id>/versions`
Retrieves all historical version records for a file.

### `POST /api/files/<file_id>/restore`
Restores an earlier version by appending a new UPDATE record containing that historical content.

**Request Body:**
```json
{
  "version": 1
}
```

---

## 3. Segment & Cleaner Management

### `GET /api/segments`
Retrieves all flash segments, slot allocations, utilization %, and erase wear counts.

### `POST /api/segments/clean`
Executes a garbage collection / segment cleaning pass.

**Request Body:**
```json
{
  "policy": "GREEDY",       // "GREEDY", "FIFO", or "COST_BENEFIT"
  "victim_id": 2           // Optional: specify manual victim segment ID
}
```

### `POST /api/segments/format`
Resets the simulated flash disk.

**Request Body:**
```json
{
  "segment_count": 8,
  "slots_per_segment": 8
}
```

---

## 4. Log Explorer

### `GET /api/log-records`
Returns paginated, searchable append-only records.

**Query Parameters:**
- `page`: Page index (default: 1)
- `page_size`: Records per page (default: 20)
- `filename`: Filter by filename substring
- `segment`: Filter by segment ID
- `type`: Filter by record type (`CREATE`, `UPDATE`, `DELETE`, `CLEAN_COPY`, `CHECKPOINT`)
- `validity`: Filter by validity (`VALID`, `OBSOLETE`)

---

## 5. Workload Lab

### `POST /api/workloads/run`
Executes a deterministic synthetic storage workload.

**Request Body:**
```json
{
  "scenario": "SCENARIO_A",   // "SCENARIO_A", "SCENARIO_B", "SCENARIO_C", "SCENARIO_D", "CUSTOM"
  "seed": 42,
  "cleaning_policy": "GREEDY"
}
```

### `GET /api/workloads/runs`
Returns historical workload runs saved in PostgreSQL.

---

## 6. Recovery Lab

### `POST /api/recovery/checkpoints`
Takes a consistent snapshot of the index and append sequence.

### `GET /api/recovery/checkpoints`
Lists all saved checkpoints.

### `POST /api/recovery/simulate`
Simulates sudden power loss at a crash point, rolls log forward from latest checkpoint, validates checksums, and restores the active file index.

**Request Body:**
```json
{
  "crash_seq": 25,
  "simulate_torn_write": true
}
```
