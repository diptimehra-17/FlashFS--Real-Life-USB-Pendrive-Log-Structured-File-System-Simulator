"""
FlashFS Workload Lab API Routes.
Executes reproducible synthetic storage workloads, saves run history,
and provides comparative benchmark data.
"""

from datetime import datetime, timezone
import uuid
from flask import Blueprint, request, jsonify

from engine_service import engine
from simulation.workloads import WorkloadGenerator, WorkloadScenario, WorkloadConfig, OperationType
from simulation.cleaner import CleaningPolicy
from database.repositories import (
    WorkloadRunRepository,
    FileRepository,
    LogRecordRepository,
    SegmentRepository,
)

workloads_bp = Blueprint("workloads", __name__, url_prefix="/api/workloads")


@workloads_bp.route("/run", methods=["POST"])
def run_workload():
    """
    Executes a deterministic synthetic storage workload.
    Applies operations step-by-step, recording snapshots and persisting to DB.
    """
    data = request.get_json(silent=True) or {}
    scenario_str = data.get("scenario", "SCENARIO_A").upper()
    seed = int(data.get("seed", 42))
    cleaning_policy_str = data.get("cleaning_policy", "GREEDY").upper()

    try:
        scenario = WorkloadScenario(scenario_str)
    except ValueError:
        return jsonify({"success": False, "error": f"Invalid scenario '{scenario_str}'."}), 400

    try:
        policy = CleaningPolicy(cleaning_policy_str)
    except ValueError:
        return jsonify({"success": False, "error": f"Invalid cleaning policy '{cleaning_policy_str}'."}), 400

    # Build config
    if scenario == WorkloadScenario.CUSTOM:
        cfg = WorkloadConfig(
            scenario=WorkloadScenario.CUSTOM,
            total_ops=int(data.get("total_ops", 50)),
            initial_files=int(data.get("initial_files", 5)),
            min_file_size=int(data.get("min_file_size", 64)),
            max_file_size=int(data.get("max_file_size", 512)),
            create_ratio=float(data.get("create_ratio", 0.25)),
            update_ratio=float(data.get("update_ratio", 0.50)),
            read_ratio=float(data.get("read_ratio", 0.15)),
            delete_ratio=float(data.get("delete_ratio", 0.10)),
            skew_hot_cold=bool(data.get("skew_hot_cold", True)),
            random_seed=seed,
            cleaning_policy=policy.value,
        )
    else:
        cfg = WorkloadConfig.for_scenario(scenario, seed=seed)
        cfg.cleaning_policy = policy.value

    run_id = f"run_{uuid.uuid4().hex[:8]}"
    start_time = datetime.now(timezone.utc).isoformat()

    generator = WorkloadGenerator(cfg)
    ops = generator.generate_operations()

    executed_count = 0
    errors = []
    run_status = "COMPLETED"

    # Step through operations
    for op in ops:
        try:
            if op.op_type == OperationType.CREATE:
                engine.create_file(file_path=op.file_path, content=op.content, file_type=op.file_type)
            elif op.op_type == OperationType.UPDATE:
                engine.update_file(file_id_or_path=op.file_path, new_content=op.content)
            elif op.op_type == OperationType.READ:
                try:
                    engine.read_file(op.file_path)
                except Exception:
                    pass
            elif op.op_type == OperationType.DELETE:
                try:
                    engine.delete_file(op.file_path)
                except Exception:
                    pass

            executed_count += 1

            # Periodically take time-series metric snapshot for charts
            if executed_count % max(1, len(ops) // 10) == 0 or executed_count == len(ops):
                engine.metrics_tracker.take_snapshot(label=f"Op {executed_count}")

        except MemoryError as me:
            errors.append(f"Disk full at op {executed_count}: {str(me)}")
            run_status = "FAILED"
            break
        except Exception as ex:
            errors.append(f"Error at op {executed_count}: {str(ex)}")

    end_time = datetime.now(timezone.utc).isoformat()
    metrics_summary = engine.metrics.to_dict()

    # Synchronize segments with DB
    for s in engine.segment_manager.segments:
        SegmentRepository.sync_segment(s)

    # Persist run to DB
    WorkloadRunRepository.record_run(
        run_id=run_id,
        scenario=cfg.scenario.value,
        cleaning_policy=policy.value,
        random_seed=seed,
        operation_count=executed_count,
        config=cfg.to_dict(),
        start_time=start_time,
        end_time=end_time,
        status=run_status,
        metrics_summary=metrics_summary,
    )

    return jsonify({
        "success": run_status == "COMPLETED",
        "run_id": run_id,
        "scenario": cfg.scenario.value,
        "cleaning_policy": policy.value,
        "seed": seed,
        "operations_requested": len(ops),
        "operations_executed": executed_count,
        "errors": errors,
        "metrics_summary": metrics_summary,
        "snapshots": engine.metrics_tracker.history_snapshots[-15:],
    })


@workloads_bp.route("/runs", methods=["GET"])
def list_runs():
    """Lists completed and historical workload experiment runs."""
    limit = int(request.args.get("limit", 20))
    runs = WorkloadRunRepository.list_runs(limit=limit)
    return jsonify({
        "success": True,
        "count": len(runs),
        "runs": runs,
    })
