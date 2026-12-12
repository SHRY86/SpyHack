from app.review import review
from app.claims import Claims
import numpy as np


def test_edit():
    x = np.zeros(16000)
    assert not review(x, {}, Claims())
    x[8000:] = 0.5
    alerts = review(
        x, {"created": "2024-01-01T01:00:00Z"}, Claims(when="2022-01-01T00:00")
    )
    assert len(alerts) == 2 and "0.500 s" in alerts[1]
