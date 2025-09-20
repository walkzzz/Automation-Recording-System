"""
数据访问层测试
测试高级数据访问方法和业务逻辑
"""

import pytest
import tempfile
from pathlib import Path
from datetime import datetime, timedelta
import sys
import os

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from automation_recording_system.database.data_access import (
    DataAccessLayer, SessionRepository, BatchOperations, SettingsRepository
)
from automation_recording_system.database.database_manager import DatabaseManager
from automation_recording_system.models.recording_models import (
    RecordingSession, RecordedAction, ActionType, MouseButton
)
from automation_recording_system.models.user_settings import UserSettings
from automation_recording_system.utils.exceptions import DatabaseError


class TestSessionRepository:
    """测试会话仓库"""
    
    @pytest.fixture
    def temp_db(self):
        """创建临时数据库"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        
        db_manager = DatabaseManager(db_path)
        db_manager.init_database()
        
        yield SessionRepository(db_manager)
        
        # 清理
        Path(db_path).unlink(missing_ok=True)
    
    @pytest.fixture
    def sample_session(self):
        """创建示例录制会话"""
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
        
        return RecordingSession(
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
    
    def test_create_session(self, temp_db, sample_session):
        """测试创建会话"""
        session_id = temp_db.create_session(sample_session)
        assert session_id > 0
        
        # 验证会话已创建
        retrieved_session = temp_db.get_session(session_id)
        assert retrieved_session is not None
        assert retrieved_session.name == sample_session.name
    
    def test_create_session_validation(self, temp_db):
        """测试创建会话时的数据验证"""
        # 测试空名称
        invalid_session = RecordingSession(
            name="",
            created_at=datetime.now(),
            duration=60,
            action_count=0,
            script_content="# 测试",
            actions=[]
        )
        
        with pytest.raises(ValueError, match="会话名称不能为空"):
            temp_db.create_session(invalid_session)
        
        # 测试负数时长
        invalid_session.name = "测试"
        invalid_session.duration = -10
        
        with pytest.raises(ValueError, match="录制时长不能为负数"):
            temp_db.create_session(invalid_session)
        
        # 测试操作数量不匹配
        invalid_session.duration = 60
        invalid_session.action_count = 5  # 但actions列表为空
        
        with pytest.raises(ValueError, match="操作数量与实际操作列表长度不匹配"):
            temp_db.create_session(invalid_session)
    
    def test_update_session(self, temp_db, sample_session):
        """测试更新会话"""
        session_id = temp_db.create_session(sample_session)
        
        # 更新会话
        success = temp_db.update_session(
            session_id,
            name="更新后的名称",
            script_content="# 更新后的脚本"
        )
        assert success
        
        # 验证更新
        updated_session = temp_db.get_session(session_id)
        assert updated_session.name == "更新后的名称"
        assert updated_session.script_content == "# 更新后的脚本"
    
    def test_update_session_validation(self, temp_db, sample_session):
        """测试更新会话时的数据验证"""
        session_id = temp_db.create_session(sample_session)
        
        # 测试空名称更新
        with pytest.raises(ValueError, match="会话名称不能为空"):
            temp_db.update_session(session_id, name="")
        
        # 测试负数时长更新
        with pytest.raises(ValueError, match="录制时长不能为负数"):
            temp_db.update_session(session_id, duration=-10)
    
    def test_delete_session(self, temp_db, sample_session):
        """测试删除会话"""
        session_id = temp_db.create_session(sample_session)
        
        # 删除会话
        success = temp_db.delete_session(session_id, cleanup_files=False)
        assert success
        
        # 验证会话已删除
        deleted_session = temp_db.get_session(session_id)
        assert deleted_session is None
    
    def test_list_sessions(self, temp_db, sample_session):
        """测试列出会话"""
        # 创建多个会话
        session_ids = []
        for i in range(5):
            sample_session.name = f"测试会话{i}"
            sample_session.duration = 60 + i * 10
            session_id = temp_db.create_session(sample_session)
            session_ids.append(session_id)
        
        # 测试基本列表
        sessions = temp_db.list_sessions()
        assert len(sessions) == 5
        
        # 测试限制数量
        sessions = temp_db.list_sessions(limit=3)
        assert len(sessions) == 3
        
        # 测试偏移
        sessions = temp_db.list_sessions(limit=2, offset=2)
        assert len(sessions) == 2
        
        # 测试按时长排序
        sessions = temp_db.list_sessions(order_by='duration', order_desc=False)
        durations = [s['duration'] for s in sessions]
        assert durations == sorted(durations)
    
    def test_search_sessions(self, temp_db, sample_session):
        """测试搜索会话"""
        # 创建不同名称的会话
        names = ["Python脚本", "JavaScript代码", "测试用例", "Python测试"]
        session_ids = []
        
        for name in names:
            sample_session.name = name
            session_id = temp_db.create_session(sample_session)
            session_ids.append(session_id)
        
        # 搜索包含"Python"的会话
        results = temp_db.search_sessions("Python")
        assert len(results) == 2
        
        # 搜索包含"测试"的会话
        results = temp_db.search_sessions("测试")
        assert len(results) == 2
        
        # 搜索不存在的关键词
        results = temp_db.search_sessions("不存在")
        assert len(results) == 0
    
    def test_get_sessions_by_date_range(self, temp_db, sample_session):
        """测试按日期范围获取会话"""
        now = datetime.now()
        
        # 创建不同时间的会话
        dates = [
            now - timedelta(days=5),
            now - timedelta(days=3),
            now - timedelta(days=1),
            now
        ]
        
        session_ids = []
        for i, date in enumerate(dates):
            sample_session.name = f"会话{i}"
            sample_session.created_at = date
            session_id = temp_db.create_session(sample_session)
            session_ids.append(session_id)
        
        # 测试日期范围查询
        start_date = now - timedelta(days=4)
        end_date = now - timedelta(days=1)
        
        results = temp_db.get_sessions_by_date_range(start_date, end_date)
        assert len(results) == 2  # 应该包含3天前和1天前的会话
    
    def test_get_session_statistics(self, temp_db, sample_session):
        """测试获取会话统计"""
        # 空数据库的统计
        stats = temp_db.get_session_statistics()
        assert stats['total_sessions'] == 0
        assert stats['total_actions'] == 0
        
        # 创建一些会话
        for i in range(3):
            sample_session.name = f"会话{i}"
            sample_session.duration = 60 + i * 30
            sample_session.action_count = 10 + i * 5
            if i % 2 == 0:
                sample_session.video_path = f"/path/to/video{i}.mp4"
            else:
                sample_session.video_path = None
            temp_db.create_session(sample_session)
        
        # 获取统计信息
        stats = temp_db.get_session_statistics()
        assert stats['total_sessions'] == 3
        assert stats['total_actions'] == 10 + 15 + 20  # 45
        assert stats['total_duration'] == 60 + 90 + 120  # 270
        assert stats['average_duration'] == 90
        assert stats['average_actions'] == 15
        assert stats['sessions_with_video'] == 2  # 会话0和会话2
        assert stats['video_percentage'] == pytest.approx(66.67, rel=1e-2)


class TestBatchOperations:
    """测试批量操作"""
    
    @pytest.fixture
    def temp_db(self):
        """创建临时数据库"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        
        db_manager = DatabaseManager(db_path)
        db_manager.init_database()
        
        yield BatchOperations(db_manager)
        
        # 清理
        Path(db_path).unlink(missing_ok=True)
    
    @pytest.fixture
    def sample_sessions(self):
        """创建示例会话列表"""
        sessions = []
        for i in range(3):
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
                created_at=datetime.now(),
                duration=60 + i * 10,
                action_count=1,
                script_content=f"# 批量测试脚本{i}",
                actions=actions
            )
            sessions.append(session)
        
        return sessions
    
    def test_batch_create_sessions(self, temp_db, sample_sessions):
        """测试批量创建会话"""
        session_ids = temp_db.batch_create_sessions(sample_sessions)
        
        assert len(session_ids) == 3
        assert all(sid > 0 for sid in session_ids)
        
        # 验证会话已创建
        with temp_db.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM recording_sessions')
            count = cursor.fetchone()[0]
            assert count == 3
    
    def test_batch_create_empty_list(self, temp_db):
        """测试批量创建空列表"""
        session_ids = temp_db.batch_create_sessions([])
        assert session_ids == []
    
    def test_batch_delete_sessions(self, temp_db, sample_sessions):
        """测试批量删除会话"""
        # 先批量创建
        session_ids = temp_db.batch_create_sessions(sample_sessions)
        
        # 批量删除前两个
        deleted_count = temp_db.batch_delete_sessions(session_ids[:2], cleanup_files=False)
        assert deleted_count == 2
        
        # 验证删除结果
        with temp_db.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM recording_sessions')
            count = cursor.fetchone()[0]
            assert count == 1
    
    def test_batch_update_sessions(self, temp_db, sample_sessions):
        """测试批量更新会话"""
        # 先批量创建
        session_ids = temp_db.batch_create_sessions(sample_sessions)
        
        # 准备更新数据
        updates = [
            (session_ids[0], {'name': '更新后的名称0'}),
            (session_ids[1], {'name': '更新后的名称1', 'script_content': '# 更新后的脚本'}),
            (session_ids[2], {'metadata': {'updated': True}})
        ]
        
        # 批量更新
        updated_count = temp_db.batch_update_sessions(updates)
        assert updated_count == 3
        
        # 验证更新结果
        with temp_db.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT name FROM recording_sessions WHERE id = ?', (session_ids[0],))
            name = cursor.fetchone()[0]
            assert name == '更新后的名称0'
    
    def test_transaction_rollback(self, temp_db):
        """测试事务回滚"""
        # 创建一个会导致错误的操作来测试回滚
        with pytest.raises(Exception):
            with temp_db.transaction() as conn:
                cursor = conn.cursor()
                cursor.execute('INSERT INTO recording_sessions (name) VALUES (?)', ('测试',))
                # 故意引发错误
                cursor.execute('INSERT INTO invalid_table (name) VALUES (?)', ('测试',))
        
        # 验证事务已回滚
        with temp_db.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM recording_sessions')
            count = cursor.fetchone()[0]
            assert count == 0


class TestSettingsRepository:
    """测试设置仓库"""
    
    @pytest.fixture
    def temp_db(self):
        """创建临时数据库"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        
        db_manager = DatabaseManager(db_path)
        db_manager.init_database()
        
        yield SettingsRepository(db_manager)
        
        # 清理
        Path(db_path).unlink(missing_ok=True)
    
    def test_save_and_load_settings(self, temp_db):
        """测试保存和加载设置"""
        # 创建自定义设置
        settings = UserSettings()
        settings.recording.video_fps = 60
        settings.script.default_library = "selenium"
        settings.ui.theme = "dark"
        
        # 保存设置
        temp_db.save_settings(settings)
        
        # 加载设置
        loaded_settings = temp_db.load_settings()
        
        # 验证设置
        assert loaded_settings.recording.video_fps == 60
        assert loaded_settings.script.default_library == "selenium"
        assert loaded_settings.ui.theme == "dark"
    
    def test_load_default_settings(self, temp_db):
        """测试加载默认设置"""
        # 没有保存任何设置时，应该返回默认设置
        settings = temp_db.load_settings()
        
        assert settings.recording.video_fps == 30  # 默认值
        assert settings.script.default_library == "pyautogui"  # 默认值
        assert settings.ui.theme == "light"  # 默认值
    
    def test_update_setting(self, temp_db):
        """测试更新单个设置"""
        # 更新设置
        temp_db.update_setting("recording", "video_fps", 120)
        temp_db.update_setting("ui", "theme", "dark")
        
        # 验证更新
        fps = temp_db.get_setting("recording", "video_fps")
        theme = temp_db.get_setting("ui", "theme")
        
        assert fps == 120
        assert theme == "dark"
    
    def test_get_setting_with_default(self, temp_db):
        """测试获取设置时使用默认值"""
        # 获取不存在的设置
        value = temp_db.get_setting("nonexistent", "key", "default_value")
        assert value == "default_value"
    
    def test_reset_settings(self, temp_db):
        """测试重置设置"""
        # 保存一些自定义设置
        settings = UserSettings()
        settings.recording.video_fps = 120
        settings.ui.theme = "dark"
        temp_db.save_settings(settings)
        
        # 重置设置
        temp_db.reset_settings()
        
        # 验证设置已重置为默认值
        loaded_settings = temp_db.load_settings()
        assert loaded_settings.recording.video_fps == 30  # 默认值
        assert loaded_settings.ui.theme == "light"  # 默认值


class TestDataAccessLayer:
    """测试数据访问层主类"""
    
    @pytest.fixture
    def temp_dal(self):
        """创建临时数据访问层"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        
        dal = DataAccessLayer(db_path)
        
        yield dal
        
        # 清理
        dal.close()
        Path(db_path).unlink(missing_ok=True)
    
    def test_initialization(self, temp_dal):
        """测试初始化"""
        # 验证各个仓库已创建
        assert temp_dal.sessions is not None
        assert temp_dal.batch_ops is not None
        assert temp_dal.settings is not None
        
        # 验证数据库已初始化
        info = temp_dal.get_database_info()
        assert 'tables' in info
        assert 'recording_sessions' in info['tables']
    
    def test_integrated_operations(self, temp_dal):
        """测试集成操作"""
        # 创建会话
        actions = [
            RecordedAction(
                action_type=ActionType.MOUSE_CLICK,
                timestamp=1.0,
                x_coordinate=100,
                y_coordinate=200,
                button=MouseButton.LEFT
            )
        ]
        
        session = RecordingSession(
            name="集成测试会话",
            created_at=datetime.now(),
            duration=60,
            action_count=1,
            script_content="# 集成测试脚本",
            actions=actions
        )
        
        # 通过会话仓库创建
        session_id = temp_dal.sessions.create_session(session)
        assert session_id > 0
        
        # 通过设置仓库保存设置
        temp_dal.settings.update_setting("recording", "video_fps", 60)
        
        # 验证数据
        retrieved_session = temp_dal.sessions.get_session(session_id)
        assert retrieved_session.name == "集成测试会话"
        
        fps = temp_dal.settings.get_setting("recording", "video_fps")
        assert fps == 60
        
        # 获取统计信息
        stats = temp_dal.sessions.get_session_statistics()
        assert stats['total_sessions'] == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])