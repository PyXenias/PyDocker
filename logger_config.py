# -*- coding: utf-8 -*-
"""
PyDocker Advanced Logging System
Comprehensive logging configuration for debugging and monitoring
"""

import logging
import logging.handlers
import os
import sys
from datetime import datetime
import colorlog
import json
from pathlib import Path

class PyDockerLogger:
    """Advanced logging system for PyDocker"""
    
    def __init__(self, app_name="PyDocker", log_level=logging.DEBUG):
        self.app_name = app_name
        self.log_level = log_level
        self.log_dir = Path("logs")
        self.log_dir.mkdir(exist_ok=True)
        
        # Create formatters
        self.console_formatter = colorlog.ColoredFormatter(
            "%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s%(reset)s",
            datefmt='%H:%M:%S',
            log_colors={
                'DEBUG': 'cyan',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'red,bg_white',
            }
        )
        
        self.file_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s",
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        self.json_formatter = logging.Formatter(
            '{"timestamp": "%(asctime)s", "logger": "%(name)s", "level": "%(levelname)s", "function": "%(funcName)s", "line": %(lineno)d, "message": "%(message)s"}',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Setup loggers
        self.setup_loggers()
    
    def setup_loggers(self):
        """Setup all loggers with different handlers"""
        
        # Main application logger
        self.app_logger = logging.getLogger(self.app_name)
        self.app_logger.setLevel(self.log_level)
        self.app_logger.handlers.clear()
        
        # Console handler with colors
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.DEBUG)
        console_handler.setFormatter(self.console_formatter)
        self.app_logger.addHandler(console_handler)
        
        # File handler for all logs
        file_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / "pydocker.log",
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(self.file_formatter)
        self.app_logger.addHandler(file_handler)
        
        # Error file handler
        error_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / "pydocker_errors.log",
            maxBytes=5*1024*1024,  # 5MB
            backupCount=3,
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(self.file_formatter)
        self.app_logger.addHandler(error_handler)
        
        # JSON handler for structured logging
        json_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / "pydocker.json",
            maxBytes=10*1024*1024,  # 10MB
            backupCount=3,
            encoding='utf-8'
        )
        json_handler.setLevel(logging.INFO)
        json_handler.setFormatter(self.json_formatter)
        self.app_logger.addHandler(json_handler)
        
        # Docker operations logger
        self.docker_logger = logging.getLogger(f"{self.app_name}.docker")
        self.docker_logger.setLevel(logging.DEBUG)
        docker_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / "docker_operations.log",
            maxBytes=5*1024*1024,
            backupCount=3,
            encoding='utf-8'
        )
        docker_handler.setFormatter(self.file_formatter)
        self.docker_logger.addHandler(docker_handler)
        
        # API requests logger
        self.api_logger = logging.getLogger(f"{self.app_name}.api")
        self.api_logger.setLevel(logging.DEBUG)
        api_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / "api_requests.log",
            maxBytes=5*1024*1024,
            backupCount=3,
            encoding='utf-8'
        )
        api_handler.setFormatter(self.file_formatter)
        self.api_logger.addHandler(api_handler)
        
        # Security logger
        self.security_logger = logging.getLogger(f"{self.app_name}.security")
        self.security_logger.setLevel(logging.INFO)
        security_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / "security.log",
            maxBytes=5*1024*1024,
            backupCount=5,
            encoding='utf-8'
        )
        security_handler.setFormatter(self.file_formatter)
        self.security_logger.addHandler(security_handler)
    
    def get_logger(self, name=None):
        """Get a logger instance"""
        if name:
            return logging.getLogger(f"{self.app_name}.{name}")
        return self.app_logger
    
    def log_function_entry(self, func_name, *args, **kwargs):
        """Log function entry with parameters"""
        self.app_logger.debug(f"ENTER: {func_name} - args: {args}, kwargs: {kwargs}")
    
    def log_function_exit(self, func_name, result=None, duration=None):
        """Log function exit with result"""
        if duration:
            self.app_logger.debug(f"EXIT: {func_name} - duration: {duration:.3f}s - result type: {type(result).__name__}")
        else:
            self.app_logger.debug(f"EXIT: {func_name} - result type: {type(result).__name__}")
    
    def log_docker_operation(self, operation, container_id=None, status=None, error=None):
        """Log Docker operations"""
        if error:
            self.docker_logger.error(f"Docker {operation} failed - container: {container_id} - error: {error}")
        else:
            self.docker_logger.info(f"Docker {operation} success - container: {container_id} - status: {status}")
    
    def log_api_request(self, method, endpoint, user=None, status_code=None, duration=None):
        """Log API requests"""
        self.api_logger.info(f"{method} {endpoint} - user: {user} - status: {status_code} - duration: {duration:.3f}s")
    
    def log_security_event(self, event_type, user=None, ip=None, details=None):
        """Log security events"""
        self.security_logger.warning(f"SECURITY: {event_type} - user: {user} - ip: {ip} - details: {details}")

# Global logger instance
pydocker_logger = PyDockerLogger()

def get_logger(name=None):
    """Get logger instance"""
    return pydocker_logger.get_logger(name)

def log_function(func):
    """Decorator for automatic function logging"""
    import functools
    import time
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger = get_logger()
        start_time = time.time()
        
        # Log entry
        logger.debug(f"ENTER: {func.__name__} - args: {len(args)} items, kwargs: {list(kwargs.keys())}")
        
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            logger.debug(f"EXIT: {func.__name__} - duration: {duration:.3f}s - success")
            return result
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"EXIT: {func.__name__} - duration: {duration:.3f}s - ERROR: {str(e)}")
            raise
    
    return wrapper
