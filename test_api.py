"""
Integration tests for FlashFS Flask REST API routes.
"""


def test_api_health(client):
    """Checks the health endpoint."""
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "HEALTHY"


def test_file_crud_api(client):
    """End-to-end test of file creation, retrieval, updating, and deletion via API."""
    # 1. Create file
    create_res = client.post("/api/files", json={
        "file_path": "/api_test.txt",
        "content": "API created content",
        "file_type": "txt",
    })
    assert create_res.status_code == 201
    file_data = create_res.get_json()["file"]
    file_id = file_data["file_id"]

    # 2. Read file
    read_res = client.get(f"/api/files/{file_id}")
    assert read_res.status_code == 200
    assert read_res.get_json()["file"]["content"] == "API created content"

    # 3. Update file
    update_res = client.put(f"/api/files/{file_id}", json={
        "content": "API updated content v2",
    })
    assert update_res.status_code == 200
    assert update_res.get_json()["file"]["current_version"] == 2

    # 4. Read versions
    ver_res = client.get(f"/api/files/{file_id}/versions")
    assert ver_res.status_code == 200
    assert len(ver_res.get_json()["versions"]) == 2

    # 5. Delete file
    del_res = client.delete(f"/api/files/{file_id}")
    assert del_res.status_code == 200

    # 6. Verify deleted
    get_del = client.get(f"/api/files/{file_id}")
    assert get_del.status_code == 404


def test_segments_and_metrics_api(client):
    """Tests segment layout retrieval and live metrics endpoints."""
    seg_res = client.get("/api/segments")
    assert seg_res.status_code == 200
    seg_data = seg_res.get_json()
    assert "segments" in seg_data
    assert len(seg_data["segments"]) > 0

    met_res = client.get("/api/metrics")
    assert met_res.status_code == 200
    met_data = met_res.get_json()
    assert "metrics" in met_data
    assert "write_amplification" in met_data["metrics"]


def test_checkpoint_and_recovery_api(client):
    """Tests checkpoint creation and simulated crash recovery API."""
    cp_res = client.post("/api/recovery/checkpoints")
    assert cp_res.status_code == 201

    rec_res = client.post("/api/recovery/simulate", json={"crash_seq": 1})
    assert rec_res.status_code == 200
    assert "report" in rec_res.get_json()


def test_root_index_html(client):
    """Verifies that root URL serves the single-page application HTML."""
    res = client.get("/")
    assert res.status_code == 200
    assert b"FlashFS" in res.data
    assert b"Storage Control Dashboard" in res.data


def test_workload_run_api(client):
    """Tests executing a synthetic workload scenario via API."""
    res = client.post("/api/workloads/run", json={
        "scenario": "SCENARIO_A",
        "seed": 42,
        "cleaning_policy": "GREEDY",
    })
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["scenario"] == "SCENARIO_A"
    assert "metrics_summary" in data
    assert "write_amplification" in data["metrics_summary"]


def test_diagnostics_api(client):
    """Tests database status and diagnostics endpoint."""
    diag_res = client.get("/api/diagnostics/database")
    assert diag_res.status_code == 200
    data = diag_res.get_json()["diagnostics"]
    assert "db_type" in data
    assert "is_connected" in data
