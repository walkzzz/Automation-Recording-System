"""
数据库模块测试
测试数据库管理器和迁移功能
"""

import pytest
import tempfile
import sqlite3
from pathlib import Path
from datetime import datetime
import sys
import os

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from automation_recording_system.database.database_manager import DatabaseManager
from automation_recording_system.database.migrations import (
    run_migrations, get_migration_status, MigrationManager, InitialMigration
)
from automation_recording_system.models.recording_models import (
    RecordingSession, RecordedAction, ActionType, MouseButton
)
from automation_recording_system.utils.exceptions import DatabaseError


class TestDatabaseManager:
    """测试数据库管理器"""
    
    @pytest.fixture
    def temp_db(self):
        """创建临时数据库"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        
        db_manager = DatabaseManager(db_path)
        db_manager.init_database()
        
        yield db_manager
        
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
        
        return session
    
    def test_database_initialization(self, temp_db):
        """测试数据库初始化"""
        # 检查数据库文件是否存在
        assert temp_db.db_path.exists()
        
        # 检查表是否创建
        with temp_db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            expected_tables = ['recording_sessions', 'recorded_actions', 'user_settings']
            for table in expected_tables:
                assert table in tables
    
    def test_save_and_get_session(self, temp_db, sample_session):
        """测试保存和获取录制会话"""
        # 保存会话
        session_id = temp_db.save_recording_session(sample_session)
        assert session_id > 0
        
        # 获取会话
        retrieved_session = temp_db.get_session_by_id(session_id)
        assert retrieved_session is not None
        assert retrieved_session.name == sample_session.name
        assert retrieved_session.duration == sample_session.duration
        assert retrieved_session.action_count == sample_session.action_count
        assert len(retrieved_session.actions) == 2
        
        # 检查操作详情
        first_action = retrieved_session.actions[0]
        assert first_action.action_type == ActionType.MOUSE_CLICK
        assert first_action.x_coordinate == 100
        assert first_action.y_coordinate == 200
        assert first_action.button == MouseButton.LEFT
    
    def test_get_all_sessions(self, temp_db, sample_session):
        """测试获取所有会话"""
        # 保存多个会话
        session1_id = temp_db.save_recording_session(sample_session)
        
        sample_session.name = "测试会话2"
        session2_id = temp_db.save_recording_session(sample_session)
        
        # 获取所有会话
        all_sessions = temp_db.get_all_sessions()
        assert len(all_sessions) == 2
        
        # 检查会话ID
        session_ids = [s.id for s in all_sessions]
        assert session1_id in session_ids
        assert session2_id in session_ids
    
    def test_get_sessions_summary(self, temp_db, sample_session):
        """测试获取会话摘要"""
        # 保存会话
        session_id = temp_db.save_recording_session(sample_session)
        
        # 获取摘要
        summaries = temp_db.get_sessions_summary()
        assert len(summaries) == 1
        
        summary = summaries[0]
        assert summary['id'] == session_id
        assert summary['name'] == sample_session.name
        assert summary['duration'] == sample_session.duration
        assert summary['action_count'] == sample_session.action_count
    
    def test_update_session(self, temp_db, sample_session):
        """测试更新会话"""
        # 保存会话
        session_id = temp_db.save_recording_session(sample_session)
        
        # 更新会话
        success = temp_db.update_session(
            session_id,
            name="更新后的名称",
            script_content="# 更新后的脚本"
        )
        assert success
        
        # 验证更新
        updated_session = temp_db.get_session_by_id(session_id)
        assert updated_session.name == "更新后的名称"
        assert updated_session.script_content == "# 更新后的脚本"
    
    def test_delete_session(self, temp_db, sample_session):
        """测试删除会话"""
        # 保存会话
        session_id = temp_db.save_recording_session(sample_session)
        
        # 确认会话存在
        assert temp_db.get_session_by_id(session_id) is not None
        
        # 删除会话
        success = temp_db.delete_session(session_id)
        assert success
        
        # 确认会话已删除
        assert temp_db.get_session_by_id(session_id) is None
    
    def test_user_settings(self, temp_db):
        """测试用户设置功能"""
        # 保存设置
        temp_db.save_user_setting("test_key", {"value": 123, "enabled": True})
        
        # 获取设置
        value = temp_db.get_user_setting("test_key")
        assert value == {"value": 123, "enabled": True}
        
        # 获取不存在的设置
        default_value = temp_db.get_user_setting("nonexistent", "default")
        assert default_value == "default"
        
        # 获取所有设置
        all_settings = temp_db.get_all_user_settings()
        assert "test_key" in all_settings
        assert all_settings["test_key"] == {"value": 123, "enabled": True}
        
        # 删除设置
        success = temp_db.delete_user_setting("test_key")
        assert success
        
        # 确认设置已删除
        value = temp_db.get_user_setting("test_key")
        assert value is None
    
    def test_database_info(self, temp_db, sample_session):
        """测试获取数据库信息"""
        # 保存一些数据
        temp_db.save_recording_session(sample_session)
        temp_db.save_user_setting("test", "value")
        
        # 获取数据库信息
        info = temp_db.get_database_info()
        
        assert 'database_path' in info
        assert 'database_size_bytes' in info
        assert 'database_size_mb' in info
        assert 'tables' in info
        assert 'table_counts' in info
        
        # 检查表计数
        assert info['table_counts']['recording_sessions'] == 1
        assert info['table_counts']['user_settings'] == 1
    
    def test_database_backup_restore(self, temp_db, sample_session):
        """测试数据库备份和恢复"""
        # 保存数据
        session_id = temp_db.save_recording_session(sample_session)
        
        # 备份数据库
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            backup_path = f.name
        
        try:
            temp_db.backup_database(backup_path)
            assert Path(backup_path).exists()
            
            # 删除原始数据
            temp_db.delete_session(session_id)
            assert temp_db.get_session_by_id(session_id) is None
            
            # 恢复数据库
            temp_db.restore_database(backup_path)
            
            # 验证数据恢复
            restored_session = temp_db.get_session_by_id(session_id)
            assert restored_session is not None
            assert restored_session.name == sample_session.name
            
        finally:
            Path(backup_path).unlink(missing_ok=True)
    
    def test_vacuum_database(self, temp_db):
        """测试数据库清理"""
        # 这个测试主要确保vacuum操作不会抛出异常
        temp_db.vacuum_database()


class TestDatabaseMigrations:
    """测试数据库迁移"""
    
    @pytest.fixture
    def temp_db_connection(self):
        """创建临时数据库连接"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        
        yield conn
        
        conn.close()
        Path(db_path).unlink(missing_ok=True)
    
    def test_initial_migration(self, temp_db_connection):
        """测试初始迁移"""
        migration = InitialMigration()
        
        # 执行迁移
        migration.up(temp_db_connection)
        
        # 检查表是否创建
        cursor = temp_db_connection.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        expected_tables = [
            'schema_migrations', 'recording_sessions', 
            'recorded_actions', 'user_settings'
        ]
        for table in expected_tables:
            assert table in tables
    
    def test_migration_manager(self, temp_db_connection):
        """测试迁移管理器"""
        manager = MigrationManager(temp_db_connection)
        
        # 检查初始版本
        assert manager.get_current_version() == 0
        
        # 应用迁移
        manager.migrate_to_version(1)
        assert manager.get_current_version() == 1
        
        # 检查迁移状态
        status = manager.get_migration_status()
        assert status['current_version'] == 1
        assert len(status['applied_migrations']) == 1
        assert 1 in status['applied_migrations']
    
    def test_run_migrations_function(self, temp_db_connection):
        """测试迁移函数"""
        # 运行迁移
        run_migrations(temp_db_connection, target_version=1)
        
        # 检查迁移状态
        status = get_migration_status(temp_db_connection)
        assert status['current_version'] == 1
        
        # 检查表是否存在
        cursor = temp_db_connection.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        assert 'recording_sessions' in tables
        assert 'recorded_actions' in tables
        assert 'user_settings' in tables


class TestDatabaseErrors:
    """测试数据库错误处理"""
    
    def test_invalid_database_path(self):
        """测试无效数据库路径"""
        # 使用只读目录路径
        invalid_path = "/invalid/readonly/path/test.db"
        db_manager = DatabaseManager(invalid_path)
        
        # 初始化应该失败
        with pytest.raises(DatabaseError):
            db_manager.init_database()
    
    def test_corrupted_database_operations(self):
        """测试损坏数据库的操作"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        
        try:
            # 创建一个无效的数据库文件
            with open(db_path, 'w') as f:
                f.write("invalid database content")
            
            db_manager = DatabaseManager(db_path)
            
            # 操作应该失败
            with pytest.raises(DatabaseError):
                db_manager.get_all_sessions()
                
        finally:
            Path(db_path).unlink(missing_ok=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])