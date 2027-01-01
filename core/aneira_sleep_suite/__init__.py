"""ANEIRA Sleep Suite Core package."""
from .governance import PACKAGE_NAME, PACKAGE_VERSION, DEFAULT_ENTRY_MODULE, MODULE_IDS, VIEWPORT_STANDARDS
from .registry import AssetRegistry, RegistryError
from .playback import PlaybackEngine, SleepTimer, PlaybackSnapshot, compute_fade_gain
from .mixer import PersonalSoundMixer
from .library import PersonalizedLibraryService
from .persistence import SleepSuitePersistencePort, InMemoryPersistenceAdapter, JSONFilePersistenceAdapter

__all__ = [
    "PACKAGE_NAME",
    "PACKAGE_VERSION",
    "DEFAULT_ENTRY_MODULE",
    "MODULE_IDS",
    "VIEWPORT_STANDARDS",
    "AssetRegistry",
    "RegistryError",
    "PlaybackEngine",
    "SleepTimer",
    "PlaybackSnapshot",
    "compute_fade_gain",
    "PersonalSoundMixer",
    "PersonalizedLibraryService",
    "SleepSuitePersistencePort",
    "InMemoryPersistenceAdapter",
    "JSONFilePersistenceAdapter",
]
