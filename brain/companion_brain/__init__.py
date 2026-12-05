"""PaphnutiusEngine - Layer 2 ("brain") prototype of the AI companion."""
from .brain import CompanionBrain, Decision  # noqa: F401
from .events import WorldEvent, load_scenario  # noqa: F401

__version__ = "0.1.0"
