#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AutoKMR 应用程序主入口点
"""

import sys
import argparse
from .utils.config import Config
from .utils.logger import setup_logger


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="AutoKMR 自动化录制系统")
    parser.add_argument('--mode', choices=['web', 'cli'], default='web', 
                       help='运行模式: web(默认) 或 cli')
    parser.add_argument('--host', default='127.0.0.1', help='Web服务器地址')
    parser.add_argument('--port', type=int, default=5000, help='Web服务器端口')
    parser.add_argument('--debug', action='store_true', help='启用调试模式')
    
    args = parser.parse_args()
    
    # 确保必要的目录存在
    Config.ensure_directories()
    
    # 设置日志
    logger = setup_logger()
    logger.info(f"启动 {Config.APP_NAME} v{Config.APP_VERSION}")
    
    if args.mode == 'web':
        # Web模式
        from .web.app import AutoKMRWebApp
        
        logger.info(f"启动Web模式，访问地址: http://{args.host}:{args.port}")
        
        web_app = AutoKMRWebApp()
        web_app.run(host=args.host, port=args.port, debug=args.debug)
        
    elif args.mode == 'cli':
        # CLI模式（简单实现）
        logger.info("启动CLI模式")
        print(f"AutoKMR v{Config.APP_VERSION} - CLI模式")
        print("请使用 --mode web 来启动Web界面")
        return 0
    
    return 0


if __name__ == "__main__":
    sys.exit(main())