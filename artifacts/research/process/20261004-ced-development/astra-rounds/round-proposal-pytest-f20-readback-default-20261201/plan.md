# F20 native readback of defaulted scope

## Planner

gpt-6.2-astra

## Problem

Private audit line 56 requires a physical execution_scope key. First adapter invocation returned; audit exited 1 before first snapshot or second invocation. Prior focused GREEN covers 50 tests.

## Evidence

All 3 persisted drafts explicitly select LEGACY_PIPELINE and omit execution_scope. Adapter _draft constructs a sparse dict; its execution-evidence reader defaults a missing scope to VISUAL_PLANNING, consistent with ExperimentDraft model default. All three source receipts explicitly record VISUAL_PLANNING. The exception concerns evidence interpretation.

## Prerequisites

Rehash every input below, verify isolated source and interpreter imports resolve to /tmp/bigsmall-f20-source-Yaorbf/src, use private host .venv, offline same software environment as prior focused GREEN, MOCK only, no paid endpoint, real controller or hardware writes. Reserve fresh private output and preserve every attempt-01 byte.

## Scope

Version private reader to native-readback-02.py and use new native-readback-02 output/stdout/exit. Only observer, private output and derived process report are in scope; no product or schema edits.

## Implementation and verification

1. Keep spec["input_mode"] explicit. Read effective scope via spec.get("execution_scope","VISUAL_PLANNING"), recording key presence and raw value per job. Reject an explicit null, invalid or divergent scope. Compare effective scope with explicit evidence["execution_scope"] and match job and run identities. Preserve all original independent assertions.

2. Validate frozen first-invocation source using an immutable URI, recompute receipt payload and database digest, and independently hash every referenced artifact. Report this as retrospective partial evidence; fresh adapter return assertions require fresh invocations.

3. Run the versioned reader through the pinned host Python, with isolated src first on PYTHONPATH, exact original context and same live_output + run_id twice. Before invoking adapter again, copy and audit the entire first source tree. Snapshot the second similarly. Resolve sqlite_evidence.relative_path relative to live_output; historical paths relative to database.parent/artifacts; snapshot DB relative to receipt.parent. Check paths remain inside their respective roots.

4. For each invocation require integrity_check=ok, no WAL/SHM, exactly 3 unique job IDs matching branches, all SUCCEEDED, 4 attempts and 4 released leases. Compare SELECT COUNT(*) for every receipt-listed table against that invocation’s own receipt, allowing event totals to vary. Main and competitor have one successful attempt each; recovery has attempt 1 INTERRUPTED and 2 SUCCEEDED. Compare attempts.jsonl with SQL per job. Preserve expiry, required transitions, single winning invocation, statuses, evidence flags and metric quarantine assertions.

5. All three branches have 23 historical artifact hash/path entries each on frozen input (69 verified files). Check exact key-set equality against the frozen per-branch inventory, rehash all files, compare published evidence attempt versus last SQL attempt (1,2,1). Historical paths are available while confirmed paths are empty and publication state NOT_APPLICABLE in this mode. Keep source file and canonical inner SHA checks, real-controller false, hardware-motion false, empty hardware writes and thesis authority false.

6. Compare snapshots after second call: both readable, source receipts and SQLite match captured hashes, SQLite hashes differ, 3+3 job IDs disjoint. Retain raw stdout/exit, argv, source hash, snapshots and derived per-invocation counts. Recheck frozen inputs. Any new evidence disagreement or scope expansion stops dependent work and requires a new Astra plan.

## Acceptance

Audit exit 0 with both complete snapshots and independent readback. This establishes only software-native MOCK recovery on local SQLite. Full-module pytest, hardware execution, and formal research acceptance are separate.

The machine-readable plan pins all 87 inputs, including the original reader, traceback, exit status, source receipt, SQLite and all branch artifacts, by SHA256.
