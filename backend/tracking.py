from dataclasses import dataclass

import cv2
import numpy as np

from common import Detection, Image


@dataclass
class _Track:
    track_id: int
    box: Detection
    missed: int = 0
    vx: float = 0.0
    vy: float = 0.0


class FaceTracker:
    def __init__(
        self,
        max_missed: int = 8,
        iou_threshold: float = 0.3,
        pad_ratio: float = 0.0,
    ) -> None:
        self.max_missed = max_missed
        self.iou_threshold = iou_threshold
        self.pad_ratio = pad_ratio
        self._prev_gray: np.ndarray | None = None
        self._tracks: list[_Track] = []
        self._next_id = 1

    def update(self, frame: Image, detections: list[Detection]) -> list[Detection]:
        """Update tracked boxes for the current BGR frame."""
        if frame is None or frame.size == 0:
            return detections

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape[:2]

        # 1. Propagate existing tracks using Lucas-Kanade optical flow (with velocity fallback)
        prev_centers: dict[int, tuple[float, float]] = {}
        propagated_tracks: list[_Track] = []

        if self._prev_gray is not None and self._tracks:
            for track in self._tracks:
                prev_centers[track.track_id] = (
                    track.box.x + track.box.w / 2.0,
                    track.box.y + track.box.h / 2.0,
                )
                next_box, dx, dy = self._propagate_box(
                    self._prev_gray, gray, track, w, h
                )
                if next_box is None:
                    continue
                track.box = next_box
                track.vx = 0.7 * dx + 0.3 * track.vx
                track.vy = 0.7 * dy + 0.3 * track.vy
                propagated_tracks.append(track)
            self._tracks = propagated_tracks

        # 2. Match propagated tracks with current frame detections via IoU
        matched_tracks: set[int] = set()
        matched_dets: set[int] = set()

        if self._tracks and detections:
            iou_matrix = np.zeros((len(self._tracks), len(detections)), dtype=np.float32)
            for t_idx, track in enumerate(self._tracks):
                for d_idx, det in enumerate(detections):
                    iou_matrix[t_idx, d_idx] = self._iou(track.box, det)

            while True:
                best_idx = np.unravel_index(np.argmax(iou_matrix), iou_matrix.shape)
                best_iou = float(iou_matrix[best_idx])
                if best_iou < self.iou_threshold:
                    break

                t_idx, d_idx = int(best_idx[0]), int(best_idx[1])
                track = self._tracks[t_idx]
                det = detections[d_idx]

                if track.track_id in prev_centers:
                    prev_cx, prev_cy = prev_centers[track.track_id]
                    det_cx = det.x + det.w / 2.0
                    det_cy = det.y + det.h / 2.0
                    track.vx = 0.6 * (det_cx - prev_cx) + 0.4 * track.vx
                    track.vy = 0.6 * (det_cy - prev_cy) + 0.4 * track.vy

                track.box = det
                track.missed = 0
                matched_tracks.add(t_idx)
                matched_dets.add(d_idx)

                iou_matrix[t_idx, :] = -1.0
                iou_matrix[:, d_idx] = -1.0

        # 3. Age unmatched tracks and drop expired ones
        active_tracks: list[_Track] = []
        for t_idx, track in enumerate(self._tracks):
            if t_idx in matched_tracks:
                active_tracks.append(track)
            else:
                track.missed += 1
                if track.missed <= self.max_missed:
                    active_tracks.append(track)

        # 4. Initialize new tracks for unmatched detections
        for d_idx, det in enumerate(detections):
            if d_idx not in matched_dets:
                active_tracks.append(_Track(track_id=self._next_id, box=det, missed=0))
                self._next_id += 1

        self._tracks = active_tracks
        self._prev_gray = gray

        return [track.box for track in self._tracks]

    def _propagate_box(
        self,
        prev_gray: np.ndarray,
        curr_gray: np.ndarray,
        track: _Track,
        frame_w: int,
        frame_h: int,
    ) -> tuple[Detection | None, float, float]:
        box = track.box
        pad_x = int(round(box.w * self.pad_ratio)) if self.pad_ratio > 0 else 0
        pad_y = int(round(box.h * self.pad_ratio)) if self.pad_ratio > 0 else 0

        x1 = max(0, box.x - pad_x)
        y1 = max(0, box.y - pad_y)
        x2 = min(frame_w, box.x + box.w + pad_x)
        y2 = min(frame_h, box.y + box.h + pad_y)

        dx, dy = track.vx, track.vy
        roi = prev_gray[y1:y2, x1:x2]

        if roi.size > 0 and roi.shape[0] >= 4 and roi.shape[1] >= 4:
            pts = cv2.goodFeaturesToTrack(
                roi,
                maxCorners=25,
                qualityLevel=0.02,
                minDistance=3,
                blockSize=5,
            )
            if pts is not None and len(pts) > 0:
                pts[:, 0, 0] += x1
                pts[:, 0, 1] += y1

                next_pts, status, _ = cv2.calcOpticalFlowPyrLK(
                    prev_gray,
                    curr_gray,
                    pts,
                    None,
                    winSize=(15, 15),
                    maxLevel=2,
                    criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 0.03),
                )
                if next_pts is not None and status is not None:
                    valid_prev = pts[status.flatten() == 1]
                    valid_next = next_pts[status.flatten() == 1]
                    if len(valid_prev) >= 3:
                        deltas = valid_next - valid_prev
                        dx = float(np.median(deltas[:, 0, 0]))
                        dy = float(np.median(deltas[:, 0, 1]))

        raw_x = box.x + dx
        raw_y = box.y + dy
        nx1 = max(0, int(round(raw_x)))
        ny1 = max(0, int(round(raw_y)))
        nx2 = min(frame_w, int(round(raw_x + box.w)))
        ny2 = min(frame_h, int(round(raw_y + box.h)))

        # Drop track if it completely left the frame
        if nx2 - nx1 <= 1 or ny2 - ny1 <= 1:
            return None, dx, dy

        return (
            Detection(
                x=nx1,
                y=ny1,
                w=nx2 - nx1,
                h=ny2 - ny1,
                score=max(0.1, box.score * 0.95),
                label=box.label,
            ),
            dx,
            dy,
        )

    @staticmethod
    def _iou(a: Detection, b: Detection) -> float:
        ax2, ay2 = a.x + a.w, a.y + a.h
        bx2, by2 = b.x + b.w, b.y + b.h

        ix1 = max(a.x, b.x)
        iy1 = max(a.y, b.y)
        ix2 = min(ax2, bx2)
        iy2 = min(ay2, by2)

        inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
        if inter == 0:
            return 0.0

        area_a = a.w * a.h
        area_b = b.w * b.h
        union = area_a + area_b - inter
        return inter / union if union > 0 else 0.0