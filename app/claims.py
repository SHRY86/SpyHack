from datetime import datetime, timezone
from urllib.parse import unquote

from pydantic import BaseModel, ConfigDict, field_validator


class Claims(BaseModel):
    model_config = ConfigDict(
        str_max_length=300, str_strip_whitespace=True, extra="forbid"
    )
    who: str = ""
    where: str = ""
    when: str = ""
    event: str = ""
    notes: str = ""

    @field_validator("when")
    @classmethod
    def check_time(cls, value):
        if value:
            datetime.strptime(
                value, "%Y-%m-%dT%H:%M:%S" if len(value) == 19 else "%Y-%m-%dT%H:%M"
            )
        return value

    @property
    def utc(self):
        return (
            datetime.fromisoformat(self.when).replace(tzinfo=timezone.utc)
            if self.when
            else None
        )


def parse(value):
    try:
        return Claims.model_validate_json(unquote(value))
    except ValueError as exc:
        raise ValueError("Check your claim fields and UTC start time.") from exc


def verdicts(claims, events, grid=None):
    results = []
    reasons = {
        "who": "Sound cannot establish a speaker’s identity.",
        "where": "Sounds can be replayed anywhere. Grid data cannot pinpoint a town.",
        "when": "No reliable grid time comparison.",
        "event": "No strong matching tag. A missing sound does not disprove the claim.",
    }
    for key, reason in reasons.items():
        claim = getattr(claims, key)
        if not claim:
            continue
        result = dict(
            field=key,
            claim=claim,
            status="CAN'T TELL",
            confidence="Insufficient",
            reason=reason,
            start=None,
        )
        if key == "event":
            hits = [
                e
                for e in events
                if e["label"].casefold() == claim.casefold()
                and e["score"] >= 0.7
                and e.get("eligible", True)
            ]
            if hits:
                hit = max(hits, key=lambda e: e["score"])
                result.update(
                    status="SUPPORTED",
                    confidence="Moderate",
                    start=hit["start"],
                    reason=f"YAMNet heard {hit['label']} (score {hit['score']}). This could be playback.",
                )
        if key == "when" and grid:
            result.update(reason=grid["reason"])
            if grid.get("reliable"):
                delta = abs(grid["offset"])
                if delta <= 10 or delta > 120:
                    result.update(
                        status="SUPPORTED" if delta <= 10 else "CONTRADICTED",
                        confidence="Moderate",
                        start=0,
                    )
        results.append(result)
    return results
