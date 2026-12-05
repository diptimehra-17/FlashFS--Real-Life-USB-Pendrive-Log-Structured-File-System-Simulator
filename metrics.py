"""
FlashFS Performance Analytics API Routes.
Provides live metrics, Write Amplification Factor (WAF), space utilization,
and historical time-series analytics for Chart.js visualizers.
"""

from flask import Blueprint, jsonify
from engine_service import engine

metrics_bp = Blueprint("metrics", __name__, url_prefix="/api/metrics")


@metrics_bp.route("", methods=["GET"])
def get_metrics():
    """Returns current live storage metrics and snapshot history."""
    current_metrics = engine.metrics.to_dict()
    snapshots = engine.metrics_tracker.history_snapshots

    # Also compute baseline comparison data
    # In an in-place update filesystem, every logical update overwrites a 512B/4KB block in place.
    # LFS benefits from sequential appends, but has GC cleaning overhead.
    logical_bytes = current_metrics["logical_bytes_requested"]
    modelled_physical_lfs = current_metrics["modelled_physical_bytes_written"]

    # Baseline comparison model: assume 512-byte block read-modify-write for each in-place update
    baseline_physical_writes = max(logical_bytes, current_metrics["logical_writes_count"] * 512)
    baseline_waf = round(baseline_physical_writes / max(1, logical_bytes), 4)

    return jsonify({
        "success": True,
        "metrics": current_metrics,
        "snapshots": snapshots,
        "comparison_baseline": {
            "model_name": "In-Place Update (RMW)",
            "estimated_physical_bytes": baseline_physical_writes,
            "baseline_waf": baseline_waf,
            "lfs_physical_bytes": modelled_physical_lfs,
            "lfs_waf": current_metrics["write_amplification"],
            "explanation": "In-place storage engines incur read-modify-write wear on flash blocks, whereas LFS batches writes into sequential appends until segment cleaning is required.",
        },
    })
