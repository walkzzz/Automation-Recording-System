"""
数据访问层
提供高级数据访问方法和业务逻辑
"""

from typing import List, Optional, Dict, Any, Tuple, Union
from datetime import datetime, timedelta
from pathlib import Path
import json
from contextlib import contextmanager

from .database_manager import DatabaseManager
from .validators import SessionValidator, SettingsValidator, DataSanitizer, ValidationError
from ..models.recording_models import RecordingSession, RecordedAction, ActionType
from ..models.user_settings import UserSettings
from ..utils.logger import LoggerMixin
from ..utils.exceptions import DatabaseError, DatabaseConnectionError
from ..utils.config import Config


class SessionRepository(LoggerMixin):
    """录制会话数据访问仓库"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    def create_session(self, session: RecordingSession, sanitize: bool = True) -> int:
        """
        创建新的录制会话
        
        Args:
            session: 录制会话对象
            sanitize: 是否清理数据
        
        Returns:
            int: 新创建的会话ID
        
        Raises:
            DatabaseError: 创建失败时抛出
            ValidationError: 数据验证失败时抛出
        """
        try:
            # 数据清理
            if sanitize:
                session = DataSanitizer.sanitize_session(session)
            
            # 数据验证
            SessionValidator.validate_session(session)
            
            # 保存到数据库
            session_id = self.db_manager.save_recording_session(session)
            self.logger.info(f"创建录制会话成功，ID: {session_id}, 名称: {session.name}")
            return session_id
            
        except ValidationError:
            raise  # 重新抛出验证错误
        except Exception as e:
            self.logger.error(f"创建录制会话失败: {e}")
            raise DatabaseError(f"创建录制会话失败: {e}")
    
    def get_session(self, session_id: int) -> Optional[RecordingSession]:
        """
        获取录制会话
        
        Args:
            session_id: 会话ID
        
        Returns:
            Optional[RecordingSession]: 会话对象，不存在时返回None
        """
        try:
            return self.db_manager.get_session_by_id(session_id)
        except Exception as e:
            self.logger.error(f"获取录制会话失败 (ID: {session_id}): {e}")
            raise DatabaseError(f"获取录制会话失败: {e}")
    
    def update_session(self, session_id: int, **updates) -> bool:
        """
        更新录制会话
        
        Args:
            session_id: 会话ID
            **updates: 要更新的字段
        
        Returns:
            bool: 是否更新成功
        
        Raises:
            ValidationError: 数据验证失败时抛出
        """
        try:
            # 验证更新数据
            SessionValidator.validate_session_update(updates)
            
            success = self.db_manager.update_session(session_id, **updates)
            if success:
                self.logger.info(f"更新录制会话成功，ID: {session_id}")
            return success
            
        except ValidationError:
            raise  # 重新抛出验证错误
        except Exception as e:
            self.logger.error(f"更新录制会话失败 (ID: {session_id}): {e}")
            raise DatabaseError(f"更新录制会话失败: {e}")
    
    def delete_session(self, session_id: int, cleanup_files: bool = True) -> bool:
        """
        删除录制会话
        
        Args:
            session_id: 会话ID
            cleanup_files: 是否同时删除相关文件
        
        Returns:
            bool: 是否删除成功
        """
        try:
            # 获取会话信息用于文件清理
            session = None
            if cleanup_files:
                session = self.get_session(session_id)
            
            # 删除数据库记录
            success = self.db_manager.delete_session(session_id)
            
            # 清理相关文件
            if success and cleanup_files and session:
                self._cleanup_session_files(session)
            
            if success:
                self.logger.info(f"删除录制会话成功，ID: {session_id}")
            
            return success
        except Exception as e:
            self.logger.error(f"删除录制会话失败 (ID: {session_id}): {e}")
            raise DatabaseError(f"删除录制会话失败: {e}")
    
    def list_sessions(self, 
                     limit: Optional[int] = None,
                     offset: int = 0,
                     order_by: str = 'created_at',
                     order_desc: bool = True) -> List[Dict[str, Any]]:
        """
        获取会话列表（摘要信息）
        
        Args:
            limit: 限制返回数量
            offset: 偏移量
            order_by: 排序字段
            order_desc: 是否降序
        
        Returns:
            List[Dict[str, Any]]: 会话摘要列表
        """
        try:
            sessions = self.db_manager.get_sessions_summary()
            
            # 排序
            reverse = order_desc
            if order_by == 'created_at':
                sessions.sort(key=lambda x: x['created_at'], reverse=reverse)
            elif order_by == 'name':
                sessions.sort(key=lambda x: x['name'], reverse=reverse)
            elif order_by == 'duration':
                sessions.sort(key=lambda x: x['duration'], reverse=reverse)
            elif order_by == 'action_count':
                sessions.sort(key=lambda x: x['action_count'], reverse=reverse)
            
            # 分页
            start = offset
            end = start + limit if limit else None
            
            return sessions[start:end]
        except Exception as e:
            self.logger.error(f"获取会话列表失败: {e}")
            raise DatabaseError(f"获取会话列表失败: {e}")
    
    def search_sessions(self, 
                       query: str,
                       search_fields: List[str] = None) -> List[Dict[str, Any]]:
        """
        搜索录制会话
        
        Args:
            query: 搜索关键词
            search_fields: 搜索字段列表
        
        Returns:
            List[Dict[str, Any]]: 匹配的会话列表
        """
        if search_fields is None:
            search_fields = ['name']
        
        try:
            all_sessions = self.db_manager.get_sessions_summary()
            
            # 执行搜索
            results = []
            query_lower = query.lower()
            
            for session in all_sessions:
                match = False
                for field in search_fields:
                    if field in session and session[field]:
                        if query_lower in str(session[field]).lower():
                            match = True
                            break
                
                if match:
                    results.append(session)
            
            return results
        except Exception as e:
            self.logger.error(f"搜索会话失败: {e}")
            raise DatabaseError(f"搜索会话失败: {e}")
    
    def get_sessions_by_date_range(self, 
                                  start_date: datetime,
                                  end_date: datetime) -> List[Dict[str, Any]]:
        """
        根据日期范围获取会话
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            List[Dict[str, Any]]: 日期范围内的会话列表
        """
        try:
            all_sessions = self.db_manager.get_sessions_summary()
            
            results = []
            for session in all_sessions:
                session_date = datetime.fromisoformat(session['created_at'])
                if start_date <= session_date <= end_date:
                    results.append(session)
            
            return results
        except Exception as e:
            self.logger.error(f"按日期范围获取会话失败: {e}")
            raise DatabaseError(f"按日期范围获取会话失败: {e}")
    
    def get_session_statistics(self) -> Dict[str, Any]:
        """
        获取会话统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        try:
            sessions = self.db_manager.get_sessions_summary()
            
            if not sessions:
                return {
                    'total_sessions': 0,
                    'total_actions': 0,
                    'total_duration': 0,
                    'average_duration': 0,
                    'average_actions': 0,
                    'sessions_with_video': 0,
                    'sessions_with_screenshots': 0
                }
            
            total_sessions = len(sessions)
            total_actions = sum(s['action_count'] for s in sessions)
            total_duration = sum(s['duration'] for s in sessions)
            sessions_with_video = sum(1 for s in sessions if s.get('video_path'))
            sessions_with_screenshots = sum(1 for s in sessions if s.get('screenshots_path'))
            
            return {
                'total_sessions': total_sessions,
                'total_actions': total_actions,
                'total_duration': total_duration,
                'average_duration': total_duration / total_sessions,
                'average_actions': total_actions / total_sessions,
                'sessions_with_video': sessions_with_video,
                'sessions_with_screenshots': sessions_with_screenshots,
                'video_percentage': (sessions_with_video / total_sessions) * 100,
                'screenshots_percentage': (sessions_with_screenshots / total_sessions) * 100
            }
        except Exception as e:
            self.logger.error(f"获取会话统计失败: {e}")
            raise DatabaseError(f"获取会话统计失败: {e}")
    

    
    def _cleanup_session_files(self, session: RecordingSession) -> None:
        """清理会话相关文件"""
        try:
            # 删除视频文件
            if session.video_path:
                video_path = Path(session.video_path)
                if video_path.exists():
                    video_path.unlink()
                    self.logger.debug(f"删除视频文件: {video_path}")
            
            # 删除截图目录
            if session.screenshots_path:
                screenshots_path = Path(session.screenshots_path)
                if screenshots_path.exists() and screenshots_path.is_dir():
                    import shutil
                    shutil.rmtree(screenshots_path)
                    self.logger.debug(f"删除截图目录: {screenshots_path}")
            
            # 删除单个截图文件
            for action in session.actions:
                if action.screenshot_path:
                    screenshot_path = Path(action.screenshot_path)
                    if screenshot_path.exists():
                        screenshot_path.unlink()
                        self.logger.debug(f"删除截图文件: {screenshot_path}")
        
        except Exception as e:
            self.logger.warning(f"清理会话文件时出错: {e}")


class BatchOperations(LoggerMixin):
    """批量操作处理器"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    @contextmanager
    def transaction(self):
        """
        事务上下文管理器
        
        Yields:
            sqlite3.Connection: 数据库连接
        """
        with self.db_manager.get_connection() as conn:
            try:
                conn.execute('BEGIN')
                yield conn
                conn.commit()
                self.logger.debug("事务提交成功")
            except Exception as e:
                conn.rollback()
                self.logger.error(f"事务回滚: {e}")
                raise
    
    def batch_create_sessions(self, sessions: List[RecordingSession], validate: bool = True) -> List[int]:
        """
        批量创建录制会话
        
        Args:
            sessions: 会话列表
            validate: 是否验证数据
        
        Returns:
            List[int]: 创建的会话ID列表
        
        Raises:
            DatabaseError: 批量创建失败时抛出
            ValidationError: 数据验证失败时抛出
        """
        if not sessions:
            return []
        
        # 如果启用验证，先验证所有会话
        if validate:
            from .validators import SessionValidator
            for i, session in enumerate(sessions):
                try:
                    SessionValidator.validate_session(session)
                except ValidationError as e:
                    raise ValidationError(f"会话 {i} 验证失败: {e}")
        
        session_ids = []
        
        try:
            with self.transaction() as conn:
                for session in sessions:
                    # 这里需要在事务中手动执行插入操作
                    cursor = conn.cursor()
                    
                    # 插入会话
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
                    session_ids.append(session_id)
                    
                    # 插入操作记录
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
            
            self.logger.info(f"批量创建 {len(sessions)} 个会话成功")
            return session_ids
            
        except ValidationError:
            raise  # 重新抛出验证错误
        except Exception as e:
            self.logger.error(f"批量创建会话失败: {e}")
            raise DatabaseError(f"批量创建会话失败: {e}")
    
    def batch_delete_sessions(self, session_ids: List[int], cleanup_files: bool = True) -> int:
        """
        批量删除录制会话
        
        Args:
            session_ids: 会话ID列表
            cleanup_files: 是否清理相关文件
        
        Returns:
            int: 成功删除的会话数量
        """
        if not session_ids:
            return 0
        
        deleted_count = 0
        sessions_to_cleanup = []
        
        try:
            # 如果需要清理文件，先获取会话信息
            if cleanup_files:
                for session_id in session_ids:
                    session = self.db_manager.get_session_by_id(session_id)
                    if session:
                        sessions_to_cleanup.append(session)
            
            # 批量删除数据库记录
            with self.transaction() as conn:
                cursor = conn.cursor()
                
                for session_id in session_ids:
                    cursor.execute('DELETE FROM recording_sessions WHERE id = ?', (session_id,))
                    if cursor.rowcount > 0:
                        deleted_count += 1
            
            # 清理文件
            if cleanup_files:
                for session in sessions_to_cleanup:
                    try:
                        self._cleanup_session_files(session)
                    except Exception as e:
                        self.logger.warning(f"清理会话文件失败 (ID: {session.id}): {e}")
            
            self.logger.info(f"批量删除 {deleted_count} 个会话成功")
            return deleted_count
            
        except Exception as e:
            self.logger.error(f"批量删除会话失败: {e}")
            raise DatabaseError(f"批量删除会话失败: {e}")
    
    def batch_update_sessions(self, updates: List[Tuple[int, Dict[str, Any]]]) -> int:
        """
        批量更新录制会话
        
        Args:
            updates: 更新列表，每个元素为 (session_id, update_dict)
        
        Returns:
            int: 成功更新的会话数量
        """
        if not updates:
            return 0
        
        updated_count = 0
        
        try:
            with self.transaction() as conn:
                cursor = conn.cursor()
                
                for session_id, update_dict in updates:
                    # 构建更新语句
                    valid_fields = ['name', 'script_content', 'video_path', 'screenshots_path', 'metadata']
                    update_fields = []
                    values = []
                    
                    for field, value in update_dict.items():
                        if field in valid_fields:
                            update_fields.append(f"{field} = ?")
                            if field == 'metadata' and value is not None:
                                values.append(json.dumps(value))
                            else:
                                values.append(value)
                    
                    if update_fields:
                        values.append(session_id)
                        
                        cursor.execute(f'''
                            UPDATE recording_sessions 
                            SET {', '.join(update_fields)}
                            WHERE id = ?
                        ''', values)
                        
                        if cursor.rowcount > 0:
                            updated_count += 1
            
            self.logger.info(f"批量更新 {updated_count} 个会话成功")
            return updated_count
            
        except Exception as e:
            self.logger.error(f"批量更新会话失败: {e}")
            raise DatabaseError(f"批量更新会话失败: {e}")
    
    def _cleanup_session_files(self, session: RecordingSession) -> None:
        """清理会话相关文件"""
        try:
            # 删除视频文件
            if session.video_path:
                video_path = Path(session.video_path)
                if video_path.exists():
                    video_path.unlink()
            
            # 删除截图目录
            if session.screenshots_path:
                screenshots_path = Path(session.screenshots_path)
                if screenshots_path.exists() and screenshots_path.is_dir():
                    import shutil
                    shutil.rmtree(screenshots_path)
            
            # 删除单个截图文件
            for action in session.actions:
                if action.screenshot_path:
                    screenshot_path = Path(action.screenshot_path)
                    if screenshot_path.exists():
                        screenshot_path.unlink()
        
        except Exception as e:
            self.logger.warning(f"清理会话文件时出错: {e}")


class SettingsRepository(LoggerMixin):
    """用户设置数据访问仓库"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    def save_settings(self, settings: UserSettings) -> None:
        """
        保存用户设置
        
        Args:
            settings: 用户设置对象
        
        Raises:
            ValidationError: 数据验证失败时抛出
        """
        try:
            # 验证设置数据
            SettingsValidator.validate_settings(settings)
            
            settings_dict = settings.to_dict()
            
            # 分别保存各个设置类别
            for category, values in settings_dict.items():
                self.db_manager.save_user_setting(f"settings.{category}", values)
            
            self.logger.info("用户设置保存成功")
            
        except ValidationError:
            raise  # 重新抛出验证错误
        except Exception as e:
            self.logger.error(f"保存用户设置失败: {e}")
            raise DatabaseError(f"保存用户设置失败: {e}")
    
    def load_settings(self) -> UserSettings:
        """
        加载用户设置
        
        Returns:
            UserSettings: 用户设置对象
        """
        try:
            # 获取所有设置
            all_settings = self.db_manager.get_all_user_settings()
            
            # 提取设置数据
            settings_data = {}
            for key, value in all_settings.items():
                if key.startswith('settings.'):
                    category = key[9:]  # 移除 'settings.' 前缀
                    settings_data[category] = value
            
            # 如果没有设置数据，返回默认设置
            if not settings_data:
                return UserSettings()
            
            # 从字典创建设置对象
            return UserSettings.from_dict(settings_data)
            
        except Exception as e:
            self.logger.error(f"加载用户设置失败: {e}")
            # 返回默认设置而不是抛出异常
            return UserSettings()
    
    def update_setting(self, category: str, key: str, value: Any) -> None:
        """
        更新单个设置项
        
        Args:
            category: 设置类别
            key: 设置键
            value: 设置值
        """
        try:
            # 加载当前设置
            settings = self.load_settings()
            
            # 更新设置
            settings.update_setting(category, key, value)
            
            # 保存设置
            self.save_settings(settings)
            
            self.logger.debug(f"更新设置成功: {category}.{key}")
            
        except Exception as e:
            self.logger.error(f"更新设置失败 ({category}.{key}): {e}")
            raise DatabaseError(f"更新设置失败: {e}")
    
    def get_setting(self, category: str, key: str, default_value: Any = None) -> Any:
        """
        获取单个设置项
        
        Args:
            category: 设置类别
            key: 设置键
            default_value: 默认值
        
        Returns:
            Any: 设置值
        """
        try:
            settings = self.load_settings()
            return settings.get_setting(category, key)
        except Exception:
            return default_value
    
    def reset_settings(self) -> None:
        """重置所有设置为默认值"""
        try:
            # 删除所有设置相关的键
            all_settings = self.db_manager.get_all_user_settings()
            
            for key in all_settings.keys():
                if key.startswith('settings.'):
                    self.db_manager.delete_user_setting(key)
            
            self.logger.info("用户设置重置成功")
            
        except Exception as e:
            self.logger.error(f"重置用户设置失败: {e}")
            raise DatabaseError(f"重置用户设置失败: {e}")


class DataAccessLayer(LoggerMixin):
    """数据访问层主类"""
    
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            db_path = str(Config.DEFAULT_DATABASE_PATH)
        
        self.db_manager = DatabaseManager(db_path)
        self.sessions = SessionRepository(self.db_manager)
        self.batch_ops = BatchOperations(self.db_manager)
        self.settings = SettingsRepository(self.db_manager)
        
        # 确保数据库已初始化
        self._ensure_database_initialized()
    
    def _ensure_database_initialized(self) -> None:
        """确保数据库已初始化"""
        try:
            # 总是尝试初始化数据库（如果表不存在会创建）
            self.db_manager.init_database()
            self.logger.info("数据库初始化完成")
        except Exception as e:
            self.logger.error(f"数据库初始化失败: {e}")
            raise DatabaseError(f"数据库初始化失败: {e}")
    
    def get_database_info(self) -> Dict[str, Any]:
        """获取数据库信息"""
        return self.db_manager.get_database_info()
    
    def backup_database(self, backup_path: str) -> None:
        """备份数据库"""
        self.db_manager.backup_database(backup_path)
    
    def restore_database(self, backup_path: str) -> None:
        """恢复数据库"""
        self.db_manager.restore_database(backup_path)
    
    def vacuum_database(self) -> None:
        """清理数据库"""
        self.db_manager.vacuum_database()
    
    def close(self) -> None:
        """关闭数据访问层"""
        # 当前实现中不需要显式关闭，因为使用了连接池
        self.logger.info("数据访问层已关闭")