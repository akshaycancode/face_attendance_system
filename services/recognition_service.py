"""
services/recognition_service.py
================================
High-level orchestrator for the recognition pipeline.
Wraps RuntimeManager with a simplified start/stop/pause API.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from logger_config import get_runtime_logger
from core.runtime_manager import RuntimeManager
from state_manager import StateManager
from config import ENTRY_MODE, EXIT_MODE, AUTO_MODE

logger = get_runtime_logger()


class RecognitionService:
    """
    Provides a simplified interface over RuntimeManager for
    starting and stopping the recognition pipeline.
    """

    def __init__(self):
        self._runtime = RuntimeManager()
        self._state = StateManager()

    def start(self, mode: str = ENTRY_MODE, fullscreen: bool = False) -> bool:
        """Start the threaded recognition pipeline."""
        logger.info("RecognitionService.start(mode=%s, fullscreen=%s)", mode, fullscreen)
        return self._runtime.start(mode, fullscreen)

    def stop(self) -> None:
        """Stop recognition."""
        self._runtime.stop()

    def run_display(self, fullscreen: bool = False) -> None:
        """Run the main-thread OpenCV display loop."""
        self._runtime.run_display_loop(fullscreen)

    def set_mode(self, mode: str) -> None:
        """Change attendance mode while running."""
        self._runtime.set_mode(mode)

    def reload_embeddings(self) -> int:
        """Reload embeddings from DB."""
        return self._runtime.reload_embeddings()

    def is_running(self) -> bool:
        return self._runtime.is_running()

    @property
    def runtime(self) -> RuntimeManager:
        return self._runtime
