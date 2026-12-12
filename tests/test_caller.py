from app.caller import pressure, transcribe
import numpy as np


def test_language():
    assert (
        len(pressure("Don't tell anyone. Send money right now and give me your code."))
        == 4
    )
    assert not pressure("Meeting tomorrow, bring the books")
    assert transcribe(np.zeros(16000), []) == []
    assert isinstance(
        transcribe(np.zeros(16000), [dict(label="Speech", start=0, end=1)]), list
    )
