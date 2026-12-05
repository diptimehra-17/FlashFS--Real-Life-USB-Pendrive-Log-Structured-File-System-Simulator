# FlashFS Project Synopsis

## Title
**FlashFS: An Advanced Log-Structured File System Simulator for Flash Storage**

## Objective
To design, simulate, and analyze an educational, full-stack Log-Structured File System (LFS) tailored for flash memory characteristics, demonstrating out-of-place append logging, segment cleaning algorithms, deterministic workload benchmarking, crash-recovery consistency, and enterprise relational database persistence.

## Key Features
1. **Append-Only Flash Log:** Sequential slot allocations, metadata accounting, and out-of-place version updates.
2. **Latest-Version Indexing:** Fast mapping of logical file paths to physical flash segment and slot coordinates.
3. **Multi-Policy Segment Cleaning:** Implementation and empirical evaluation of Greedy, FIFO, and Rosenblum-Ousterhout Cost-Benefit garbage collection policies.
4. **Deterministic Workload Generator:** Seeded synthetic workload generator modeling real-world profiles (Software Development, Database Updates, Downloads/Temp, Mixed Files) with 80/20 hot-cold access skew.
5. **Crash-Recovery Subsystem:** Checkpoint snapshots with roll-forward log replay and torn write corruption detection.
6. **Dual Database Architecture:** PostgreSQL 14+ persistence using Psycopg 3 with automatic SQLite fallback, normalized schema, indexes, multi-table transactions, and SQL views.
7. **Interactive Dark-Themed UI:** Real-time Chart.js telemetry, interactive segment visualizer with slot-level tooltips, auto-play stepping, and file version restoration.

## Technologies Used
- **Backend:** Python 3.13, Flask 3.1, Psycopg 3
- **Main Database:** PostgreSQL (with SQLite zero-config fallback)
- **Frontend:** HTML5, CSS3, JavaScript (ES6+), Chart.js
- **Testing:** pytest (28 automated test cases, 100% passing)
- **Platform:** Windows 11 / Visual Studio Code
