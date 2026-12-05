# FlashFS Future Enhancement Ideas

Here are prospective architectural enhancements and research directions for the FlashFS simulator:

---

## 1. Multi-Level Cell (MLC/TLC/QLC) Voltage State Simulation
- **Concept:** Model flash storage voltage threshold distributions and bit error rates (BER).
- **Benefit:** Demonstrate how repeated erase cycles degrade floating gate oxide layers, triggering Error Correcting Code (ECC) engine invocations and read-retry algorithms.

---

## 2. Flash Translation Layer (FTL) Hybrid Mapping Simulator
- **Concept:** Implement a sub-filesystem FTL simulator modeling page-level, block-level, and hybrid (FAST / BAST) log block mapping schemes.
- **Benefit:** Allows students to observe how LFS host-level sequential writes interact with internal SSD controller firmware garbage collection.

---

## 3. ZNS (Zoned Namespaces) & FDP (Flexible Data Placement) NVMe Interface
- **Concept:** Integrate Zoned Namespace NVMe command sets where write heads must conform strictly to zone append semantics (`NVMe Zone Append`).
- **Benefit:** Directly connects classical LFS theory with the latest enterprise cloud storage standards (Linux `zonefs` and Western Digital ZNS SSDs).

---

## 4. Multi-Tenant Workload Contention & QOS Throttling
- **Concept:** Simulate concurrent tenant threads competing for segment allocation and background cleaner bandwidth.
- **Benefit:** Illustrates tail latency spikes during heavy garbage collection and demonstrates token-bucket rate limiting for background GC tasks.

---

## 5. Distributed LFS (Ceph / Log-Structured Object Stores)
- **Concept:** Extend FlashFS to a multi-node cluster with replicated append logs and distributed checkpoint coordinators (Raft / Paxos).
- **Benefit:** Demonstrates how log-structured principles scale across distributed storage fabrics.
