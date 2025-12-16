"""Logging configuration for MeiteiAnnotator."""

#----------------------- Logging configuration utilities -----------------------#
#                                                                               #
#   setup_logging(log_level=logging.INFO, log_file=None)                        #
#   get_logger(name) -> logging.Logger                                          #
#-------------------------------------------------------------------------------#

import logging
import sys
from pathlib import Path


def setup_logging(log_level=logging.INFO, log_file=None):
    """
    Configure logging for the application.

    Args:
        log_level: Logging level (default: INFO)
        log_file: Optional path to log file
    """
    handlers = [logging.StreamHandler(sys.stdout)]

    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_path))

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=handlers,
    )

    # Reduce verbosity of some libraries
    logging.getLogger("librosa").setLevel(logging.WARNING)
    logging.getLogger("soundfile").setLevel(logging.WARNING)


def get_logger(name):
    """Get a logger instance for the given name."""
    return logging.getLogger(name)

