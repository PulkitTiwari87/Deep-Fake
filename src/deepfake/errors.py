"""Error taxonomy. Each maps to a structured failure, never a silent verdict."""


class DeepFakeError(Exception):
    code = "unknown"


class CorruptMediaError(DeepFakeError):
    code = "corrupt_media"


class UnsupportedFormatError(DeepFakeError):
    code = "unsupported_format"


class NoAudioError(DeepFakeError):
    code = "no_audio"


class NoFaceError(DeepFakeError):
    code = "no_face"


class ClipTooShortError(DeepFakeError):
    code = "clip_too_short"


class ModelLoadError(DeepFakeError):
    code = "model_load"


class InputNotFoundError(DeepFakeError):
    code = "input_not_found"


class FileTooLargeError(DeepFakeError):
    code = "file_too_large"


class ToolMissingError(DeepFakeError):
    code = "tool_missing"


class FrameTimingError(DeepFakeError):
    code = "frame_timing_unknown"
