"""Embedded C2PA checks. Disable network retrieval even for opted-in cases."""

import io


def inspect(raw, container, log, ev):
    kind = container.split(",")[0]
    mime = {
        "wav": "audio/wav",
        "mp3": "audio/mpeg",
        "mov": "video/mp4",
        "mp4": "video/mp4",
        "flac": "audio/flac",
        "avi": "video/avi",
    }.get(kind)
    if not mime:
        log["C2PA"] = "Skipped · unsupported container"
        return
    try:
        import c2pa

        source = raw if hasattr(raw, "read") else io.BytesIO(raw)
        source.seek(0)
        options = {
            "verify": {
                "remote_manifest_fetch": False,
                "ocsp_fetch": False,
                "verify_after_reading": True,
            }
        }
        with (
            c2pa.Settings.from_dict(options) as settings,
            c2pa.Context(settings) as context,
        ):
            try:
                with c2pa.Reader(mime, source, context=context) as reader:
                    state = reader.get_validation_state()
                    ev["C2PA"] = (
                        f"Embedded credential · SDK state {state}. Offline trust checks cannot verify the recorded story."
                    )
                    log["C2PA"] = "Ran · " + ev["C2PA"]
            except c2pa.C2paError.ManifestNotFound:
                log["C2PA"] = (
                    "No result · no embedded manifest. External retrieval off."
                )
    except Exception:
        log["C2PA"] = "Failed · reader unavailable, unsupported or malformed credential"
