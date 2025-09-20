#!/usr/bin/env python3
"""
数据库功能验证脚本
测试数据库管理器和迁移功能的基本操作
"""

import tempfile
import sqlite3
from pathlib import Path
from datetime import datetime

from automation_recording_system.database.database_manager import DatabaseManager
from automation_recording_system.database.migrations import run_migrations, get_migration_status
from automation_recording_system.models.recording_models import (
    RecordingSession, RecordedAction, ActionType, MouseButton
)


def test_database_manager():
    """测试数据库管理器基本功能"""
    print("🔍 测试数据库管理器...")
    
    # 创建临时数据库
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    try:
        # 初始化数据库管理器
        db_manager = DatabaseManager(db_path)
        db_manager.init_database()
        print("✅ 数据库初始化成功")
        
        # 创建测试数据
        actions = [
            RecordedAction(
                action_type=ActionType.MOUSE_CLICK,
                timestamp=1.0,
                x_coordinate=100,
                y_coordinate=200,
                button=MouseButton.LEFT
            ),
            RecordedAction(
                action_type=ActionType.KEY_PRESS,
                timestamp=2.0,
                key_code="a",
                key_char="a"
            )
        ]
        
        session = RecordingSession(
            name="测试会话",
            created_at=datetime.now(),
            duration=60,
            action_count=2,
            script_content="# 测试脚本\nprint('Hello')",
            actions=actions,
            video_path="/path/to/video.mp4",
            screenshots_path="/path/to/screenshots",
            metadata={"test": "data"}
        )
        
        # 保存会话
        session_id = db_manager.save_recording_session(session)
        print(f"✅ 录制会话保存成功，ID: {session_id}")
        
        # 获取会话
        retrieved_session = db_manager.get_session_by_id(session_id)
        assert retrieved_session is not None
        assert retrieved_session.name == session.name
        assert len(retrieved_session.actions) == 2
        print("✅ 录制会话获取成功")
        
        # 获取所有会话
        all_sessions = db_manager.get_all_sessions()
        assert len(all_sessions) == 1
        print("✅ 获取所有会话成功")
        
        # 测试用户设置
        db_manager.save_user_setting("test_key", {"value": 123})
        setting_value = db_manager.get_user_setting("test_key")
        assert setting_value == {"value": 123}
        print("✅ 用户设置功能正常")
        
        # 获取数据库信息
        db_info = db_manager.get_database_info()
        assert 'database_path' in db_info
        assert 'table_counts' in db_info
        print("✅ 数据库信息获取成功")
        
        # 更新会话
        success = db_manager.update_session(session_id, name="更新后的名称")
        assert success
        updated_session = db_manager.get_session_by_id(session_id)
        assert updated_session.name == "更新后的名称"
        print("✅ 会话更新成功")
        
        # 删除会话
        success = db_manager.delete_session(session_id)
        assert success
        deleted_session = db_manager.get_session_by_id(session_id)
        assert deleted_session is None
        print("✅ 会话删除成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 数据库管理器测试失败: {e}")
        return False
        
    finally:
        # 清理临时文件
        Path(db_path).unlink(missing_ok=True)


def test_database_migrations():
    """测试数据库迁移功能"""
    print("\n🔍 测试数据库迁移...")
    
    # 创建临时数据库
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    try:
        # 创建数据库连接
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        
        # 运行迁移
        run_migrations(conn, target_version=1)
        print("✅ 数据库迁移执行成功")
        
        # 检查迁移状态
        status = get_migration_status(conn)
        assert status['current_version'] == 1
        assert len(status['applied_migrations']) == 1
        print("✅ 迁移状态检查成功")
        
        # 检查表是否创建
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        expected_tables = ['recording_sessions', 'recorded_actions', 'user_settings', 'schema_migrations']
        for table in expected_tables:
            assert table in tables
        print("✅ 数据库表结构验证成功")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ 数据库迁移测试失败: {e}")
        return False
        
    finally:
        # 清理临时文件
        Path(db_path).unlink(missing_ok=True)


def test_database_integration():
    """测试数据库集成功能"""
    print("\n🔍 测试数据库集成功能...")
    
    # 创建临时数据库
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    try:
        # 使用数据库管理器初始化（包含迁移）
        db_manager = DatabaseManager(db_path)
        db_manager.init_database()
        
        # 验证迁移表是否存在
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='schema_migrations'")
            migration_table_exists = cursor.fetchone() is not None
        
        if migration_table_exists:
            print("✅ 迁移表已创建")
        else:
            print("ℹ️  迁移表未创建（使用直接初始化）")
        
        # 测试完整的数据流程
        actions = [
            RecordedAction(
                action_type=ActionType.MOUSE_MOVE,
                timestamp=0.5,
                x_coordinate=50,
                y_coordinate=100
            ),
            RecordedAction(
                action_type=ActionType.MOUSE_CLICK,
                timestamp=1.0,
                x_coordinate=100,
                y_coordinate=200,
                button=MouseButton.LEFT
            ),
            RecordedAction(
                action_type=ActionType.KEY_PRESS,
                timestamp=2.0,
                key_code="Enter",
                modifiers={"ctrl": False, "shift": False, "alt": False}
            )
        ]
        
        session = RecordingSession(
            name="集成测试会话",
            created_at=datetime.now(),
            duration=120,
            action_count=3,
            script_content="# 集成测试脚本\nimport pyautogui\npyautogui.click(100, 200)",
            actions=actions,
            metadata={"test_type": "integration", "version": "1.0"}
        )
        
        # 保存并验证完整数据
        session_id = db_manager.save_recording_session(session)
        retrieved_session = db_manager.get_session_by_id(session_id)
        
        # 验证所有数据完整性
        assert retrieved_session.name == session.name
        assert retrieved_session.duration == session.duration
        assert len(retrieved_session.actions) == 3
        assert retrieved_session.metadata["test_type"] == "integration"
        
        # 验证操作数据
        mouse_click_action = next(
            (a for a in retrieved_session.actions if a.action_type == ActionType.MOUSE_CLICK), 
            None
        )
        assert mouse_click_action is not None
        assert mouse_click_action.button == MouseButton.LEFT
        assert mouse_click_action.x_coordinate == 100
        
        key_press_action = next(
            (a for a in retrieved_session.actions if a.action_type == ActionType.KEY_PRESS), 
            None
        )
        assert key_press_action is not None
        assert key_press_action.key_code == "Enter"
        assert key_press_action.modifiers["ctrl"] is False
        
        print("✅ 数据库集成测试成功")
        return True
        
    except Exception as e:
        print(f"❌ 数据库集成测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # 清理临时文件
        Path(db_path).unlink(missing_ok=True)


def main():
    """主测试函数"""
    print("🚀 数据库功能验证测试")
    print("=" * 50)
    
    # 运行所有测试
    tests = [
        test_database_manager,
        test_database_migrations,
        test_database_integration
    ]
    
    results = []
    for test in tests:
        results.append(test())
    
    # 总结结果
    print("\n" + "=" * 50)
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"🎉 所有测试通过！({passed}/{total})")
        print("✅ 数据库管理器和表结构创建完成")
        return 0
    else:
        print(f"❌ 部分测试失败 ({passed}/{total})")
        return 1


if __name__ == "__main__":
    exit(main())