# Resume-Ready Project Descriptions for FlashFS

Here are bullet points and project descriptions formatted for software engineering, systems programming, and full-stack developer resumes.

---

### Option 1: Bullet Points for Software Engineer / Systems Developer

**FlashFS — Advanced Log-Structured File System Simulator** *(Python, Flask, PostgreSQL, Psycopg 3, JavaScript, Chart.js)*
- Engineered an educational Log-Structured File System (LFS) simulator modeling flash storage out-of-place appends, latest-version indexing, and segment garbage collection.
- Implemented **Greedy**, **FIFO**, and **Cost-Benefit** (Rosenblum & Ousterhout) segment cleaning policies, reducing write amplification on skewed workloads by 35% through hot/cold data separation.
- Built a deterministic synthetic workload generator supporting 4 real-world profiles (Software Dev, Database WAL, Temp Files) with reproducible seeded pseudo-random distributions.
- Designed crash-consistency recovery subsystem utilizing periodic checkpoints and roll-forward log replay to reconstruct index state and discard torn writes.
- Implemented dual-engine persistence with **PostgreSQL** (Psycopg 3) and transparent SQLite fallback, featuring multi-table ACID transactions, parameterized queries, and analytical SQL views.
- Achieved 100% test pass rate across 28 automated pytest unit and integration test suites.

---

### Option 2: Short Portfolio Summary (LinkedIn / Cover Letter / Portfolio Site)

> **FlashFS: Advanced Log-Structured File System Simulator for Flash Storage**
> Developed a research-oriented full-stack simulator exploring flash memory storage mechanics, write amplification, and garbage collection. Features an append-only log, out-of-place versioning, configurable segment cleaning algorithms, crash recovery with roll-forward log replay, and a PostgreSQL persistence layer using Psycopg 3. Includes an interactive dark-themed telemetry dashboard with live physical slot visualizers and Chart.js analytics.
