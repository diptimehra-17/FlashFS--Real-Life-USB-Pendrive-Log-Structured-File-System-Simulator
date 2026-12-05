# FlashFS LFS Lifecycle & Cleaning Flowchart

## 1. Append, Update, and Invalidation Lifecycle

In a Log-Structured File System (LFS), all modifications are structured as an append-only stream. The flowchart below illustrates how creates, updates, and deletions are routed through physical flash segments.

```mermaid
flowchart TD
    Start(["Incoming File Request"]) --> CheckType{"Operation Type?"}

    CheckType -->|"CREATE"| CheckExist{"File Exists?"}
    CheckExist -->|"Yes"| ErrExist["Raise ValueError: Duplicate File"]
    CheckExist -->|"No"| AllocSlot["Allocate Next Slot in Active Segment"]

    CheckType -->|"UPDATE"| CheckActive{"Active File in Index?"}
    CheckActive -->|"No"| ErrMissing["Raise KeyError: File Not Found"]
    CheckActive -->|"Yes"| AllocSlot

    CheckType -->|"DELETE"| CheckActiveDel{"Active File in Index?"}
    CheckActiveDel -->|"No"| ErrMissingDel["Raise KeyError"]
    CheckActiveDel -->|"Yes"| BuildTombstone["Create TOMBSTONE (RecordType.DELETE)"]
    BuildTombstone --> AllocSlot

    AllocSlot --> SegFull{"Is Active Segment Full?"}
    SegFull -->|"Yes"| CheckFree{"Any FREE Segments Available?"}
    CheckFree -->|"Yes"| AdvanceHead["Advance Active Head to Next FREE Segment"]
    AdvanceHead --> PlaceRecord["Write Record to Slot 0"]

    CheckFree -->|"No"| TriggerCleaner["Trigger Segment Cleaner (GC Pass)"]
    TriggerCleaner --> CleanSuccess{"Reclaimed a FREE Segment?"}
    CleanSuccess -->|"No"| ErrFull["Raise MemoryError: Disk Full"]
    CleanSuccess -->|"Yes"| AdvanceHead

    SegFull -->|"No"| PlaceRecord["Write Record to Slot in Current Active Head"]

    PlaceRecord --> RecordTypeAction{"Was this an UPDATE or DELETE?"}
    RecordTypeAction -->|"UPDATE"| InvalOld["Mark Previous Version OBSOLETE in Old Slot"]
    InvalOld --> UpdateIndex["Update Latest-Version Index to (New Seg, New Slot)"]
    RecordTypeAction -->|"DELETE"| InvalCurr["Mark Prior Records OBSOLETE & Index Status = DELETED"]
    RecordTypeAction -->|"CREATE"| UpdateIndex

    UpdateIndex --> CommitDB["Commit Transaction to PostgreSQL Database"]
    InvalCurr --> CommitDB
    CommitDB --> Done(["Operation Completed Successfully"])
```

---

## 2. Segment Cleaning (Garbage Collection) Algorithm

```mermaid
flowchart TD
    GCStart(["Start Segment Cleaning Cycle"]) --> Candidates["Identify Candidate Sealed Segments (exclude Active Head & Free)"]
    Candidates --> CheckCandidates{"Any Candidates?"}
    CheckCandidates -->|"No"| NoVictims["Return Failure: No segments to clean"]
    
    CheckCandidates -->|"Yes"| CheckDead{"Any 100% Obsolete Segments?"}
    CheckDead -->|"Yes"| PickDead["Select Oldest 100% Dead Segment"]
    CheckDead -->|"No"| ApplyPolicy{"Victim Selection Policy?"}

    ApplyPolicy -->|"GREEDY"| PickGreedy["Select Segment with Minimum Live Data"]
    ApplyPolicy -->|"FIFO"| PickFIFO["Select Oldest Segment by Sequence"]
    ApplyPolicy -->|"COST_BENEFIT"| PickCB["Calculate Rosenblum Score: (1 - u)*age / (1 + u); Select Max"]

    PickDead --> Relocate
    PickGreedy --> Relocate
    PickFIFO --> Relocate
    PickCB --> Relocate

    Relocate["Scan Victim Slots for Authoritative Live Records"] --> HasLive{"Any Live Records?"}
    HasLive -->|"No (100% Obsolete)"| EraseVictim["Erase Victim Block & Increment Erase Counter"]

    HasLive -->|"Yes"| CopyLoop["For Each Surviving Live Record:"]
    CopyLoop --> AppendCopy["Append CLEAN_COPY Record to Active Log Head"]
    AppendCopy --> RemapIndex["Remap Latest-Version Index to New (Seg, Slot)"]
    RemapIndex --> MarkVictimDead["Mark Record in Victim OBSOLETE (Relocated)"]
    MarkVictimDead --> CopyLoop

    CopyLoop --> EraseVictim
    EraseVictim --> SetFree["Set Segment State = FREE"]
    SetFree --> RecordEvent["Record CleaningEvent Audit in Database"]
    RecordEvent --> GCDone(["Cleaning Cycle Completed"])
```
