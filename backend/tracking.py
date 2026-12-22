from dataclasses import dataclass

import cv2
import numpy as np

from common import Detection, Image


@dataclass
class _Track:
    track_id: int
    box: Detection
    missed: int = 0


class FaceTracker:
    def __init__(self, max_missed: int = 8, iou_threshold: float = 0.3) -> None:
        self.max_missed = max_missed
        self.iou_threshold = iou_threshold
        self._prev_gray: np.ndarray | None = None
        self._tracks: list[_Track] = []
        self._next_id = 1

    def update(self, frame: Image, detections: list[Detection]) -> list[Detection]:
        """Update tracked faces for the current BGR frame."""
        if frame is None or frame.size == 0:
            return detections

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape[:2]

        # 1. Propagate existing tracks using Lucas-Kanade optical flow
        if self._prev_gray is not None and self._tracks:
            for track in self._tracks:
                track.box = self._propagate_box(self._prev_gray, gray, track.box, w, h)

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
                self._tracks[t_idx].box = detections[d_idx]
                self._tracks[t_idx].missed = 0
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
        box: Detection,
        frame_w: int,
        frame_h: int,
    ) -> Detection:
        x1 = max(0, box.x)
        y1 = max(0, box.y)
        x2 = min(frame_w, box.x + box.w)
        y2 = min(frame_h, box.y + box.h)

        roi = prev_gray[y1:y2, x1:x2]
        if roi.size == 0 or roi.shape[0] < 4 or roi.shape[1] < 4:
            return box

        pts = cv2.goodFeaturesToTrack(
            roi,
            maxCorners=25,
            qualityLevel=0.05,
            minDistance=4,
            blockSize=5,
        )
        if pts is None or len(pts) == 0:
            return box

        # Shift ROI coordinates to full-frame coordinates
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
        if next_pts is None or status is None:
            return box

        valid_prev = pts[status.flatten() == 1]
        valid_next = next_pts[status.flatten() == 1]
        if len(valid_prev) < 3:
            return box

        deltas = valid_next - valid_prev
        dx = float(np.median(deltas[:, 0, 0]))
        dy = float(np.median(deltas[:, 0, 1]))

        new_x = int(np.clip(round(box.x + dx), 0, max(0, frame_w - 1)))
        new_y = int(np.clip(round(box.y + dy), 0, max(0, frame_h - 1)))
        new_w = int(min(box.w, frame_w - new_x))
        new_h = int(min(box.h, frame_h - new_y))

        return Detection(
            x=new_x,
            y=new_y,
            w=max(1, new_w),
            h=max(1, new_h),
            score=max(0.1, box.score * 0.95),
            label="face",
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