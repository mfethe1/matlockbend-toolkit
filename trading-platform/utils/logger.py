import logging
import os
import sys
from logging.handlers import RotatingFileHandler

def setup_logger(name="trading", log_file=None, level=logging.INFO):
    """
    Sets up a logger with console and rotating file handlers.
    
    Args:
        name (str): Logger name.
        log_file (str, optional): Path to log file. If None, defaults to trading/logs/trading_activity.log.
        level (int): Logging level.
        
    Returns:
        logging.Logger: Configured logger.
    """
    
    # Default log file path relative to this file if not provided
    if log_file is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        log_dir = os.path.join(base_dir, "logs")
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, "trading_activity.log")
        
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Avoid duplicate handlers if logger is already configured
    if logger.handlers:
        return logger
        
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # File Handler (Rotating)
    # 10MB max size, keep 5 backups
    file_handler = RotatingFileHandler(log_file, maxBytes=10*1024*1024, backupCount=5)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger
