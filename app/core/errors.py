"""Errors whose message is safe and useful to show to the person using the app."""


class TTSError(Exception):
    """Base class for expected failures."""


class InvalidTextError(TTSError):
    """The text cannot be converted."""


class ModelLoadError(TTSError):
    """The speech model is missing or could not be loaded."""


class SynthesisError(TTSError):
    """The engine did not produce usable speech."""


class AudioProcessingError(TTSError):
    """Audio could not be joined or exported."""


class ConversionCancelled(TTSError):  # noqa: N818 - an outcome, not a fault
    """The person stopped the conversion."""
