"""Server-side liveness check: eye blink and head turn."""
import os
import random
import secrets
import threading
import time

import cv2
import numpy as np

from face_engine import BASE_DIR, DETECTION_MODEL, compare_faces

LANDMARK_MODEL = os.path.join(BASE_DIR, "models", "face_landmark.tflite")

RIGHT_EYE = (33, 160, 158, 133, 153, 144)
LEFT_EYE = (362, 385, 387, 263, 373, 380)
NOSE, EDGE_A, EDGE_B = 1, 234, 454

# Tune these if your webcam makes the checks too strict or too loose.
TIME_LIMIT = 40          # seconds allowed for one challenge
MIN_OPEN_EAR = 0.18      # eyes must be at least this open at the start
CLOSED_FACTOR = 0.65     # closed = EAR below 65% of the open value
REOPEN_FACTOR = 0.85
TURN_OFFSET = 0.14       # how far the nose must move from the centre
CENTER_OFFSET = 0.08

_lock = threading.Lock()
_detector = None
_landmarker = None
_challenges = {}

PROMPTS = {
    "center": "Look straight at the camera with your eyes open.",
    "blink": "Close your eyes for one second, then open them.",
    "left": "Turn your head to YOUR left.",
    "right": "Turn your head to YOUR right.",
    "finish": "Look straight at the camera again.",
}


def measure(image):
    """Return (eye aspect ratio, nose position 0..1) for exactly one face."""
    global _detector, _landmarker

    with _lock:
        if _detector is None:
            _detector = cv2.FaceDetectorYN_create(
                DETECTION_MODEL, "", (320, 320), 0.7, 0.3, 5000)
            _landmarker = cv2.dnn.readNetFromTFLite(LANDMARK_MODEL)

        height, width = image.shape[:2]
        _detector.setInputSize((width, height))
        _, faces = _detector.detect(image)
        if faces is None or len(faces) != 1:
            return None

        face = faces[0]
        x, y, w, h = face[:4]
        center = np.array([x + w / 2, y + h / 2])
        eye_a, eye_b = face[4:6], face[6:8]
        angle = np.degrees(np.arctan2(eye_b[1] - eye_a[1], eye_b[0] - eye_a[0]))
        matrix = cv2.getRotationMatrix2D(
            (float(center[0]), float(center[1])), float(angle),
            192 / float(max(w, h) * 1.5))
        matrix[:, 2] += 96 - center
        crop = cv2.warpAffine(image, matrix, (192, 192))

        _landmarker.setInput(
            cv2.dnn.blobFromImage(crop, 1 / 255.0, swapRB=True))
        outputs = _landmarker.forward(
            _landmarker.getUnconnectedOutLayersNames())

    points = max(outputs, key=lambda o: o.size).reshape(-1, 3)[:, :2]

    def ear(ids):
        p = points[list(ids)]
        vertical = np.linalg.norm(p[1] - p[5]) + np.linalg.norm(p[2] - p[4])
        return float(vertical / (2 * np.linalg.norm(p[0] - p[3]) + 1e-6))

    span = points[EDGE_B][0] - points[EDGE_A][0]
    if abs(span) < 1:
        return None

    nose = float((points[NOSE][0] - points[EDGE_A][0]) / span)
    return (ear(RIGHT_EYE) + ear(LEFT_EYE)) / 2, nose


def start(voter_id):
    """Create a new challenge with a random order of actions."""
    actions = ["blink", random.choice(["left", "right"])]
    random.shuffle(actions)
    challenge_id = secrets.token_urlsafe(24)

    with _lock:
        now = time.time()
        for key, value in list(_challenges.items()):
            if value["voter"] == voter_id or now > value["expires"]:
                del _challenges[key]
        _challenges[challenge_id] = {
            "voter": voter_id,
            "expires": now + TIME_LIMIT,
            "steps": ["center", *actions, "finish"],
            "index": 0,
            "open_ear": 0.0,
            "closed": False,
            "busy": False,
        }

    return challenge_id, PROMPTS["center"]


def process(challenge_id, voter_id, image, reference, threshold):
    """Check one frame. Returns (status, message); status is
    'continue', 'passed' or 'failed'."""
    with _lock:
        state = _challenges.get(challenge_id)
        if (not state or state["voter"] != voter_id
                or time.time() > state["expires"]):
            _challenges.pop(challenge_id, None)
            return "failed", "Time is up. Please try again."
        if state["busy"]:
            return "continue", PROMPTS[state["steps"][state["index"]]]
        state["busy"] = True

    try:
        step = state["steps"][state["index"]]
        result = measure(image)
        if result is None:
            state["closed"] = False
            return "continue", "Keep exactly one face in the frame. " + PROMPTS[step]

        ear, nose = result
        offset = nose - 0.5
        done = False

        if step in ("center", "finish"):
            if abs(offset) <= CENTER_OFFSET and ear >= MIN_OPEN_EAR:
                score, _ = compare_faces(reference, image)
                if score is None or score < threshold:
                    _challenges.pop(challenge_id, None)
                    return "failed", "Face did not match. Please try again."
                state["open_ear"] = max(state["open_ear"], ear)
                done = True
        elif step == "blink":
            if abs(offset) <= TURN_OFFSET:
                if ear < state["open_ear"] * CLOSED_FACTOR:
                    state["closed"] = True
                elif state["closed"] and ear > state["open_ear"] * REOPEN_FACTOR:
                    done = True
        # The camera frame is not mirrored: your left is the image's right.
        elif step == "left":
            done = offset >= TURN_OFFSET
        elif step == "right":
            done = offset <= -TURN_OFFSET

        if done:
            state["index"] += 1
            if state["index"] == len(state["steps"]):
                _challenges.pop(challenge_id, None)
                return "passed", "Identity verified successfully."

        return "continue", PROMPTS[state["steps"][state["index"]]]
    finally:
        state["busy"] = False
