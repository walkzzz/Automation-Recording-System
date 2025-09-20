"""
数据库管理器模块
负责数据库操作和数据持久化
"""

import sqlite3
import json
from typing import List, Optional, Dict, Any
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager
from ..models.recording_models import RecordingSession, RecordedAction
from ..utils.logger import LoggerMixin
from ..utils.exceptions import DatabaseError, DatabaseConnectionError, DatabaseCorruptionError
from ..utils.config import Config


class DatabaseManager(LoggerMixin):
    """
    数据库管理器类
    负责所有数据库相关操作
    """
    
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.connection = None
        self._ensure_db_directory()
        self.logger.info(f"数据库管理器初始化，数据库路径: {self.db_path}")
    
    def _ensure_db_directory(self) -> None:
        """确保数据库目录存在"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
    
    @contextmanager
    def get_connection(self):
        """
        获取数据库连接的上下文管理器
        
        Yields:
            sqlite3.Connection: 数据库连接对象
        
        Raises:
            DatabaseConnectionError: 连接失败时抛出
        """
        conn = None
        try:
            conn = sqlite3.connect(str(self.db_path))
            conn.row_factory = sqlite3.Row  # 启用字典式访问
            yield conn
        except sqlite3.Error as e:
            self.logger.error(f"数据库连接错误: {e}")
            if conn:
                conn.rollback()
            raise DatabaseConnectionError(f"无法连接到数据库: {e}")
        finally:
            if conn:
                conn.close()
    
    def init_database(self) -> None:
        """
        初始化数据库
        创建必要的表结构
        
        Raises:
            DatabaseError: 数据库初始化失败时抛出
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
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
                
                # 创建索引以提高查询性能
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
                
                conn.commit()
                self.logger.info("数据库初始化完成")
                
        except sqlite3.Error as e:
            self.logger.error(f"数据库初始化失败: {e}")
            raise DatabaseError(f"数据库初始化失败: {e}")
    
    def create_session(self, session_name: str) -> Dict[str, Any]:
        """
        创建新的录制会话
        
        Args:
            session_name: 会话名称
        
        Returns:
            Dict[str, Any]: 创建的会话信息
        
        Raises:
            DatabaseError: 创建失败时抛出
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 创建新会话记录
                cursor.execute('''
                    INSERT INTO recording_sessions 
                    (name, created_at, duration, action_count, script_content)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    session_name,
                    datetime.now().isoformat(),
                    0,  # 初始时长为0
                    0,  # 初始动作数为0
                    ""  # 初始脚本内容为空
                ))
                
                session_id = cursor.lastrowid
                if session_id is None:
                    raise DatabaseError("无法获取新创建会话的ID")
                conn.commit()
                
                self.logger.info(f"创建录制会话成功，ID: {session_id}, 名称: {session_name}")
                
                return {
                    'id': session_id,
                    'name': session_name,
                    'created_at': datetime.now().isoformat(),
                    'duration': 0,
                    'action_count': 0
                }
                
        except sqlite3.Error as e:
            self.logger.error(f"创建录制会话失败: {e}")
            raise DatabaseError(f"创建录制会话失败: {e}")
    
    def get_session(self, session_id: int) -> Optional[Dict[str, Any]]:
        """
        获取会话信息（简化版本，用于Web API）
        
        Args:
            session_id: 会话ID
        
        Returns:
            Optional[Dict[str, Any]]: 会话信息字典
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, name, created_at, duration, action_count, 
                           video_path, screenshots_path, script_content
                    FROM recording_sessions 
                    WHERE id = ?
                ''', (session_id,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row['id'],
                        'name': row['name'],
                        'created_at': row['created_at'],
                        'duration': row['duration'],
                        'action_count': row['action_count'],
                        'video_path': row['video_path'],
                        'screenshots_path': row['screenshots_path'],
                        'script_content': row['script_content']
                    }
                return None
                
        except sqlite3.Error as e:
            self.logger.error(f"获取会话失败: {e}")
            raise DatabaseError(f"获取会话失败: {e}")
    
    def add_action(self, session_id: int, action: RecordedAction) -> None:
        """
        向指定会话添加动作
        
        Args:
            session_id: 会话ID
            action: 录制的动作
        
        Raises:
            DatabaseError: 添加失败时抛出
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 添加动作记录
                cursor.execute('''
                    INSERT INTO recorded_actions 
                    (session_id, action_type, timestamp, x_coordinate, y_coordinate,
                     button, key_code, key_char, modifiers, screenshot_path)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    session_id,
                    action.action_type.value,
                    action.timestamp,
                    action.x_coordinate,
                    action.y_coordinate,
                    action.button.value if action.button else None,
                    action.key_code,
                    action.key_char,
                    json.dumps(action.modifiers) if action.modifiers else None,
                    action.screenshot_path
                ))
                
                # 更新会话的动作计数
                cursor.execute('''
                    UPDATE recording_sessions 
                    SET action_count = action_count + 1
                    WHERE id = ?
                ''', (session_id,))
                
                conn.commit()
                
        except sqlite3.Error as e:
            self.logger.error(f"添加动作失败: {e}")
            raise DatabaseError(f"添加动作失败: {e}")
    
    def get_session_actions(self, session_id: int) -> List[RecordedAction]:
        """
        获取指定会话的所有动作
        
        Args:
            session_id: 会话ID
        
        Returns:
            List[RecordedAction]: 动作列表
        
        Raises:
            DatabaseError: 获取失败时抛出
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM recorded_actions 
                    WHERE session_id = ? 
                    ORDER BY timestamp
                ''', (session_id,))
                
                actions = []
                for row in cursor.fetchall():
                    from ..models.recording_models import ActionType, MouseButton
                    
                    action = RecordedAction(
                        action_type=ActionType(row['action_type']),
                        timestamp=row['timestamp'],
                        x_coordinate=row['x_coordinate'],
                        y_coordinate=row['y_coordinate'],
                        button=MouseButton(row['button']) if row['button'] else None,
                        key_code=row['key_code'],
                        key_char=row['key_char'],
                        modifiers=json.loads(row['modifiers']) if row['modifiers'] else None,
                        screenshot_path=row['screenshot_path']
                    )
                    actions.append(action)
                
                return actions
                
        except sqlite3.Error as e:
            self.logger.error(f"获取会话动作失败: {e}")
            raise DatabaseError(f"获取会话动作失败: {e}")
    
    def save_recording_session(self, session: RecordingSession) -> int:
        """
        保存录制会话
        
        Args:
            session: 录制会话对象
        
        Returns:
            int: 保存的会话ID
        
        Raises:
            DatabaseError: 保存失败时抛出
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 保存会话基本信息
                cursor.execute('''
                    INSERT INTO recording_sessions 
                    (name, created_at, duration, action_count, video_path, 
                     screenshots_path, script_content, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    session.name,
                    session.created_at.isoformat(),
                    session.duration,
                    session.action_count,
                    session.video_path,
                    session.screenshots_path,
                    session.script_content,
                    json.dumps(session.metadata) if session.metadata else None
                ))
                
                session_id = cursor.lastrowid
                if session_id is None:
                    raise DatabaseError("无法获取新创建会话的ID")
                
                # 保存操作记录
                for action in session.actions:
                    cursor.execute('''
                        INSERT INTO recorded_actions 
                        (session_id, action_type, timestamp, x_coordinate, y_coordinate,
                         button, key_code, key_char, modifiers, screenshot_path)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        session_id,
                        action.action_type.value,
                        action.timestamp,
                        action.x_coordinate,
                        action.y_coordinate,
                        action.button.value if action.button else None,
                        action.key_code,
                        action.key_char,
                        json.dumps(action.modifiers) if action.modifiers else None,
                        action.screenshot_path
                    ))
                
                conn.commit()
                self.logger.info(f"录制会话保存成功，ID: {session_id}")
                return session_id
                
        except sqlite3.Error as e:
            self.logger.error(f"保存录制会话失败: {e}")
            raise DatabaseError(f"保存录制会话失败: {e}")
    
    def get_session_by_id(self, session_id: int) -> Optional[RecordingSession]:
        """
        根据ID获取录制会话
        
        Args:
            session_id: 会话ID
        
        Returns:
            Optional[RecordingSession]: 会话对象，不存在时返回None
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 获取会话基本信息
                cursor.execute('''
                    SELECT * FROM recording_sessions WHERE id = ?
                ''', (session_id,))
                
                session_row = cursor.fetchone()
                if not session_row:
                    return None
                
                # 获取操作记录
                cursor.execute('''
                    SELECT * FROM recorded_actions 
                    WHERE session_id = ? 
                    ORDER BY timestamp
                ''', (session_id,))
                
                action_rows = cursor.fetchall()
                
                # 构建操作对象列表
                actions = []
                for row in action_rows:
                    from ..models.recording_models import ActionType, MouseButton
                    
                    action = RecordedAction(
                        action_type=ActionType(row['action_type']),
                        timestamp=row['timestamp'],
                        x_coordinate=row['x_coordinate'],
                        y_coordinate=row['y_coordinate'],
                        button=MouseButton(row['button']) if row['button'] else None,
                        key_code=row['key_code'],
                        key_char=row['key_char'],
                        modifiers=json.loads(row['modifiers']) if row['modifiers'] else None,
                        screenshot_path=row['screenshot_path']
                    )
                    actions.append(action)
                
                # 构建会话对象
                session = RecordingSession(
                    id=session_row['id'],
                    name=session_row['name'],
                    created_at=datetime.fromisoformat(session_row['created_at']),
                    duration=session_row['duration'],
                    action_count=session_row['action_count'],
                    video_path=session_row['video_path'],
                    screenshots_path=session_row['screenshots_path'],
                    script_content=session_row['script_content'],
                    actions=actions,
                    metadata=json.loads(session_row['metadata']) if session_row['metadata'] else None
                )
                
                return session
                
        except sqlite3.Error as e:
            self.logger.error(f"获取录制会话失败: {e}")
            raise DatabaseError(f"获取录制会话失败: {e}")
    
    def get_all_sessions(self) -> List[RecordingSession]:
        """
        获取所有录制会话
        
        Returns:
            List[RecordingSession]: 会话列表
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 获取所有会话的基本信息
                cursor.execute('''
                    SELECT id FROM recording_sessions 
                    ORDER BY created_at DESC
                ''')
                
                session_ids = [row['id'] for row in cursor.fetchall()]
                
                # 获取每个会话的完整信息
                sessions = []
                for session_id in session_ids:
                    session = self.get_session_by_id(session_id)
                    if session:
                        sessions.append(session)
                
                return sessions
                
        except sqlite3.Error as e:
            self.logger.error(f"获取所有录制会话失败: {e}")
            raise DatabaseError(f"获取所有录制会话失败: {e}")
    
    def get_sessions_summary(self) -> List[Dict[str, Any]]:
        """
        获取会话摘要信息（不包含操作详情，用于列表显示）
        
        Returns:
            List[Dict[str, Any]]: 会话摘要列表
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, name, created_at, duration, action_count, 
                           video_path, screenshots_path
                    FROM recording_sessions 
                    ORDER BY created_at DESC
                ''')
                
                sessions = []
                for row in cursor.fetchall():
                    sessions.append({
                        'id': row['id'],
                        'name': row['name'],
                        'created_at': row['created_at'],
                        'duration': row['duration'],
                        'action_count': row['action_count'],
                        'video_path': row['video_path'],
                        'screenshots_path': row['screenshots_path']
                    })
                
                return sessions
                
        except sqlite3.Error as e:
            self.logger.error(f"获取会话摘要失败: {e}")
            raise DatabaseError(f"获取会话摘要失败: {e}")
    
    def update_session(self, session_id: int, **kwargs) -> bool:
        """
        更新录制会话信息
        
        Args:
            session_id: 会话ID
            **kwargs: 要更新的字段
        
        Returns:
            bool: 是否更新成功
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 构建更新语句
                valid_fields = ['name', 'script_content', 'video_path', 'screenshots_path', 'metadata']
                update_fields = []
                values = []
                
                for field, value in kwargs.items():
                    if field in valid_fields:
                        update_fields.append(f"{field} = ?")
                        if field == 'metadata' and value is not None:
                            values.append(json.dumps(value))
                        else:
                            values.append(value)
                
                if not update_fields:
                    return False
                
                values.append(session_id)
                
                cursor.execute(f'''
                    UPDATE recording_sessions 
                    SET {', '.join(update_fields)}
                    WHERE id = ?
                ''', values)
                
                conn.commit()
                
                success = cursor.rowcount > 0
                if success:
                    self.logger.info(f"录制会话更新成功，ID: {session_id}")
                
                return success
                
        except sqlite3.Error as e:
            self.logger.error(f"更新录制会话失败: {e}")
            raise DatabaseError(f"更新录制会话失败: {e}")
    
    def delete_session(self, session_id: int) -> bool:
        """
        删除录制会话
        
        Args:
            session_id: 会话ID
        
        Returns:
            bool: 是否删除成功
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 由于设置了外键约束CASCADE，删除会话时会自动删除相关的操作记录
                cursor.execute('DELETE FROM recording_sessions WHERE id = ?', (session_id,))
                
                conn.commit()
                
                success = cursor.rowcount > 0
                if success:
                    self.logger.info(f"录制会话删除成功，ID: {session_id}")
                
                return success
                
        except sqlite3.Error as e:
            self.logger.error(f"删除录制会话失败: {e}")
            raise DatabaseError(f"删除录制会话失败: {e}")
    
    def save_user_setting(self, key: str, value: Any) -> None:
        """
        保存用户设置
        
        Args:
            key: 设置键
            value: 设置值
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO user_settings (key, value, updated_at)
                    VALUES (?, ?, ?)
                ''', (key, json.dumps(value), datetime.now().isoformat()))
                
                conn.commit()
                self.logger.debug(f"用户设置保存成功: {key}")
                
        except sqlite3.Error as e:
            self.logger.error(f"保存用户设置失败: {e}")
            raise DatabaseError(f"保存用户设置失败: {e}")
    
    def get_user_setting(self, key: str, default_value: Any = None) -> Any:
        """
        获取用户设置
        
        Args:
            key: 设置键
            default_value: 默认值
        
        Returns:
            Any: 设置值
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT value FROM user_settings WHERE key = ?', (key,))
                row = cursor.fetchone()
                
                if row:
                    return json.loads(row['value'])
                else:
                    return default_value
                    
        except sqlite3.Error as e:
            self.logger.error(f"获取用户设置失败: {e}")
            return default_value
    
    def get_all_user_settings(self) -> Dict[str, Any]:
        """
        获取所有用户设置
        
        Returns:
            Dict[str, Any]: 所有设置的字典
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT key, value FROM user_settings')
                
                settings = {}
                for row in cursor.fetchall():
                    settings[row['key']] = json.loads(row['value'])
                
                return settings
                
        except sqlite3.Error as e:
            self.logger.error(f"获取所有用户设置失败: {e}")
            raise DatabaseError(f"获取所有用户设置失败: {e}")
    
    def delete_user_setting(self, key: str) -> bool:
        """
        删除用户设置
        
        Args:
            key: 设置键
        
        Returns:
            bool: 是否删除成功
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('DELETE FROM user_settings WHERE key = ?', (key,))
                conn.commit()
                
                success = cursor.rowcount > 0
                if success:
                    self.logger.debug(f"用户设置删除成功: {key}")
                
                return success
                
        except sqlite3.Error as e:
            self.logger.error(f"删除用户设置失败: {e}")
            raise DatabaseError(f"删除用户设置失败: {e}")
    
    def get_database_info(self) -> Dict[str, Any]:
        """
        获取数据库信息
        
        Returns:
            Dict[str, Any]: 数据库信息
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 获取表信息
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [row['name'] for row in cursor.fetchall()]
                
                # 获取各表的记录数
                table_counts = {}
                for table in tables:
                    cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
                    table_counts[table] = cursor.fetchone()['count']
                
                # 获取数据库文件大小
                db_size = self.db_path.stat().st_size if self.db_path.exists() else 0
                
                return {
                    'database_path': str(self.db_path),
                    'database_size_bytes': db_size,
                    'database_size_mb': round(db_size / (1024 * 1024), 2),
                    'tables': tables,
                    'table_counts': table_counts,
                    'version': Config.DATABASE_VERSION
                }
                
        except sqlite3.Error as e:
            self.logger.error(f"获取数据库信息失败: {e}")
            raise DatabaseError(f"获取数据库信息失败: {e}")
    
    def vacuum_database(self) -> None:
        """
        清理数据库，回收空间
        """
        try:
            with self.get_connection() as conn:
                conn.execute('VACUUM')
                self.logger.info("数据库清理完成")
                
        except sqlite3.Error as e:
            self.logger.error(f"数据库清理失败: {e}")
            raise DatabaseError(f"数据库清理失败: {e}")
    
    def backup_database(self, backup_path: str) -> None:
        """
        备份数据库
        
        Args:
            backup_path: 备份文件路径
        """
        try:
            backup_path_obj = Path(backup_path)
            backup_path_obj.parent.mkdir(parents=True, exist_ok=True)
            
            with self.get_connection() as source:
                with sqlite3.connect(str(backup_path_obj)) as backup:
                    source.backup(backup)
            
            self.logger.info(f"数据库备份完成: {backup_path}")
            
        except sqlite3.Error as e:
            self.logger.error(f"数据库备份失败: {e}")
            raise DatabaseError(f"数据库备份失败: {e}")
    
    def restore_database(self, backup_path: str) -> None:
        """
        从备份恢复数据库
        
        Args:
            backup_path: 备份文件路径
        """
        try:
            backup_path_obj = Path(backup_path)
            if not backup_path_obj.exists():
                raise DatabaseError(f"备份文件不存在: {backup_path}")
            
            # 备份当前数据库
            if self.db_path.exists():
                current_backup = self.db_path.with_suffix('.bak')
                self.db_path.rename(current_backup)
            
            # 复制备份文件
            import shutil
            shutil.copy2(backup_path_obj, self.db_path)
            
            self.logger.info(f"数据库恢复完成: {backup_path}")
            
        except Exception as e:
            self.logger.error(f"数据库恢复失败: {e}")
            raise DatabaseError(f"数据库恢复失败: {e}")
