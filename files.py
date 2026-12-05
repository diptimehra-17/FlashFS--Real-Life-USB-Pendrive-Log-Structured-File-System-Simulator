"""
FlashFS Files API Routes.
Provides endpoints for creating, reading, updating, deleting, and version-restoring files.
"""

from flask import Blueprint, request, jsonify
from engine_service import engine
from database.repositories import FileRepository, LogRecordRepository, SegmentRepository

files_bp = Blueprint("files", __name__, url_prefix="/api/files")


@files_bp.route("", methods=["GET"])
def list_files():
    """Lists active files, with optional search query."""
    q = request.args.get("search", "")
    files = engine.list_active_files(search_query=q)
    return jsonify({
        "success": True,
        "count": len(files),
        "files": files,
    })


@files_bp.route("", methods=["POST"])
def create_file():
    """Creates a new file in the LFS log."""
    data = request.get_json(silent=True) or {}
    file_path = data.get("file_path", "").strip()
    content = data.get("content", "")
    file_type = data.get("file_type", "txt")

    if not file_path:
        return jsonify({"success": False, "error": "file_path is required."}), 400

    try:
        entry = engine.create_file(file_path=file_path, content=content, file_type=file_type)

        # Synchronize with DB
        FileRepository.save_file(entry)
        latest_rec = engine.log_history[-1]
        LogRecordRepository.save_record(latest_rec)
        SegmentRepository.sync_segment(engine.segment_manager.segments[latest_rec.segment_id])
        FileRepository.add_version(engine.file_versions_history[entry["file_id"]][-1], entry["file_id"])

        return jsonify({
            "success": True,
            "message": f"File '{file_path}' created successfully at Seg {entry['segment_id']} Slot {entry['slot_num']}.",
            "file": entry,
        }), 201
    except ValueError as ve:
        return jsonify({"success": False, "error": str(ve)}), 400
    except MemoryError as me:
        return jsonify({"success": False, "error": str(me)}), 507
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@files_bp.route("/<file_id>", methods=["GET"])
def read_file(file_id: str):
    """Reads latest content and metadata of a file."""
    try:
        data = engine.read_file(file_id)
        return jsonify({"success": True, "file": data})
    except KeyError as ke:
        return jsonify({"success": False, "error": str(ke)}), 404
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@files_bp.route("/<file_id>", methods=["PUT"])
def update_file(file_id: str):
    """Appends an update record to the log."""
    data = request.get_json(silent=True) or {}
    new_content = data.get("content", "")

    try:
        updated_entry = engine.update_file(file_id, new_content)

        # Synchronize with DB
        FileRepository.save_file(updated_entry)
        latest_rec = engine.log_history[-1]
        LogRecordRepository.save_record(latest_rec)
        SegmentRepository.sync_segment(engine.segment_manager.segments[latest_rec.segment_id])
        FileRepository.add_version(engine.file_versions_history[file_id][-1], file_id)

        return jsonify({
            "success": True,
            "message": f"File updated to version {updated_entry['current_version']} at Seg {updated_entry['segment_id']} Slot {updated_entry['slot_num']}.",
            "file": updated_entry,
        })
    except KeyError as ke:
        return jsonify({"success": False, "error": str(ke)}), 404
    except MemoryError as me:
        return jsonify({"success": False, "error": str(me)}), 507
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@files_bp.route("/<file_id>", methods=["DELETE"])
def delete_file(file_id: str):
    """Appends a tombstone record marking the file deleted."""
    try:
        res = engine.delete_file(file_id)

        # Synchronize with DB
        FileRepository.mark_deleted(file_id, timestamp=engine.log_history[-1].timestamp)
        latest_rec = engine.log_history[-1]
        LogRecordRepository.save_record(latest_rec)
        SegmentRepository.sync_segment(engine.segment_manager.segments[latest_rec.segment_id])

        return jsonify({
            "success": True,
            "message": f"File '{res['file_path']}' marked deleted with tombstone at seq {res['tombstone_seq']}.",
            "result": res,
        })
    except KeyError as ke:
        return jsonify({"success": False, "error": str(ke)}), 404
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@files_bp.route("/<file_id>/versions", methods=["GET"])
def get_versions(file_id: str):
    """Retrieves complete version history for a file."""
    versions = engine.get_file_versions(file_id)
    return jsonify({
        "success": True,
        "file_id": file_id,
        "versions": versions,
    })


@files_bp.route("/<file_id>/restore", methods=["POST"])
def restore_version(file_id: str):
    """Restores an earlier file version by appending a new record."""
    data = request.get_json(silent=True) or {}
    target_version = data.get("version")

    if target_version is None:
        return jsonify({"success": False, "error": "version parameter is required."}), 400

    try:
        restored = engine.restore_version(file_id, int(target_version))

        # Synchronize with DB
        FileRepository.save_file(restored)
        latest_rec = engine.log_history[-1]
        LogRecordRepository.save_record(latest_rec)
        SegmentRepository.sync_segment(engine.segment_manager.segments[latest_rec.segment_id])
        FileRepository.add_version(engine.file_versions_history[file_id][-1], file_id)

        return jsonify({
            "success": True,
            "message": f"Restored version {target_version} as new version {restored['current_version']} at Seg {restored['segment_id']} Slot {restored['slot_num']}.",
            "file": restored,
        })
    except (KeyError, ValueError) as err:
        return jsonify({"success": False, "error": str(err)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
