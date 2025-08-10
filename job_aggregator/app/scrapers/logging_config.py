"""
Logging configuration for job scrapers.
Provides consistent logging setup across all scraper modules.
"""

import logging
import sys
from typing import Optional


def setup_logging(
    level: int = logging.INFO,
    log_file: Optional[str] = None,
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
) -> None:
    """
    Setup logging configuration for scrapers.
    
    Args:
        level: Logging level (default: INFO)
        log_file: Optional log file path
        log_format: Log message format
    """
    # Create formatter
    formatter = logging.Formatter(log_format)
    
    # Setup root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (if specified)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    # Set specific logger levels for scrapers
    scrapers_logger = logging.getLogger('job_aggregator.app.scrapers')
    scrapers_logger.setLevel(level)
    
    # Prevent propagation to avoid duplicate logs
    scrapers_logger.propagate = False
    
    # Add handlers to scrapers logger
    scrapers_logger.addHandler(console_handler)
    if log_file:
        scrapers_logger.addHandler(file_handler)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the given name.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)


# Default logging setup
if __name__ == "__main__":
    setup_logging() 