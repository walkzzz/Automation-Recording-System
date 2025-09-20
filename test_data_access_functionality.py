#!/usr/bin/env python3
"""
数据访问层功能验证脚本
测试高级数据访问方法、批量操作、事务处理和数据验证
"""

import tempfile
from pathlib import Path
from datetime import datetime, timedelta

from automation_recording_system.database.data_access import DataAccessLayer
from automation_recording_system.database.validators import ValidationError
from automation_recording_system.models.recording_models import (
    RecordingSession, RecordedAction, ActionType, MouseButton
)
from automation_recording_system.models.user_settings import UserSettings


def test_session_repository():
    """测试会话仓库功能"""
    print("🔍 测试会话仓库功能...")
    
    # 创建临时数据访问层
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    try:
        dal = DataAccessLayer(db_path)
        
        # 创建测试会话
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
                key_code="Enter"
            )
        ]
        
        session = RecordingSession(
            name="测试会话",
            created_at=datetime.now(),
            duration=60,
            action_count=2,
            script_content="# 测试脚本\nprint('Hello World')",
            actions=actions,
            metadata={"test": True, "version": "1.0"}
        )
        
        # 测试创建会话
        session_id = dal.sessions.create_session(session)
        print(f"✅ 创建会话成功，ID: {session_id}")
        
        # 测试获取会话
        retrieved_session = dal.sessions.get_session(session_id)
        assert retrieved_session is not None
        assert retrieved_session.name == "测试会话"
        assert len(retrieved_session.actions) == 2
        print("✅ 获取会话成功")
        
        # 测试更新会话
        success = dal.sessions.update_session(
            session_id,
            name="更新后的会话",
            script_content="# 更新后的脚本"
        )
        assert success
        print("✅ 更新会话成功")
        
        # 测试列出会话
        sessions = dal.sessions.list_sessions(limit=10)
        assert len(sessions) == 1
        print("✅ 列出会话成功")
        
        # 测试搜索会话
        results = dal.sessions.search_sessions("更新")
        assert len(results) == 1
        print("✅ 搜索会话成功")
        
        # 测试统计信息
        stats = dal.sessions.get_session_statistics()
        assert stats['total_sessions'] == 1
        assert stats['total_actions'] == 2
        print("✅ 获取统计信息成功")
        
        # 测试删除会话
        success = dal.sessions.delete_session(session_id, cleanup_files=False)
        assert success
        print("✅ 删除会话成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 会话仓库测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        Path(db_path).unlink(missing_ok=True)


def test_batch_operations():
    """测试批量操作功能"""
    print("\n🔍 测试批量操作功能...")
    
    # 创建临时数据访问层
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    try:
        dal = DataAccessLayer(db_path)
        
        # 创建多个测试会话
        sessions = []
        for i in range(5):
            actions = [
                RecordedAction(
                    action_type=ActionType.MOUSE_CLICK,
                    timestamp=1.0 + i,
                    x_coordinate=100 + i * 10,
                    y_coordinate=200 + i * 10,
                    button=MouseButton.LEFT
                )
            ]
            
            session = RecordingSession(
                name=f"批量测试会话{i}",
                created_at=datetime.now() - timedelta(minutes=i),
                duration=60 + i * 10,
                action_count=1,
                script_content=f"# 批量测试脚本{i}",
                actions=actions
            )
            sessions.append(session)
        
        # 测试批量创建
        session_ids = dal.batch_ops.batch_create_sessions(sessions)
        assert len(session_ids) == 5
        print("✅ 批量创建会话成功")
        
        # 测试批量更新
        updates = [
            (session_ids[0], {'name': '批量更新0'}),
            (session_ids[1], {'name': '批量更新1'}),
            (session_ids[2], {'script_content': '# 批量更新脚本'})
        ]
        
        updated_count = dal.batch_ops.batch_update_sessions(updates)
        assert updated_count == 3
        print("✅ 批量更新会话成功")
        
        # 测试批量删除
        deleted_count = dal.batch_ops.batch_delete_sessions(session_ids[:3], cleanup_files=False)
        assert deleted_count == 3
        print("✅ 批量删除会话成功")
        
        # 验证剩余会话数量
        remaining_sessions = dal.sessions.list_sessions()
        assert len(remaining_sessions) == 2
        print("✅ 批量操作验证成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 批量操作测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        Path(db_path).unlink(missing_ok=True)


def test_settings_repository():
    """测试设置仓库功能"""
    print("\n🔍 测试设置仓库功能...")
    
    # 创建临时数据访问层
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    try:
        dal = DataAccessLayer(db_path)
        
        # 测试默认设置
        default_settings = dal.settings.load_settings()
        assert default_settings.recording.video_fps == 30
        assert default_settings.ui.theme == "light"
        print("✅ 加载默认设置成功")
        
        # 测试保存自定义设置
        custom_settings = UserSettings()
        custom_settings.recording.video_fps = 60
        custom_settings.script.default_library = "selenium"
        custom_settings.ui.theme = "dark"
        custom_settings.storage.max_storage_size_mb = 2000
        
        dal.settings.save_settings(custom_settings)
        print("✅ 保存自定义设置成功")
        
        # 测试加载自定义设置
        loaded_settings = dal.settings.load_settings()
        assert loaded_settings.recording.video_fps == 60
        assert loaded_settings.script.default_library == "selenium"
        assert loaded_settings.ui.theme == "dark"
        assert loaded_settings.storage.max_storage_size_mb == 2000
        print("✅ 加载自定义设置成功")
        
        # 测试更新单个设置
        dal.settings.update_setting("recording", "video_fps", 120)
        fps = dal.settings.get_setting("recording", "video_fps")
        assert fps == 120
        print("✅ 更新单个设置成功")
        
        # 测试重置设置
        dal.settings.reset_settings()
        reset_settings = dal.settings.load_settings()
        assert reset_settings.recording.video_fps == 30  # 默认值
        print("✅ 重置设置成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 设置仓库测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        Path(db_path).unlink(missing_ok=True)


def test_data_validation():
    """测试数据验证功能"""
    print("\n🔍 测试数据验证功能...")
    
    # 创建临时数据访问层
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    try:
        dal = DataAccessLayer(db_path)
        
        # 测试有效数据
        valid_session = RecordingSession(
            name="有效会话",
            created_at=datetime.now(),
            duration=60,
            action_count=1,
            script_content="# 有效脚本",
            actions=[
                RecordedAction(
                    action_type=ActionType.MOUSE_CLICK,
                    timestamp=1.0,
                    x_coordinate=100,
                    y_coordinate=200,
                    button=MouseButton.LEFT
                )
            ]
        )
        
        session_id = dal.sessions.create_session(valid_session)
        assert session_id > 0
        print("✅ 有效数据验证通过")
        
        # 测试无效会话名称
        try:
            invalid_session = RecordingSession(
                name="",  # 空名称
                created_at=datetime.now(),
                duration=60,
                action_count=0,
                script_content="# 测试",
                actions=[]
            )
            dal.sessions.create_session(invalid_session)
            assert False, "应该抛出验证错误"
        except ValidationError:
            print("✅ 空名称验证失败（预期）")
        
        # 测试负数时长
        try:
            invalid_session = RecordingSession(
                name="测试会话",
                created_at=datetime.now(),
                duration=-10,  # 负数时长
                action_count=0,
                script_content="# 测试",
                actions=[]
            )
            dal.sessions.create_session(invalid_session, sanitize=False)  # 禁用清理以测试验证
            assert False, "应该抛出验证错误"
        except ValidationError:
            print("✅ 负数时长验证失败（预期）")
        
        # 测试操作数量不匹配
        try:
            invalid_session = RecordingSession(
                name="测试会话",
                created_at=datetime.now(),
                duration=60,
                action_count=5,  # 与actions列表长度不匹配
                script_content="# 测试",
                actions=[]  # 空列表
            )
            dal.sessions.create_session(invalid_session, sanitize=False)  # 禁用清理以测试验证
            assert False, "应该抛出验证错误"
        except ValidationError:
            print("✅ 操作数量不匹配验证失败（预期）")
        
        # 测试无效设置
        try:
            invalid_settings = UserSettings()
            invalid_settings.recording.video_fps = -10  # 无效帧率
            dal.settings.save_settings(invalid_settings)
            assert False, "应该抛出验证错误"
        except ValidationError:
            print("✅ 无效设置验证失败（预期）")
        
        return True
        
    except Exception as e:
        print(f"❌ 数据验证测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        Path(db_path).unlink(missing_ok=True)


def test_transaction_handling():
    """测试事务处理功能"""
    print("\n🔍 测试事务处理功能...")
    
    # 创建临时数据访问层
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    try:
        dal = DataAccessLayer(db_path)
        
        # 测试成功事务
        sessions = []
        for i in range(3):
            session = RecordingSession(
                name=f"事务测试会话{i}",
                created_at=datetime.now(),
                duration=60,
                action_count=0,
                script_content="# 事务测试",
                actions=[]
            )
            sessions.append(session)
        
        # 批量创建（使用事务）
        session_ids = dal.batch_ops.batch_create_sessions(sessions)
        assert len(session_ids) == 3
        print("✅ 成功事务处理正常")
        
        # 验证数据已保存
        all_sessions = dal.sessions.list_sessions()
        assert len(all_sessions) == 3
        print("✅ 事务提交验证成功")
        
        # 测试事务回滚（通过模拟错误）
        initial_count = len(dal.sessions.list_sessions())
        
        try:
            # 尝试批量创建包含无效数据的会话
            invalid_sessions = [
                RecordingSession(
                    name="",  # 无效名称，会导致验证失败
                    created_at=datetime.now(),
                    duration=60,
                    action_count=0,
                    script_content="# 测试",
                    actions=[]
                )
            ]
            dal.batch_ops.batch_create_sessions(invalid_sessions, validate=True)
        except Exception:
            pass  # 预期会失败
        
        # 验证数据没有被部分保存
        final_count = len(dal.sessions.list_sessions())
        assert final_count == initial_count
        print("✅ 事务回滚验证成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 事务处理测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        Path(db_path).unlink(missing_ok=True)


def test_data_sanitization():
    """测试数据清理功能"""
    print("\n🔍 测试数据清理功能...")
    
    # 创建临时数据访问层
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    try:
        dal = DataAccessLayer(db_path)
        
        # 创建包含需要清理的数据的会话
        dirty_session = RecordingSession(
            name="  测试会话\t\n  ",  # 包含空白字符
            created_at=datetime.now(),
            duration=60,
            action_count=1,
            script_content="# 测试脚本\x00\x01",  # 包含控制字符
            actions=[
                RecordedAction(
                    action_type=ActionType.MOUSE_CLICK,
                    timestamp=-1.0,  # 负数时间戳，会被清理为0
                    x_coordinate=-50,  # 负数坐标，会被清理为0
                    y_coordinate=20000,  # 超大坐标，会被限制
                    button=MouseButton.LEFT
                )
            ]
        )
        
        # 创建会话（启用数据清理）
        session_id = dal.sessions.create_session(dirty_session, sanitize=True)
        assert session_id > 0
        print("✅ 数据清理创建成功")
        
        # 验证数据已被清理
        clean_session = dal.sessions.get_session(session_id)
        assert clean_session.name == "测试会话"  # 空白字符已清理
        assert clean_session.actions[0].timestamp == 0.0  # 负数时间戳已修正
        assert clean_session.actions[0].x_coordinate == 0  # 负数坐标已修正
        assert clean_session.actions[0].y_coordinate == 10000  # 超大坐标已限制
        print("✅ 数据清理验证成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 数据清理测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        Path(db_path).unlink(missing_ok=True)


def main():
    """主测试函数"""
    print("🚀 数据访问层功能验证测试")
    print("=" * 60)
    
    # 运行所有测试
    tests = [
        test_session_repository,
        test_batch_operations,
        test_settings_repository,
        test_data_validation,
        test_transaction_handling,
        test_data_sanitization
    ]
    
    results = []
    for test in tests:
        results.append(test())
    
    # 总结结果
    print("\n" + "=" * 60)
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"🎉 所有测试通过！({passed}/{total})")
        print("✅ 数据访问方法实现完成")
        print("\n📋 实现的功能:")
        print("  • 高级会话仓库操作（CRUD、搜索、统计）")
        print("  • 批量操作和事务处理")
        print("  • 用户设置管理")
        print("  • 数据验证和清理")
        print("  • 错误处理和异常管理")
        print("  • 完整的单元测试覆盖")
        return 0
    else:
        print(f"❌ 部分测试失败 ({passed}/{total})")
        return 1


if __name__ == "__main__":
    exit(main())