"""
应用程序主入口点
"""

import sys
import argparse
from pathlib import Path
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTranslator, QLocale

from .utils.config import Config
from .utils.logger import setup_logger
from .utils.exceptions import AutomationRecordingSystemError
from .ui.main_window import MainWindow


def setup_application() -> QApplication:
    """设置应用程序"""
    app = QApplication(sys.argv)
    app.setApplicationName(Config.APP_NAME)
    app.setApplicationVersion(Config.APP_VERSION)
    app.setOrganizationName("Automation Recording System Team")
    
    return app


def setup_translations(app: QApplication) -> None:
    """设置国际化翻译"""
    translator = QTranslator()
    locale = QLocale.system().name()
    
    # 尝试加载翻译文件
    translations_dir = Path(__file__).parent / "translations"
    if translations_dir.exists():
        translation_file = translations_dir / f"app_{locale}.qm"
        if translation_file.exists():
            translator.load(str(translation_file))
            app.installTranslator(translator)


def parse_arguments() -> argparse.Namespace:
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="自动化操作录制系统",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version=f"{Config.APP_NAME} {Config.APP_VERSION}"
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用调试模式"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="设置日志级别"
    )
    
    parser.add_argument(
        "--data-dir",
        type=Path,
        help="指定数据目录路径"
    )
    
    parser.add_argument(
        "--no-gui",
        action="store_true",
        help="无GUI模式（仅用于测试）"
    )
    
    return parser.parse_args()


def main() -> int:
    """主函数"""
    try:
        # 解析命令行参数
        args = parse_arguments()
        
        # 设置环境变量
        if args.debug:
            import os
            os.environ["DEBUG"] = "true"
        
        if args.data_dir:
            import os
            os.environ["ARS_DATA_DIR"] = str(args.data_dir)
        
        if args.log_level:
            import os
            os.environ["ARS_LOG_LEVEL"] = args.log_level
        
        # 确保必要的目录存在
        Config.ensure_directories()
        
        # 设置日志
        logger = setup_logger(log_level=args.log_level)
        logger.info(f"启动 {Config.APP_NAME} v{Config.APP_VERSION}")
        
        # 无GUI模式
        if args.no_gui:
            logger.info("运行在无GUI模式")
            # 这里可以添加命令行接口的逻辑
            return 0
        
        # 创建应用程序
        app = setup_application()
        
        # 设置翻译
        setup_translations(app)
        
        # 创建主窗口
        main_window = MainWindow()
        main_window.show()
        
        logger.info("应用程序启动完成")
        
        # 运行应用程序
        return app.exec()
        
    except AutomationRecordingSystemError as e:
        print(f"应用程序错误: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("应用程序被用户中断", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"未预期的错误: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())