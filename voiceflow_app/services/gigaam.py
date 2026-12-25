"""Pinned INT8 GigaAM RNN-T exports. Only installation may access the Hub."""

import hashlib
import os
from pathlib import Path

# MIT checkpoints from ai-sage, ONNX exports by istupakov. No Python or pickle assets.
BUNDLES = {
    "gigaam-v4-e2e-rnnt": (
        "istupakov/gigaam-v4-onnx",
        "8dc5855a691fb7f77081a46bf74c33980647c137",
        {
            "config.json": (
                259,
                "90a6eaf3b2c8de5b64cd42cebd7b7816a0cec6d75cc175b6647b84b1a0649b7d",
            ),
            "LICENSE.txt": (
                1061,
                "d02ed0afc408cb4ed5eb34b233096ad8c3db8b6751cd9385276a6725dbf92925",
            ),
            "v4_rnnt_encoder.int8.onnx": (
                249687548,
                "2709bd3955d33d3f966e2ede092f957bf629010f48fbc120e3773343d8c7f922",
            ),
            "v4_rnnt_e2e_decoder.int8.onnx": (
                2156695,
                "8a2c5bda3f593e74edca88a63fc1fc29925a78f37ca31ec4a1183ba6449d6612",
            ),
            "v4_rnnt_e2e_joint.int8.onnx": (
                704031,
                "b8a9206d22d64530a1ec8171f5a346da40da12f7af5d3a02d49c6fd0e4b19d03",
            ),
            "v4_rnnt_e2e_vocab.txt": (
                9982,
                "4af4f59269ff664ea6a55838b12fa0cb5e07bd5e019202b4d38b3fbc9275e923",
            ),
        },
    ),
    "gigaam-v3-e2e-rnnt": (
        "istupakov/gigaam-v3-onnx",
        "7f6d12bba540bd0b3bb1c198ad18d7e5b0f043c2",
        {
            "config.json": (
                169,
                "a1f7fafb2f1c5ebc540390e9236370bbb2cdf38eb3b680c6981f10fd35bd2899",
            ),
            "LICENSE.txt": (
                1070,
                "f00de6715714c7a63d08639cdbfaa40224eefc407302614bd19f1a8b98c875aa",
            ),
            "v3_e2e_rnnt_encoder.int8.onnx": (
                224570477,
                "4e0e076a6076cd110277e529b8ac8f32cd5297f7fbebad5341ae8ddb7d00817b",
            ),
            "v3_e2e_rnnt_decoder.int8.onnx": (
                1159170,
                "89014e134865615b91e037157e46e389b1271e6072460efc010ea08e61e23146",
            ),
            "v3_e2e_rnnt_joint.int8.onnx": (
                687791,
                "ade116563dbf66e503b0994efab6b5861412743e52bf31c39fc3fffa3783d5d1",
            ),
            "v3_e2e_rnnt_vocab.txt": (
                13354,
                "39abae20e692998290c574e606f11a9edef2902a1995463fcff63d1490cf22b7",
            ),
        },
    ),
}


def matches(path, expected, *, verify):
    size, digest = expected
    if not path.is_file() or path.stat().st_size != size:
        return False
    if not verify:
        return True
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == digest


def bundle(name, *, install=False, verify=False):
    """The UI checks file sizes. The installer and inference worker also check all hashes."""
    from huggingface_hub import hf_hub_download, try_to_load_from_cache

    repo, revision, files = BUNDLES[name]
    folder = None
    for filename, expected in files.items():
        cached = try_to_load_from_cache(repo, filename, revision=revision)
        path = Path(cached) if isinstance(cached, str) else None
        if not path or not matches(path, expected, verify=verify or install):
            if not install:
                raise ValueError("Missing or damaged GigaAM file")
            path = Path(
                hf_hub_download(
                    repo,
                    filename,
                    revision=revision,
                    token=False,
                    endpoint="https://huggingface.co",
                    force_download=path is not None,
                    local_files_only=False,
                )
            )
            if not matches(path, expected, verify=True):
                raise ValueError("GigaAM download failed integrity check")
        if folder is not None and path.parent != folder:
            raise ValueError("Inconsistent GigaAM snapshot")
        folder = path.parent
    return folder


RUSSIAN_PROBE = Path(__file__).parents[1] / "ui" / "web" / "diagnostic-ru.wav"


def recognized_russian(text):
    return (
        sum(
            word in text.lower()
            for word in ("проверка", "голосового", "ввода", "документ", "запишите", "текст")
        )
        >= 4
    )


def load(name):
    """Use the verified local snapshot, including on machines without a GPU."""
    import onnx_asr
    import onnxruntime as rt

    folder = bundle(name, verify=True)
    options = rt.SessionOptions()
    count = getattr(os, "process_cpu_count", os.cpu_count)() or 2
    options.intra_op_num_threads = min(count, 4)
    options.inter_op_num_threads = 1
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    return onnx_asr.load_model(
        name,
        path=folder,
        quantization="int8",
        providers=["CPUExecutionProvider"],
        sess_options=options,
    )


def recognize(model, source, use_vad):
    from faster_whisper.audio import decode_audio

    if hasattr(source, "seek"):
        source.seek(0)
    audio = decode_audio(str(source) if isinstance(source, Path) else source, sampling_rate=16000)
    if not len(audio):
        return ""
    # Held phrases can outlast the model's limit. Prefer pauses and always bound
    # inference memory, even without the optional silence filter.
    if use_vad:
        from faster_whisper.vad import VadOptions, get_speech_timestamps

        options = VadOptions(
            threshold=0.35,
            min_speech_duration_ms=80,
            min_silence_duration_ms=480,
            speech_pad_ms=360,
            max_speech_duration_s=28,
        )
        segments = get_speech_timestamps(audio, options)
        if not segments:
            return ""
        spans = [(s["start"], s["end"]) for s in segments]
    else:
        spans = [(0, len(audio))]
    limit = 30 * 16000
    parts = []
    for start, end in spans:
        # Distribute a long span evenly. A fixed-size final cut could leave a
        # tiny piece (under 100 ms) and lose the end of the last word.
        length = end - start
        if length < 1600:
            continue
        count = (length + limit - 1) // limit
        for i in range(count):
            left = start + length * i // count
            right = start + length * (i + 1) // count
            words = model.recognize(audio[left:right], sample_rate=16000).strip()
            if words:
                parts.append(words)
    return " ".join(parts)
