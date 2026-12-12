from app.speakers import assign


def w(start, end, word):
    return {"start": start, "end": end, "word": word}


def test_sentence_keeps_majority_speaker_and_splits_turns():
    words = [w(0, .5, " Did"), w(.5, 1, " you"), w(1, 1.6, " spend"), w(1.6, 2.4, " money?"),
             w(2.6, 3.0, " No,"), w(3.0, 3.6, " never.")]
    turns = [(0, 2.2, "Speaker 1"), (2.2, 4, "Speaker 2")]
    out = assign(words, turns)
    assert [(s["speaker"], s["text"]) for s in out] == [("Speaker 1", "Did you spend money?"), ("Speaker 2", "No, never.")]


def test_without_turns_speaker_is_none():
    out = assign([w(0, 1, " Hello."), w(1.1, 2, " Bye.")], [])
    assert out[0]["speaker"] is None and out[0]["text"] == "Hello. Bye."
