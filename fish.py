# Fish Audio, without its big Python package: the same request that package sends.
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ADDRESS = "https://api.fish.audio/v1/tts"
WHY = {401: "the key is wrong", 402: "no credit left on Fish Audio", 429: "too many requests, or no credit"}


def stream(key, text, voice, model, rate):
    # The sound, piece by piece: 16-bit samples
    import ormsgpack
    wish = {"text": text, "chunk_length": 200, "format": "pcm", "sample_rate": rate, "mp3_bitrate": 128,
            "opus_bitrate": -1000, "references": [], "reference_id": voice, "normalize": True,
            "latency": "balanced", "top_p": 0.7, "temperature": 0.7, "max_new_tokens": 1024,
            "repetition_penalty": 1.2, "min_chunk_length": 50, "condition_on_previous_chunks": True,
            "early_stop_threshold": 1.0}
    request = Request(ADDRESS, ormsgpack.packb(wish), {
        "Authorization": f"Bearer {key}", "Content-Type": "application/msgpack", "model": model,
        "Accept": "*/*", "User-Agent": "Bob/7"})
    try:
        reply = urlopen(request, timeout=30)
    except HTTPError as error:
        raise RuntimeError(f"Fish Audio said {error.code}: {WHY.get(error.code, error.reason)}") from None
    with reply:
        while piece := reply.read1(16384):
            yield piece
