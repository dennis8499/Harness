"""Production excerpts from the archive editor."""


def preview_frame(notes, master_frame):
    return [
        (note["speaker"], note["words"])
        for note in notes
        if note["a"] <= master_frame <= note["z"]
    ]


def release_cut(job):
    first = job["cut"]["mark"]
    count = job["cut"]["frames"]
    fps = job["fps"]
    if fps not in (25, 50) or count < 1:
        raise ValueError("unsupported cut")

    selected = [
        dict(note)
        for note in job["notes"]
        if note["a"] < first + count and note["z"] >= first
    ]
    return {
        "master": job["master"],
        "mark": first,
        "frames": count,
        "fps": fps,
        "captions": selected,
    }
