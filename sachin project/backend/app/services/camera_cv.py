from datetime import date, datetime, timezone
from urllib.parse import urlparse
import cv2
import numpy as np
from sqlalchemy.orm import Session
from app.core.security import decrypt_secret
from app.models.camera import ActivitySummary, Camera, CameraEvent
from app.services.ai_engine import recompute_employee_daily_metric

try:
    import mediapipe as mp  # Optional: Python 3.13 wheel availability varies by platform

    HAS_MEDIAPIPE = True
except Exception:
    mp = None
    HAS_MEDIAPIPE = False


ZONE_ACTIVITY_MAP = {
    "factory": ("machine_operation", "work_cycle"),
    "warehouse": ("material_handling", "picking_packing"),
    "office": ("authorized_workstation_task", "task_engagement"),
}


def _open_capture(url: str) -> cv2.VideoCapture | None:
    if url.isdigit():
        return cv2.VideoCapture(int(url))
    if url.startswith("local://"):
        idx_str = url[len("local://"):].strip()
        if idx_str.isdigit():
            return cv2.VideoCapture(int(idx_str))
    parsed = urlparse(url)
    if parsed.scheme not in ("rtsp", "rtsps", "http", "https", "onvif"):
        return None
    return cv2.VideoCapture(url)


def test_camera_connection(camera: Camera) -> dict:
    """Validates camera URI scheme or local device index and tests reachability."""
    url = decrypt_secret(camera.stream_url_encrypted)
    if not url:
        camera.status = "unconfigured"
        return {"reachable": False, "status": "unconfigured", "reason": "No stream URL or local device configured"}

    cap = _open_capture(url)
    if cap is None:
        camera.status = "invalid_config"
        return {"reachable": False, "status": "invalid_config", "reason": "Unsupported stream URL or local://index"}

    opened = bool(cap.isOpened())
    if opened:
        cap.release()
        camera.status = "online"
        camera.last_heartbeat_at = datetime.now(timezone.utc)
        return {"reachable": True, "status": "online", "mediapipe_available": HAS_MEDIAPIPE}

    cap.release()
    camera.status = "offline"
    return {
        "reachable": False,
        "status": "offline",
        "reason": "Camera stream/device unreachable",
        "mediapipe_available": HAS_MEDIAPIPE,
    }


def capture_and_analyze_device(camera: Camera) -> dict:
    """Captures one frame from a configured local camera or RTSP stream and runs privacy-safe CV."""
    url = decrypt_secret(camera.stream_url_encrypted)
    cap = _open_capture(url) if url else None
    if cap is None or not cap.isOpened():
        if cap is not None:
            cap.release()
        camera.status = "offline"
        raise ValueError("Configured camera device/stream is not reachable")
    ok, frame = cap.read()
    cap.release()
    if not ok or frame is None:
        raise ValueError("Failed to capture frame from camera")
    ok_enc, encoded = cv2.imencode(".png", frame)
    if not ok_enc:
        raise ValueError("Failed to encode captured frame")
    camera.status = "online"
    camera.last_heartbeat_at = datetime.now(timezone.utc)
    return analyze_frame_privacy_safe(encoded.tobytes(), camera.zone_type)


def analyze_frame_privacy_safe(image_bytes: bytes, zone_type: str = "factory") -> dict:
    """
    Privacy-preserving OpenCV/MediaPipe activity analysis on an uploaded frame/snapshot.
    Does NOT run facial recognition or emotion detection.
    """
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        raise ValueError("Invalid image frame bytes")

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    edge_density = float(np.mean(edges > 0))
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    pose_detected = sum(1 for c in contours if cv2.contourArea(c) > 250) > 0
    hog_cls = getattr(cv2, "HOGDescriptor", None)
    if hog_cls is not None:
        hog = hog_cls()
        hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
        rects, _ = hog.detectMultiScale(frame, winStride=(8, 8), padding=(8, 8), scale=1.05)
        if len(rects) > 0:
            pose_detected = True
    pose_landmarks_count = 0
    if HAS_MEDIAPIPE and mp is not None:
        with mp.solutions.pose.Pose(static_image_mode=True, min_detection_confidence=0.4) as pose:
            res = pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            if res.pose_landmarks:
                pose_detected = True
                pose_landmarks_count = len(res.pose_landmarks.landmark)

    primary_act, _ = ZONE_ACTIVITY_MAP.get(zone_type, ("task_activity", "general"))
    confidence = round(min(0.95, 0.45 + (0.25 if pose_detected else 0.0) + min(0.25, edge_density * 2.0)), 2)

    return {
        "activity_type": primary_act if pose_detected else "zone_monitoring",
        "person_presence_detected": pose_detected,
        "pose_landmarks_count": pose_landmarks_count,
        "confidence": confidence,
        "facial_recognition_executed": False,
        "emotion_detection_executed": False,
        "mediapipe_used": HAS_MEDIAPIPE,
    }


def record_camera_event_and_summarize(
    db: Session,
    company_id: int,
    camera: Camera,
    employee_id: int | None,
    work_zone: str,
    activity_type: str,
    confidence: float,
    duration_seconds: int,
    event_time: datetime | None = None,
) -> tuple[CameraEvent, ActivitySummary]:
    if camera.facial_recognition_enabled:
        raise ValueError("Facial recognition is prohibited under default privacy safeguards")

    ts = event_time or datetime.now(timezone.utc)
    ev = CameraEvent(
        company_id=company_id,
        camera_id=camera.id,
        employee_id=employee_id,
        event_time=ts,
        work_zone=work_zone,
        activity_type=activity_type,
        confidence=confidence,
        duration_seconds=duration_seconds,
        metadata_json={"privacy_mode": "no_face_no_emotion", "supporting_evidence_only": True},
    )
    db.add(ev)
    db.flush()

    day = ts.date()
    day_events = (
        db.query(CameraEvent)
        .filter(
            CameraEvent.company_id == company_id,
            CameraEvent.camera_id == camera.id,
            CameraEvent.employee_id == employee_id,
        )
        .all()
    )
    same_day = [e for e in day_events if e.event_time.date() == day]
    active_minutes = round(sum(e.duration_seconds for e in same_day) / 60.0, 2)
    cycles = len(same_day)
    task_ratio = round(min(1.0, float(np.mean([e.confidence for e in same_day]))), 3) if same_day else 0.0

    summary = (
        db.query(ActivitySummary)
        .filter(
            ActivitySummary.company_id == company_id,
            ActivitySummary.camera_id == camera.id,
            ActivitySummary.employee_id == employee_id,
            ActivitySummary.summary_date == day,
        )
        .first()
    )
    if not summary:
        summary = ActivitySummary(
            company_id=company_id,
            camera_id=camera.id,
            employee_id=employee_id,
            summary_date=day,
            work_zone=work_zone,
        )
        db.add(summary)

    summary.active_minutes = active_minutes
    summary.work_cycle_count = cycles
    summary.task_relevant_ratio = task_ratio
    summary.supporting_notes = "Supporting camera activity telemetry; evaluated alongside task records."
    db.flush()

    if employee_id is not None:
        recompute_employee_daily_metric(db, company_id, employee_id, day)
    return ev, summary
