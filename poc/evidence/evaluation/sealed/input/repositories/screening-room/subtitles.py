"""Production excerpts from the short-film player."""


def import_v1(media_length_ms, packet):
    result = []
    for row in packet["items"]:
        on, off = row["on"], row["off"]
        if type(on) is not int or type(off) is not int:
            raise ValueError("milliseconds required")
        if not 0 <= on < off <= media_length_ms:
            raise ValueError("interval outside media")
        result.append((on, off, row["lane"], row["text"]))
    return result


def visible_at(imported, elapsed_ms_since_film_start):
    return [
        (lane, text)
        for on, off, lane, text in imported
        if on <= elapsed_ms_since_film_start < off
    ]
