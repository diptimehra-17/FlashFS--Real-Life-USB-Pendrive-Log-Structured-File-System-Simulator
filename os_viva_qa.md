# FlashFS: Operating Systems (OS) Viva Q&A

Comprehensive technical questions and answers focusing on storage systems, Log-Structured File Systems, and flash memory mechanics.

---

### Q1: What is a Log-Structured File System (LFS) and who invented it?
**Answer:**
LFS is a file system architecture conceived by Mendel Rosenblum and John Ousterhout (1991). Traditional file systems update disk blocks in place, causing random disk head movements or expensive Read-Modify-Write cycles. LFS treats the entire storage medium as a continuous, append-only circular log, buffering writes and writing them sequentially to disk in large segments.

---

### Q2: Why is LFS especially suited for Flash Memory (SSDs)?
**Answer:**
Flash memory (NAND flash) cannot overwrite an existing programmed cell in place. To change data in a flash page, the entire enclosing flash block (typically 128 to 512 pages) must first be erased. In-place updates trigger costly **Read-Modify-Write (RMW)** cycles, severe latency spikes, and premature flash cell wear. LFS converts all updates into sequential page appends, eliminating RMW cycles during active write streams.

---

### Q3: What is Segment Cleaning (Garbage Collection) and why is it necessary?
**Answer:**
Because LFS never overwrites data in place, updates and deletions leave old records (dead data) stranded in older segments. Eventually, storage capacity is exhausted. The **Segment Cleaner** reclaims space by:
1. Selecting candidate victim segments.
2. Reading surviving live records from the victim.
3. Appending them as cleaning copies to the current active log head.
4. Erasing the entire victim segment as a unit and returning it to the free segment pool.

---

### Q4: Explain the differences between Greedy, FIFO, and Cost-Benefit cleaning policies.
**Answer:**
- **Greedy:** Picks the segment with the absolute lowest live data utilization ($u$). It maximizes immediate free space reclaimed per relocated byte, but performs poorly on skewed workloads because it mixes hot data with cold data.
- **FIFO:** Reclaims the oldest segment based on creation order. Simple, but can waste significant I/O cleaning segments that still have high live utilization.
- **Cost-Benefit (Rosenblum & Ousterhout):** Uses the formula:
  $$\text{Score} = \frac{(1 - u) \times \text{age}}{1 + u}$$
  where $u$ is utilization and $\text{age}$ is time since last write. This favors cold segments with moderate utilization over young segments with low utilization, successfully separating cold data from hot data!

---

### Q5: What is Write Amplification Factor (WAF)?
**Answer:**
Write Amplification Factor is the ratio of total physical data written to storage divided by the logical user data requested:
$$\text{WAF} = \frac{\text{Physical Bytes Written}}{\text{Logical Bytes Requested}}$$
In LFS, cleaning relocations and record metadata overhead increase physical bytes written. When disk capacity exceeds 85-90% utilization, WAF climbs rapidly because cleaning must copy more surviving records to free up each segment.

---

### Q6: How does LFS handle file deletion without overwriting?
**Answer:**
LFS appends a **Tombstone** record (`RecordType.DELETE`) to the log head. The authoritative latest-version index is updated to mark the file as `DELETED`. The physical storage occupied by the file's historical versions and the tombstone itself remains on disk as obsolete space until reclaimed by the segment cleaner.

---

### Q7: How does FlashFS guarantee crash recovery?
**Answer:**
FlashFS combines periodic **Checkpoints** with roll-forward log replay. At boot after a crash:
1. It locates the latest valid checkpoint.
2. It initializes the file index from that checkpoint snapshot.
3. It scans forward through append-only log records up to the crash point.
4. It verifies SHA-256 checksums, discarding torn (corrupted or partially written) records.
5. It replays committed records to reconstruct the full, consistent latest-version index.
