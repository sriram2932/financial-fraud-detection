"""Financial fraud detection: Beneish M-Score plus a peer anomaly check."""

from .beneish import Assessment, assess, assess_all, compute_indices, m_score
from .model import Company, YearFigures, load_companies

__all__ = [
    "Assessment",
    "Company",
    "YearFigures",
    "assess",
    "assess_all",
    "compute_indices",
    "load_companies",
    "m_score",
]
