"""Pretrained CNN models: MediaPipe Face Mesh and YOLOv8 (COCO)."""
import cv2
import numpy as np

import config

LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]
# nose tip, chin, eye outer corners, mouth corners
POSE_LANDMARKS = [1, 152, 33, 263, 61, 291]

# Same axes as the camera image: x right, y DOWN, z away from the camera.
# (The old model used y UP, which made pitch jump between +180 and -180.)
FACE_MODEL_POINTS = np.array([
    (0.0, 0.0, 0.0),
    (0.0, 330.0, 65.0),
    (-225.0, -170.0, 135.0),
    (225.0, -170.0, 135.0),
    (-150.0, 150.0, 125.0),
    (150.0, 150.0, 125.0),
], dtype=np.float64)


def _camera_matrix(width, height):
    return np.array([[width, 0, width / 2], [0, width, height / 2], [0, 0, 1]], dtype=np.float64)


def pose_from_points(image_points, width, height):
    """(yaw, pitch, roll) in degrees. All near 0 when facing the camera."""
    ok, rvec, _ = cv2.solvePnP(
        FACE_MODEL_POINTS, np.asarray(image_points, dtype=np.float64),
        _camera_matrix(width, height), np.zeros((4, 1)),
        rvec=np.zeros((3, 1)), tvec=np.array([[0.0], [0.0], [2000.0]]),
        useExtrinsicGuess=True, flags=cv2.SOLVEPNP_ITERATIVE,
    )
    nan = (float("nan"),) * 3
    if not ok:
        return nan
    pitch, yaw, roll = cv2.RQDecomp3x3(cv2.Rodrigues(rvec)[0])[0]
    if abs(roll) > 90 or abs(yaw) > 90 or abs(pitch) > 90:   # impossible solution
        return nan
    return float(yaw), float(pitch), float(roll)


def calculate_ear(points):
    """Eye aspect ratio: small when the eye is closed."""
    p = np.asarray(points, dtype=np.float64)
    horizontal = np.linalg.norm(p[0] - p[3])
    if horizontal == 0:
        return float("nan")
    return float((np.linalg.norm(p[1] - p[5]) + np.linalg.norm(p[2] - p[4])) / (2 * horizontal))


class FaceAnalyzer:
    def __init__(self):
        try:
            from mediapipe.python.solutions import face_mesh
        except ImportError as error:
            raise RuntimeError(
                "Wrong MediaPipe version. Run: pip install -r requirements.txt "
                "(needs Python 3.9 to 3.12)."
            ) from error
        self.mesh = face_mesh.FaceMesh(
            max_num_faces=1, refine_landmarks=True,
            min_detection_confidence=0.5, min_tracking_confidence=0.5,
        )

    def process(self, frame):
        height, width = frame.shape[:2]
        features = {"face_present": 0, "ear": float("nan"), "yaw": float("nan"),
                    "pitch": float("nan"), "roll": float("nan")}
        result = self.mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        if not result.multi_face_landmarks:
            return features
        marks = result.multi_face_landmarks[0].landmark

        def pixels(indices):
            return [(marks[i].x * width, marks[i].y * height) for i in indices]

        features["face_present"] = 1
        features["ear"] = (calculate_ear(pixels(LEFT_EYE)) + calculate_ear(pixels(RIGHT_EYE))) / 2
        features["yaw"], features["pitch"], features["roll"] = pose_from_points(
            pixels(POSE_LANDMARKS), width, height)
        return features

    def close(self):
        self.mesh.close()


class PhoneDetector:
    def __init__(self, model_path=config.YOLO_MODEL, confidence=config.PHONE_CONFIDENCE):
        from ultralytics import YOLO
        self.model = YOLO(model_path)
        self.confidence = confidence

    def detect(self, frame):
        """Bounding box (x1, y1, x2, y2) of the most confident phone, or None."""
        boxes = self.model.predict(
            source=frame, conf=self.confidence, imgsz=config.PHONE_IMAGE_SIZE,
            classes=[config.PHONE_CLASS_ID], verbose=False,
        )[0].boxes
        if boxes is None or len(boxes) == 0:
            return None
        best = int(boxes.conf.argmax())
        return tuple(int(v) for v in boxes.xyxy[best].tolist())
