"""
日志配置模块
设置应用程序的日志记录功能
"""

import logging
import logging.handlers
from pathlib import Path
from typing import Optional
from .config import Config, EnvConfig


def setup_logger(
    name: str = "automation_recording_system",
    log_file: Optional[Path] = None,
    log_level: Optional[str] = None,
    console_output: bool = True
) -> logging.Logger:
    """
    设置日志记录器
    
    Args:
        name: 日志记录器名称
        log_file: 日志文件路径，如果为None则使用默认路径
        log_level: 日志级别，如果为None则从环境变量获取
        console_output: 是否输出到控制台
    
    Returns:
        配置好的日志记录器
    """
    # 获取日志级别
    if log_level is None:
        log_level = EnvConfig.get_log_level()
    
    # 获取日志文件路径
    if log_file is None:
        log_file = Config.get_log_file_path()
    
    # 确保日志目录存在
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    # 创建日志记录器
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level))
    
    # 清除现有的处理器
    logger.handlers.clear()
    
    # 创建格式化器
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 文件处理器（带轮转）
    file_handler = logging.handlers.RotatingFileHandler(
        filename=log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # 控制台处理器
    if console_output:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    return logger


def get_logger(name: str = "automation_recording_system") -> logging.Logger:
    """
    获取已配置的日志记录器
    
    Args:
        name: 日志记录器名称
    
    Returns:
        日志记录器实例
    """
    logger = logging.getLogger(name)
    
    # 如果日志记录器还没有处理器，则进行初始化
    if not logger.handlers:
        return setup_logger(name)
    
    return logger


class LoggerMixin:
    """日志记录器混入类，为其他类提供日志功能"""
    
    @property
    def logger(self) -> logging.Logger:
        """获取当前类的日志记录器"""
        class_name = self.__class__.__name__
        logger_name = f"automation_recording_system.{class_name}"
        return get_logger(logger_name)