# FlashFS System Architecture

## 1. Architectural Overview

FlashFS is structured into four distinct, loosely coupled layers:

1. **Presentation Layer (Frontend Single Page Application):**
   - Built with modern vanilla HTML5, CSS3, JavaScript, and Chart.js.
   - Communicates with the backend exclusively via asynchronous JSON REST APIs.
   - Provides live telemetry, interactive slot grid inspection, visual GC step controls, and analytical comparisons.

2. **Application / API Routing Layer (Flask Blueprints):**
   - Implements RESTful endpoints conforming to standard HTTP semantics (`GET`, `POST`, `PUT`, `DELETE`).
   - Modularized into blueprints: `files`, `segments`, `logs`, `workloads`, `metrics`, `recovery`, `diagnostics`.
   - Handles input validation, status codes (`200 OK`, `201 Created`, `400 Bad Request`, `404 Not Found`, `507 Insufficient Storage`), and consistent JSON schemas.

3. **Simulation Core Engine Layer (Pure Python Engine):**
   - Completely independent from web routes and database drivers.
   - Maintains authoritative append sequence (`seq_num`), monotonic version counters, and the latest-version memory index.
   - Coordinates segment allocation, out-of-place updates, tombstones, and cleaner policies (Greedy, FIFO, Cost-Benefit).

4. **Persistence Layer (Repository DAO Pattern):**
   - Encapsulates database queries using parameterized SQL.
   - Primary database: **PostgreSQL 14+** accessed via **Psycopg 3**.
   - Zero-config fallback: **SQLite** when PostgreSQL is offline or for rapid local test runs.

---

## 2. High-Level Component Interactions

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Frontend as Frontend SPA (app.js)
    participant Flask as Flask REST API (routes/)
    participant Engine as LFS Simulation Engine
    participant SegMgr as Segment Manager
    participant Cleaner as Segment Cleaner
    participant DB as Database (PostgreSQL / SQLite)

    User->>Frontend: Click "Update File" (new content)
    Frontend->>Flask: PUT /api/files/:id { content }
    Flask->>Engine: update_file(file_id, new_content)
    Engine->>SegMgr: allocate_record(LogRecord: UPDATE)
    alt Active Segment Full
        SegMgr-->>Cleaner: Check free segments; if none, clean()
        Cleaner->>SegMgr: Relocate live records & erase victim
    end
    SegMgr-->>Engine: Placed at (Seg X, Slot Y)
    Engine->>Engine: Update latest-version index & mark old record OBSOLETE
    Engine-->>Flask: Updated File Descriptor
    Flask->>DB: Persist LogRecord, Version, & Segment update
    Flask-->>Frontend: 200 OK { file, message }
    Frontend-->>User: Update slot grid & increment version badge
```

---

## 3. Storage Accounting Model

Unlike traditional in-place file systems (ext4, NTFS) where an update overwrites an existing sector, LFS batches writes into sequential appends.

### Write Amplification Factor (WAF) Definition

$$\text{WAF} = \frac{\text{Modelled Physical Bytes Written}}{\text{Logical Bytes Requested}}$$

Where:
- $\text{Modelled Physical Bytes Written} = \text{Log Append Bytes} + \text{Cleaning Copy Bytes}$
- $\text{Log Append Bytes} = \sum (\text{User Payload Bytes} + \text{Record Metadata Overhead [64 B]})$
- $\text{Cleaning Copy Bytes} = \sum (\text{Relocated Live Record Bytes})$

### In-Place Baseline Comparison Model
In an in-place storage engine on flash storage, modifying a byte inside a 512-byte block requires a **Read-Modify-Write (RMW)** cycle:
$$\text{Baseline Physical Bytes} = \max(\text{Logical Bytes}, \text{Logical Writes} \times 512)$$
LFS significantly outperforms in-place updates during write-heavy bursts, while garbage collection (cleaning) introduces physical overhead as storage fills to near capacity.
