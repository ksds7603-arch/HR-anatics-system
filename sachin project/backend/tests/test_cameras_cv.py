import cv2
import numpy as np
from tests.conftest import auth_headers, register_company


def test_camera_registration_cv_frame_and_unified_engine(client):
    comp = register_company(client, "Cam Works", "admin@cam.test")
    hdr = auth_headers(comp["access_token"])

    emp = client.post("/api/employees", json={"employee_code": "EMP020", "full_name": "Plant Operator"}, headers=hdr).json()
    emp_id = emp["id"]

    # Register camera with encrypted stream credentials
    cam_resp = client.post(
        "/api/cameras",
        json={
            "name": "Line 1 Cam",
            "work_zone": "Assembly Zone A",
            "zone_type": "factory",
            "protocol": "RTSP",
            "stream_url": "rtsp://admin:secret@192.168.1.50:554/stream1",
        },
        headers=hdr,
    )
    assert cam_resp.status_code == 201
    cam = cam_resp.json()
    assert cam["facial_recognition_enabled"] is False
    assert "secret" not in str(cam)

    # Seed today's CSV task record
    from datetime import date
    today_iso = date.today().isoformat()
    csv_bytes = (
        "employee_id,task_name,task_category,assigned_date,assigned_quantity,completed_quantity\n"
        f"EMP020,Machine Cycle,Operations,{today_iso},10,9\n"
    ).encode("utf-8")
    client.post("/api/csv/upload", files={"file": ("today.csv", csv_bytes, "text/csv")}, headers=hdr)

    # Create synthetic blank/edge test frame and analyze via OpenCV pipeline
    img = np.zeros((240, 320, 3), dtype=np.uint8)
    cv2.rectangle(img, (100, 40), (220, 220), (255, 255, 255), 2)
    _, enc = cv2.imencode(".png", img)

    frame_resp = client.post(
        f"/api/cameras/{cam['id']}/analyze-frame?employee_id={emp_id}",
        files={"file": ("frame.png", enc.tobytes(), "image/png")},
        headers=hdr,
    )
    assert frame_resp.status_code == 200
    cv_res = frame_resp.json()["cv_result"]
    assert cv_res["facial_recognition_executed"] is False
    assert cv_res["emotion_detection_executed"] is False

    # Verify unified AI engine merged CSV + Camera evidence
    metrics = client.get(f"/api/performance/daily?employee_id={emp_id}", headers=hdr).json()
    assert len(metrics) == 1
    assert metrics[0]["data_source"] == "csv+camera"
    assert metrics[0]["camera_supporting_ratio"] is not None

    # Local device URI validation ('local://0') does not expose secrets or crash when offline
    local_cam = client.post(
        "/api/cameras",
        json={"name": "PC Webcam", "work_zone": "Desk 1", "zone_type": "office", "protocol": "LOCAL", "stream_url": "local://0"},
        headers=hdr,
    )
    assert local_cam.status_code == 201
    test_res = client.post(f"/api/cameras/{local_cam.json()['id']}/test", headers=hdr)
    assert test_res.status_code == 200
    assert test_res.json()["status"] in ("online", "offline")
