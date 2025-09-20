#!/usr/bin/env python3
"""
验证项目结构脚本
检查所有必要的文件和目录是否存在
"""

import os
from pathlib import Path


def check_project_structure():
    """检查项目结构"""
    print("🔍 检查项目结构...")
    
    # 必需的目录结构
    required_dirs = [
        "automation_recording_system",
        "automation_recording_system/models",
        "automation_recording_system/services", 
        "automation_recording_system/ui",
        "automation_recording_system/database",
        "automation_recording_system/utils",
        "tests"
    ]
    
    # 必需的文件
    required_files = [
        "automation_recording_system/__init__.py",
        "automation_recording_system/main.py",
        "automation_recording_system/models/__init__.py",
        "automation_recording_system/models/recording_models.py",
        "automation_recording_system/models/user_settings.py",
        "automation_recording_system/services/__init__.py",
        "automation_recording_system/services/recording_engine.py",
        "automation_recording_system/services/script_generator.py",
        "automation_recording_system/services/video_recorder.py",
        "automation_recording_system/ui/__init__.py",
        "automation_recording_system/ui/main_window.py",
        "automation_recording_system/ui/recording_panel.py",
        "automation_recording_system/ui/script_manager_panel.py",
        "automation_recording_system/database/__init__.py",
        "automation_recording_system/database/database_manager.py",
        "automation_recording_system/database/migrations.py",
        "automation_recording_system/utils/__init__.py",
        "automation_recording_system/utils/config.py",
        "automation_recording_system/utils/logger.py",
        "automation_recording_system/utils/exceptions.py",
        "requirements.txt",
        "setup.py",
        "pyproject.toml",
        "README.md",
        ".gitignore"
    ]
    
    # 检查目录
    missing_dirs = []
    for dir_path in required_dirs:
        if not Path(dir_path).exists():
            missing_dirs.append(dir_path)
        else:
            print(f"✅ 目录存在: {dir_path}")
    
    # 检查文件
    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
        else:
            print(f"✅ 文件存在: {file_path}")
    
    # 报告结果
    if missing_dirs:
        print(f"\n❌ 缺少目录: {missing_dirs}")
    
    if missing_files:
        print(f"\n❌ 缺少文件: {missing_files}")
    
    if not missing_dirs and not missing_files:
        print(f"\n🎉 项目结构完整！所有 {len(required_dirs)} 个目录和 {len(required_files)} 个文件都存在。")
        return True
    else:
        print(f"\n⚠️  项目结构不完整，缺少 {len(missing_dirs)} 个目录和 {len(missing_files)} 个文件。")
        return False


def test_imports():
    """测试核心模块导入"""
    print("\n🔍 测试模块导入...")
    
    try:
        # 测试主包
        import automation_recording_system
        print(f"✅ 主包导入成功: {automation_recording_system.__version__}")
        
        # 测试模型
        from automation_recording_system.models import RecordedAction, RecordingSession, UserSettings
        from automation_recording_system.models.recording_models import ActionType, MouseButton
        print("✅ 数据模型导入成功")
        
        # 测试服务
        from automation_recording_system.services import RecordingEngine, ScriptGenerator, VideoRecorder
        print("✅ 服务模块导入成功")
        
        # 测试数据库
        from automation_recording_system.database import DatabaseManager, run_migrations
        print("✅ 数据库模块导入成功")
        
        # 测试工具
        from automation_recording_system.utils import Config
        from automation_recording_system.utils.logger import setup_logger
        from automation_recording_system.utils.exceptions import AutomationRecordingSystemError
        print("✅ 工具模块导入成功")
        
        # 测试配置
        print(f"✅ 应用配置: {Config.APP_NAME} v{Config.APP_VERSION}")
        
        return True
        
    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False


def test_data_models():
    """测试数据模型功能"""
    print("\n🔍 测试数据模型功能...")
    
    try:
        from automation_recording_system.models.recording_models import (
            RecordedAction, RecordingSession, ActionType, MouseButton
        )
        from datetime import datetime
        
        # 创建测试操作
        action = RecordedAction(
            action_type=ActionType.MOUSE_CLICK,
            timestamp=1.0,
            x_coordinate=100,
            y_coordinate=200,
            button=MouseButton.LEFT
        )
        
        # 测试序列化
        action_dict = action.to_dict()
        restored_action = RecordedAction.from_dict(action_dict)
        
        assert restored_action.action_type == ActionType.MOUSE_CLICK
        assert restored_action.x_coordinate == 100
        
        # 创建测试会话
        session = RecordingSession(
            name="测试会话",
            created_at=datetime.now(),
            duration=60,
            action_count=1,
            script_content="# 测试脚本",
            actions=[action]
        )
        
        session.add_action(action)
        assert session.action_count == 2
        
        print("✅ 数据模型功能测试通过")
        return True
        
    except Exception as e:
        print(f"❌ 数据模型测试失败: {e}")
        return False


if __name__ == "__main__":
    print("🚀 自动化操作录制系统 - 项目结构验证")
    print("=" * 50)
    
    # 检查项目结构
    structure_ok = check_project_structure()
    
    # 测试导入
    imports_ok = test_imports()
    
    # 测试数据模型
    models_ok = test_data_models()
    
    # 总结
    print("\n" + "=" * 50)
    if structure_ok and imports_ok and models_ok:
        print("🎉 所有检查通过！项目结构和核心接口设置完成。")
        exit(0)
    else:
        print("❌ 部分检查失败，请检查上述错误信息。")
        exit(1)