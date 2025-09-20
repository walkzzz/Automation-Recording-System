"""
数据库迁移模块
处理数据库版本升级和结构变更
"""

import sqlite3
from typing import List, Optional
from abc import ABC, abstractmethod
from ..utils.logger import LoggerMixin
from ..utils.exceptions import DatabaseError
from ..utils.config import Config


class Migration(LoggerMixin, ABC):
    """数据库迁移基类"""
    
    def __init__(self, version: int, description: str):
        self.version = version
        self.description = description
    
    @abstractmethod
    def up(self, connection: sqlite3.Connection) -> None:
        """
        执行迁移
        
        Args:
            connection: 数据库连接
        """
        pass
    
    @abstractmethod
    def down(self, connection: sqlite3.Connection) -> None:
        """
        回滚迁移
        
        Args:
            connection: 数据库连接
        """
        pass


class InitialMigration(Migration):
    """初始数据库结构迁移"""
    
    def __init__(self):
        super().__init__(1, "创建初始数据库表结构")
    
    def up(self, connection: sqlite3.Connection) -> None:
        """创建初始表结构"""
        cursor = connection.cursor()
        
        # 创建版本管理表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                description TEXT NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建录制会话表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS recording_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                duration INTEGER NOT NULL,
                action_count INTEGER NOT NULL,
                video_path VARCHAR(500),
                screenshots_path VARCHAR(500),
                script_content TEXT NOT NULL,
                metadata TEXT
            )
        ''')
        
        # 创建操作记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS recorded_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                action_type VARCHAR(50) NOT NULL,
                timestamp REAL NOT NULL,
                x_coordinate INTEGER,
                y_coordinate INTEGER,
                button VARCHAR(20),
                key_code VARCHAR(50),
                key_char VARCHAR(10),
                modifiers TEXT,
                screenshot_path VARCHAR(500),
                FOREIGN KEY (session_id) REFERENCES recording_sessions(id) ON DELETE CASCADE
            )
        ''')
        
        # 创建用户设置表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_settings (
                key VARCHAR(100) PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建索引
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_recorded_actions_session_id 
            ON recorded_actions(session_id)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_recorded_actions_timestamp 
            ON recorded_actions(timestamp)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_recording_sessions_created_at 
            ON recording_sessions(created_at)
        ''')
        
        connection.commit()
        self.logger.info("初始数据库结构创建完成")
    
    def down(self, connection: sqlite3.Connection) -> None:
        """删除所有表"""
        cursor = connection.cursor()
        
        cursor.execute('DROP TABLE IF EXISTS recorded_actions')
        cursor.execute('DROP TABLE IF EXISTS recording_sessions')
        cursor.execute('DROP TABLE IF EXISTS user_settings')
        cursor.execute('DROP TABLE IF EXISTS schema_migrations')
        
        connection.commit()
        self.logger.info("数据库表结构已删除")


class AddMetadataFieldsMigration(Migration):
    """添加元数据字段的迁移（示例）"""
    
    def __init__(self):
        super().__init__(2, "为操作记录表添加元数据字段")
    
    def up(self, connection: sqlite3.Connection) -> None:
        """添加元数据字段"""
        cursor = connection.cursor()
        
        # 检查字段是否已存在
        cursor.execute("PRAGMA table_info(recorded_actions)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'metadata' not in columns:
            cursor.execute('''
                ALTER TABLE recorded_actions 
                ADD COLUMN metadata TEXT
            ''')
            connection.commit()
            self.logger.info("为recorded_actions表添加metadata字段")
    
    def down(self, connection: sqlite3.Connection) -> None:
        """移除元数据字段（SQLite不支持DROP COLUMN，需要重建表）"""
        cursor = connection.cursor()
        
        # 创建临时表
        cursor.execute('''
            CREATE TABLE recorded_actions_temp (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                action_type VARCHAR(50) NOT NULL,
                timestamp REAL NOT NULL,
                x_coordinate INTEGER,
                y_coordinate INTEGER,
                button VARCHAR(20),
                key_code VARCHAR(50),
                key_char VARCHAR(10),
                modifiers TEXT,
                screenshot_path VARCHAR(500),
                FOREIGN KEY (session_id) REFERENCES recording_sessions(id) ON DELETE CASCADE
            )
        ''')
        
        # 复制数据
        cursor.execute('''
            INSERT INTO recorded_actions_temp 
            SELECT id, session_id, action_type, timestamp, x_coordinate, 
                   y_coordinate, button, key_code, key_char, modifiers, screenshot_path
            FROM recorded_actions
        ''')
        
        # 删除原表并重命名
        cursor.execute('DROP TABLE recorded_actions')
        cursor.execute('ALTER TABLE recorded_actions_temp RENAME TO recorded_actions')
        
        # 重建索引
        cursor.execute('''
            CREATE INDEX idx_recorded_actions_session_id 
            ON recorded_actions(session_id)
        ''')
        
        cursor.execute('''
            CREATE INDEX idx_recorded_actions_timestamp 
            ON recorded_actions(timestamp)
        ''')
        
        connection.commit()
        self.logger.info("从recorded_actions表移除metadata字段")


class MigrationManager(LoggerMixin):
    """迁移管理器"""
    
    def __init__(self, db_connection: sqlite3.Connection):
        self.connection = db_connection
        self.migrations = self._get_available_migrations()
    
    def _get_available_migrations(self) -> List[Migration]:
        """获取所有可用的迁移"""
        return [
            InitialMigration(),
            AddMetadataFieldsMigration(),
        ]
    
    def _ensure_migration_table(self) -> None:
        """确保迁移表存在"""
        cursor = self.connection.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                description TEXT NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.connection.commit()
    
    def get_current_version(self) -> int:
        """获取当前数据库版本"""
        self._ensure_migration_table()
        
        cursor = self.connection.cursor()
        cursor.execute('SELECT MAX(version) as version FROM schema_migrations')
        result = cursor.fetchone()
        
        return result[0] if result[0] is not None else 0
    
    def get_applied_migrations(self) -> List[int]:
        """获取已应用的迁移版本列表"""
        self._ensure_migration_table()
        
        cursor = self.connection.cursor()
        cursor.execute('SELECT version FROM schema_migrations ORDER BY version')
        
        return [row[0] for row in cursor.fetchall()]
    
    def is_migration_applied(self, version: int) -> bool:
        """检查指定版本的迁移是否已应用"""
        return version in self.get_applied_migrations()
    
    def apply_migration(self, migration: Migration) -> None:
        """
        应用单个迁移
        
        Args:
            migration: 要应用的迁移
        
        Raises:
            DatabaseError: 迁移失败时抛出
        """
        try:
            if self.is_migration_applied(migration.version):
                self.logger.info(f"迁移 {migration.version} 已经应用，跳过")
                return
            
            self.logger.info(f"应用迁移 {migration.version}: {migration.description}")
            
            # 开始事务
            self.connection.execute('BEGIN')
            
            try:
                # 执行迁移
                migration.up(self.connection)
                
                # 记录迁移
                cursor = self.connection.cursor()
                cursor.execute('''
                    INSERT INTO schema_migrations (version, description)
                    VALUES (?, ?)
                ''', (migration.version, migration.description))
                
                # 提交事务
                self.connection.commit()
                
                self.logger.info(f"迁移 {migration.version} 应用成功")
                
            except Exception as e:
                # 回滚事务
                self.connection.rollback()
                raise e
                
        except sqlite3.Error as e:
            self.logger.error(f"应用迁移 {migration.version} 失败: {e}")
            raise DatabaseError(f"应用迁移失败: {e}")
    
    def rollback_migration(self, migration: Migration) -> None:
        """
        回滚单个迁移
        
        Args:
            migration: 要回滚的迁移
        
        Raises:
            DatabaseError: 回滚失败时抛出
        """
        try:
            if not self.is_migration_applied(migration.version):
                self.logger.info(f"迁移 {migration.version} 未应用，无需回滚")
                return
            
            self.logger.info(f"回滚迁移 {migration.version}: {migration.description}")
            
            # 开始事务
            self.connection.execute('BEGIN')
            
            try:
                # 执行回滚
                migration.down(self.connection)
                
                # 删除迁移记录
                cursor = self.connection.cursor()
                cursor.execute('DELETE FROM schema_migrations WHERE version = ?', 
                             (migration.version,))
                
                # 提交事务
                self.connection.commit()
                
                self.logger.info(f"迁移 {migration.version} 回滚成功")
                
            except Exception as e:
                # 回滚事务
                self.connection.rollback()
                raise e
                
        except sqlite3.Error as e:
            self.logger.error(f"回滚迁移 {migration.version} 失败: {e}")
            raise DatabaseError(f"回滚迁移失败: {e}")
    
    def migrate_to_version(self, target_version: Optional[int] = None) -> None:
        """
        迁移到指定版本
        
        Args:
            target_version: 目标版本，None表示迁移到最新版本
        
        Raises:
            DatabaseError: 迁移失败时抛出
        """
        current_version = self.get_current_version()
        
        if target_version is None:
            target_version = max([m.version for m in self.migrations]) if self.migrations else 0
        
        self.logger.info(f"开始数据库迁移：从版本 {current_version} 到版本 {target_version}")
        
        if current_version == target_version:
            self.logger.info("数据库已是目标版本，无需迁移")
            return
        
        if current_version < target_version:
            # 向上迁移
            migrations_to_apply = [
                m for m in self.migrations 
                if current_version < m.version <= target_version
            ]
            migrations_to_apply.sort(key=lambda x: x.version)
            
            for migration in migrations_to_apply:
                self.apply_migration(migration)
        
        else:
            # 向下迁移（回滚）
            migrations_to_rollback = [
                m for m in self.migrations 
                if target_version < m.version <= current_version
            ]
            migrations_to_rollback.sort(key=lambda x: x.version, reverse=True)
            
            for migration in migrations_to_rollback:
                self.rollback_migration(migration)
        
        final_version = self.get_current_version()
        self.logger.info(f"数据库迁移完成，当前版本: {final_version}")
    
    def get_migration_status(self) -> dict:
        """
        获取迁移状态信息
        
        Returns:
            dict: 迁移状态信息
        """
        current_version = self.get_current_version()
        applied_migrations = self.get_applied_migrations()
        
        available_migrations = []
        for migration in self.migrations:
            available_migrations.append({
                'version': migration.version,
                'description': migration.description,
                'applied': migration.version in applied_migrations
            })
        
        return {
            'current_version': current_version,
            'target_version': Config.DATABASE_VERSION,
            'applied_migrations': applied_migrations,
            'available_migrations': available_migrations,
            'needs_migration': current_version != Config.DATABASE_VERSION
        }


def run_migrations(db_connection: sqlite3.Connection, target_version: Optional[int] = None) -> None:
    """
    运行数据库迁移
    
    Args:
        db_connection: 数据库连接
        target_version: 目标版本，None表示迁移到最新版本
    
    Raises:
        DatabaseError: 迁移失败时抛出
    """
    manager = MigrationManager(db_connection)
    manager.migrate_to_version(target_version)


def get_migration_status(db_connection: sqlite3.Connection) -> dict:
    """
    获取迁移状态
    
    Args:
        db_connection: 数据库连接
    
    Returns:
        dict: 迁移状态信息
    """
    manager = MigrationManager(db_connection)
    return manager.get_migration_status()