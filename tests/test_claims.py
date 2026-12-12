from app.claims import Claims, verdicts, parse
import pytest


def test_abstention():
    assert {
        r["status"]
        for r in verdicts(
            Claims(who="Bob", where="Bath", event="Rain", when="2022-01-01T00:00"), []
        )
    } == {"CAN'T TELL"}
    with pytest.raises(ValueError):
        parse('{"when":"abc"}')


def test_positive():
    assert (
        verdicts(Claims(event="Rain"), [dict(label="Rain", score=0.8, start=3)])[0][
            "start"
        ]
        == 3
    )


def test_time():
    claims = Claims(when="2022-01-01T00:00")
    for reliable, offset, status in [
        (True, 2, "SUPPORTED"),
        (True, 90, "CAN'T TELL"),
        (True, 500, "CONTRADICTED"),
        (False, 500, "CAN'T TELL"),
    ]:
        assert (
            verdicts(claims, [], dict(reliable=reliable, offset=offset, reason="test"))[
                0
            ]["status"]
            == status
        )
