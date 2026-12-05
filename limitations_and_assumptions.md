# Known Limitations & Model Assumptions

## 1. Simulation Scope vs Physical SSD Hardware

FlashFS is an educational simulator designed to elucidate file system level algorithms (specifically Log-Structured File Systems). Users and researchers must understand the clear distinction between filesystem-level simulation and raw hardware solid-state drives:

1. **Flash Translation Layer (FTL) Abstraction:**
   - In modern physical SSDs, an embedded micro-controller executes proprietary FTL firmware that performs internal block address mapping, hardware wear-leveling across NAND dies, read disturb mitigation, and bad block retirement.
   - FlashFS operates at the host file system level. Its segment cleaning and erase counters model logical filesystem allocation units rather than raw NAND hardware gate wear.

2. **Timing & Latency Model:**
   - FlashFS does not simulate physical electron tunneling delays, bus serialization latencies, or queue depths (NVMe/PCIe channels). Operation latencies recorded in benchmarks represent wall-clock Python and database execution time.

3. **In-Memory Volatility during Active Writes:**
   - In an enterprise OS kernel, directory inodes and index maps are backed by non-volatile memory or battery-backed write buffers. In FlashFS, crash consistency is demonstrated through explicit checkpointing and log replay.

4. **Segment Size Discretization:**
   - Physical flash erase blocks typically range from 2 MB to 16 MB with 4 KB to 16 KB pages. For educational visualization readability, FlashFS defaults to smaller configurable segments (e.g., 8 slots of 512 bytes each), making slot transitions easily inspectable on laptop screens.
