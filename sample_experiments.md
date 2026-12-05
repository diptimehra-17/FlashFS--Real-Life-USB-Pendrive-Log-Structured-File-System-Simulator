# Sample Workload Configurations & Experiment Results

## 1. Predefined Scenarios Analysis

FlashFS comes preloaded with four distinct workload scenarios designed to highlight how access patterns influence Log-Structured File System behavior.

---

### Scenario A: Mixed Files Workload
- **Description:** General personal computer storage pattern with balanced creates, updates, and reads across documents (`.txt`, `.md`, `.json`), source files (`.py`, `.js`), and media (`.dat`).
- **Configuration:**
  - Initial files: 6
  - Total operations: 40
  - Payload range: 64 to 384 bytes
  - Mix: 30% Create, 45% Update, 15% Read, 10% Delete
  - Hot/Cold access skew: Uniform
- **Typical Empirical Observations:**
  - Moderate write amplification ($1.25\times$ to $1.55\times$).
  - Cleaners reclaim dead versions smoothly without bursty relocations.

---

### Scenario B: Software Development Workload
- **Description:** Simulates an active IDE environment: frequent modifications to a small set of source code files, bursty compiler temporary build artifacts, and append-heavy debug logs.
- **Configuration:**
  - Initial files: 8
  - Total operations: 50
  - Payload range: 128 to 512 bytes
  - Mix: 20% Create, 60% Update, 10% Read, 10% Delete
  - Hot/Cold access skew: **80/20 Rule enabled** (80% of updates hit 20% of files)
- **Typical Empirical Observations:**
  - High dead record density in segments containing hot files.
  - Cost-Benefit policy achieves higher efficiency than FIFO by identifying cold segments with high obsolete ratios.

---

### Scenario C: Database Updates Workload
- **Description:** Simulates a database write-ahead log (WAL) and B-tree page modifications. Small rapid updates targeting high-contention pages, minimal deletions.
- **Configuration:**
  - Total operations: 60
  - Payload range: 64 to 256 bytes
  - Mix: 10% Create, 75% Update, 10% Read, 5% Delete
  - Hot/Cold access skew: **80/20 Skewed**
- **Typical Empirical Observations:**
  - High obsolete record count.
  - Demonstrates why in-place RMW flash writes cause extreme wear, whereas LFS batches updates sequentially into log heads.

---

### Scenario D: Downloads & Temporary Files Workload
- **Description:** Large file creations followed by rapid temporary file deletions. Heavy churn creates significant garbage collection pressure.
- **Configuration:**
  - Total operations: 45
  - Payload range: 256 to 512 bytes
  - Mix: 40% Create, 20% Update, 10% Read, 30% Delete
  - Hot/Cold access skew: Uniform
- **Typical Empirical Observations:**
  - Many segments reach 100% obsolete status (only tombstones and deleted files).
  - Greedy policy achieves zero-copy reclaims, reclaiming entire segments with 0 relocated bytes!

---

## 2. Policy Comparison Matrix (Greedy vs FIFO vs Cost-Benefit)

| Benchmark Metric | Greedy Policy | FIFO Policy | Cost-Benefit Policy |
| :--- | :--- | :--- | :--- |
| **Selection Criterion** | Min valid bytes ($\min u$) | Oldest allocation sequence | Max $\frac{(1-u) \cdot \text{age}}{1+u}$ |
| **Short-Term Free Space Gain** | **Highest** | Moderate | Balanced |
| **Hot/Cold Data Separation** | Poor (mixes hot/cold surviving data) | Very Poor | **Best** (cold data isolated) |
| **Cleaning Loops Resistance** | Moderate | High | **Highest** |
| **Overall WAF on Skewed Loads** | $1.4\times - 1.8\times$ | $2.1\times - 2.8\times$ | **$1.2\times - 1.5\times$** |
