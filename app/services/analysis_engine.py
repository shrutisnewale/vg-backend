from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np


@dataclass
class Metrics:
    brightness_delta: float
    contrast_delta: float
    color_hist_distance: float
    blur_delta: float


def _load_from_url_or_path(local_path: str) -> np.ndarray:
    img = cv2.imread(local_path, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError('Unable to read image')
    return img


def _brightness(img_bgr: np.ndarray) -> float:
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    return float(np.mean(gray) / 255.0)


def _contrast(img_bgr: np.ndarray) -> float:
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    return float(np.std(gray) / 255.0)


def _blur(img_bgr: np.ndarray) -> float:
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    lap = cv2.Laplacian(gray, cv2.CV_64F)
    return float(lap.var())


def _color_hist_distance(a_bgr: np.ndarray, b_bgr: np.ndarray) -> float:
    # HSV hist, compare with Bhattacharyya distance in [0,1]
    a = cv2.cvtColor(a_bgr, cv2.COLOR_BGR2HSV)
    b = cv2.cvtColor(b_bgr, cv2.COLOR_BGR2HSV)
    hist_a = cv2.calcHist([a], [0, 1], None, [50, 60], [0, 180, 0, 256])
    hist_b = cv2.calcHist([b], [0, 1], None, [50, 60], [0, 180, 0, 256])
    cv2.normalize(hist_a, hist_a)
    cv2.normalize(hist_b, hist_b)
    d = cv2.compareHist(hist_a, hist_b, cv2.HISTCMP_BHATTACHARYYA)
    # clamp
    return float(max(0.0, min(1.0, d)))


def compute_metrics(brand_path: str, customer_path: str) -> Metrics:
    brand = _load_from_url_or_path(brand_path)
    customer = _load_from_url_or_path(customer_path)

    b_bright = _brightness(brand)
    c_bright = _brightness(customer)
    b_con = _contrast(brand)
    c_con = _contrast(customer)

    b_blur = _blur(brand)
    c_blur = _blur(customer)

    # blur_delta: relative difference normalized; higher means customer less sharp than brand
    blur_delta = 0.0
    if b_blur > 1e-6:
        blur_delta = max(0.0, min(1.0, (b_blur - c_blur) / b_blur))
    color_d = _color_hist_distance(brand, customer)

    return Metrics(
        brightness_delta=float(c_bright - b_bright),
        contrast_delta=float(c_con - b_con),
        color_hist_distance=color_d,
        blur_delta=float(blur_delta),
    )


def _norm_abs(x: float, cap: float) -> float:
    return float(min(1.0, abs(x) / cap))


def score_and_insights(metrics: Metrics) -> dict[str, Any]:
    # Normalize deltas
    n_brightness = _norm_abs(metrics.brightness_delta, cap=0.25)
    n_contrast = _norm_abs(metrics.contrast_delta, cap=0.20)
    n_color = float(min(1.0, metrics.color_hist_distance / 0.35))
    n_blur = float(min(1.0, metrics.blur_delta / 0.50))

    # Weighted score
    score01 = 0.25 * n_brightness + 0.15 * n_contrast + 0.35 * n_color + 0.25 * n_blur
    gap_score = int(round(score01 * 100))
    gap_score = max(0, min(100, gap_score))

    insights = []

    # Insight templates
    if n_brightness >= 0.35:
        direction = 'darker' if metrics.brightness_delta < 0 else 'brighter'
        insights.append({
            'type': 'brightness',
            'message': f'Real image looks {direction} than the listing image.',
            'confidence': float(min(1.0, n_brightness)),
            'evidence': {'brightness_delta': round(metrics.brightness_delta, 4)}
        })

    if n_color >= 0.45:
        insights.append({
            'type': 'color',
            'message': 'Color tone differs noticeably between listing and real-world photo.',
            'confidence': float(min(1.0, n_color)),
            'evidence': {'color_hist_distance': round(metrics.color_hist_distance, 4)}
        })

    if n_blur >= 0.35:
        insights.append({
            'type': 'quality',
            'message': 'Real image appears less sharp/clear than the listing image.',
            'confidence': float(min(1.0, n_blur)),
            'evidence': {'blur_delta': round(metrics.blur_delta, 4)}
        })

    if n_contrast >= 0.40:
        direction = 'lower' if metrics.contrast_delta < 0 else 'higher'
        insights.append({
            'type': 'contrast',
            'message': f'Real image has {direction} contrast than the listing image.',
            'confidence': float(min(1.0, n_contrast)),
            'evidence': {'contrast_delta': round(metrics.contrast_delta, 4)}
        })

    # Ensure 2-4 insights
    insights = insights[:4]
    if len(insights) == 0:
        insights = [{
            'type': 'general',
            'message': 'No major visual mismatch detected based on baseline checks.',
            'confidence': 0.7,
            'evidence': {}
        }]

    # Recommendation rule
    recommendation = 'revise' if gap_score >= 71 else 'approve'
    return {
        'gap_score': gap_score,
        'insights': insights,
        'recommendation': recommendation,
        'explainability': {
            'metrics': {
                'brightness_delta': round(metrics.brightness_delta, 4),
                'contrast_delta': round(metrics.contrast_delta, 4),
                'color_hist_distance': round(metrics.color_hist_distance, 4),
                'blur_delta': round(metrics.blur_delta, 4),
            }
        }
    }
