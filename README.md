# FlashFS: Real-Life USB Pendrive & Log-Structured File System Simulator 


FlashFS is a web-based project that simulates the working of a Log-Structured File System (LFS) with a real-life application inspired by USB pendrives and flash-based storage devices. The main purpose of this project is to demonstrate how data is stored, updated, and managed efficiently in storage systems using the concepts of Operating Systems.

Unlike traditional file systems that may overwrite existing data directly, a Log-Structured File System follows an append-only approach. Whenever a file is created or updated, the new version of the data is written to a new location instead of overwriting the previous version. As a result, older versions become obsolete and occupy storage space until they are removed through a process called Garbage Collection.

The FlashFS simulator allows users to generate different workloads and observe how the file system handles multiple read, write, update, and delete operations. It divides storage into segments and tracks valid and obsolete records. When storage space becomes limited, the Garbage Collection mechanism identifies segments containing obsolete data, copies the valid records, and reclaims unused space.

The project implements and compares different Garbage Collection strategies, including Greedy, FIFO (First In First Out), Cost-Benefit, and Random Seed approaches. These strategies help analyze how different cleaning techniques affect storage utilization and overall system performance.

An interactive web dashboard provides visual representations of important performance metrics, including logical writes, estimated physical writes, valid records copied, obsolete records, and erase-count estimates. Users can compare different strategies and workloads to understand their impact on storage efficiency.

**Technology Stack:**
- Frontend: HTML, CSS, JavaScript, and Chart.js.
- Backend: Python Flask.
- Database: SQLite.

**Key Features:**
- Simulation of log-structured file system operations.
- Append-only data writing mechanism.
- Segment management and obsolete record tracking.
- Multiple Garbage Collection strategies.
- Workload generation and performance comparison.
- Interactive dashboard with graphical analysis.

**Objective:** The primary objective of FlashFS is to provide practical knowledge of file system management, garbage collection, storage optimization, and write operations. It helps students understand how operating system concepts are applied in modern flash-based storage systems through an interactive and easy-to-understand simulation.#

This directory contains data from the pytest's cache plugin,
which provides the `--lf` and `--ff` options, as well as the `cache` fixture.

**Do not** commit this to version control.

See [the docs](https://docs.pytest.org/en/stable/how-to/cache.html) for more information.
