"""
主窗口模块
应用程序的主界面
"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QMenuBar, QStatusBar, QToolBar, QMessageBox, QSplitter,
    QTextEdit, QLabel, QFrame
)
from PyQt6.QtCore import pyqtSignal, Qt, QTimer
from PyQt6.QtGui import QAction, QKeySequence, QIcon

from .recording_panel import RecordingPanel
from .script_manager_panel import ScriptManagerPanel
from ..utils.logger import LoggerMixin
from ..utils.config import Config
from ..database.database_manager import DatabaseManager


class MainWindow(QMainWindow, LoggerMixin):
    """
    主窗口类
    应用程序的主界面容器
    """
    
    # 信号定义
    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        
        # 初始化数据库管理器
        try:
            self.db_manager = DatabaseManager(str(Config.DEFAULT_DATABASE_PATH))
            self.db_manager.init_database()
        except Exception as e:
            self.logger.error(f"数据库初始化失败: {e}")
            QMessageBox.critical(self, "错误", f"数据库初始化失败: {e}")
        
        # 初始化界面
        self.setup_ui()
        self.setup_menu_bar()
        self.setup_toolbar()
        self.setup_status_bar()
        self.connect_signals()
        
        # 状态更新定时器
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_status)
        self.status_timer.start(1000)  # 每秒1秒更新一次
        
        self.logger.info("主窗口初始化完成")
    
    def setup_ui(self):
        """设置用户界面"""
        self.setWindowTitle(f"{Config.APP_NAME} v{Config.APP_VERSION}")
        self.setGeometry(100, 100, *Config.DEFAULT_WINDOW_SIZE)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(5, 5, 5, 5)
        
        # 创建分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)
        
        # 左侧面板 - 录制控制
        self.recording_panel = RecordingPanel()
        self.recording_panel.setMaximumWidth(400)
        self.recording_panel.setMinimumWidth(300)
        splitter.addWidget(self.recording_panel)
        
        # 右侧面板 - 主内容区域
        right_widget = self._create_right_panel()
        splitter.addWidget(right_widget)
        
        # 设置分割器比例
        splitter.setSizes([350, 850])
    
    def _create_right_panel(self) -> QWidget:
        """创建右侧面板"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 创建选项卡组件
        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)
        
        # 欢迎页面
        welcome_tab = self._create_welcome_tab()
        self.tab_widget.addTab(welcome_tab, "欢迎")
        
        # 脚本管理页面
        self.script_manager_panel = ScriptManagerPanel()
        self.tab_widget.addTab(self.script_manager_panel, "脚本管理")
        
        # 设置页面（占位符）
        settings_tab = QLabel("设置功能将在后续任务中实现")
        settings_tab.setAlignment(Qt.AlignmentFlag.AlignCenter)
        settings_tab.setStyleSheet("color: #666; font-size: 14px;")
        self.tab_widget.addTab(settings_tab, "设置")
        
        return widget
    
    def _create_welcome_tab(self) -> QWidget:
        """创建欢迎页面"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(20)
        
        # 标题
        title = QLabel(f"欢迎使用 {Config.APP_NAME}")
        title.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: bold;
                color: #2c3e50;
                margin: 20px;
            }
        """)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # 描述
        description = QLabel("""
        这是一个功能强大的自动化操作录制系统，可以帮助您：
        
        • 录制鼠标和键盘操作
        • 生成可执行的Python脚本
        • 管理和组织您的自动化脚本
        • 回放录制的操作序列
        
        请从左侧面板开始您的第一个录制作业！
        """)
        description.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #34495e;
                line-height: 1.6;
                padding: 20px;
                background-color: #f8f9fa;
                border-radius: 8px;
                border: 1px solid #e9ecef;
            }
        """)
        description.setWordWrap(True)
        layout.addWidget(description)
        
        # 操作指引
        guide = QLabel("""
        <b>快捷键说明：</b><br>
        F9 - 开始录制<br>
        F10 - 停止录制<br>
        F11 - 暂停/恢复录制<br>
        F12 - 截图（即将支持）
        """)
        guide.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #6c757d;
                padding: 15px;
                background-color: #e3f2fd;
                border-radius: 5px;
                border-left: 4px solid #2196f3;
            }
        """)
        layout.addWidget(guide)
        
        # 添加弹性空间
        layout.addStretch()
        
        return widget
    
    def setup_menu_bar(self):
        """设置菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件(&F)')
        
        # 新建录制
        new_action = QAction('新建录制(&N)', self)
        new_action.setShortcut(QKeySequence.StandardKey.New)
        new_action.setStatusTip('开始新的录制会话')
        new_action.triggered.connect(self.new_recording)
        file_menu.addAction(new_action)
        
        file_menu.addSeparator()
        
        # 退出
        exit_action = QAction('退出(&X)', self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.setStatusTip('退出应用程序')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 录制菜单
        record_menu = menubar.addMenu('录制(&R)')
        
        # 开始录制
        self.start_record_action = QAction('开始录制(&S)', self)
        self.start_record_action.setShortcut('F9')
        self.start_record_action.setStatusTip('开始录制操作')
        self.start_record_action.triggered.connect(self.recording_panel.start_recording)
        record_menu.addAction(self.start_record_action)
        
        # 暂停录制
        self.pause_record_action = QAction('暂停录制(&P)', self)
        self.pause_record_action.setShortcut('F11')
        self.pause_record_action.setStatusTip('暂停或恢复录制')
        self.pause_record_action.triggered.connect(self.recording_panel.toggle_pause)
        record_menu.addAction(self.pause_record_action)
        
        # 停止录制
        self.stop_record_action = QAction('停止录制(&T)', self)
        self.stop_record_action.setShortcut('F10')
        self.stop_record_action.setStatusTip('停止录制操作')
        self.stop_record_action.triggered.connect(self.recording_panel.stop_recording)
        record_menu.addAction(self.stop_record_action)
        
        # 视图菜单
        view_menu = menubar.addMenu('视图(&V)')
        
        # 录制面板
        recording_panel_action = QAction('录制面板(&R)', self)
        recording_panel_action.setCheckable(True)
        recording_panel_action.setChecked(True)
        recording_panel_action.triggered.connect(self.toggle_recording_panel)
        view_menu.addAction(recording_panel_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu('帮助(&H)')
        
        # 关于
        about_action = QAction('关于(&A)', self)
        about_action.setStatusTip('关于本应用程序')
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def setup_toolbar(self):
        """设置工具栏"""
        toolbar = self.addToolBar('主工具栏')
        toolbar.setMovable(False)
        
        # 复用菜单中的动作
        toolbar.addAction(self.start_record_action)
        toolbar.addAction(self.pause_record_action)
        toolbar.addAction(self.stop_record_action)
        
        toolbar.addSeparator()
        
        # 清空录制
        clear_action = QAction('清空', self)
        clear_action.setStatusTip('清空当前录制数据')
        clear_action.triggered.connect(self.recording_panel.clear_recording)
        toolbar.addAction(clear_action)
    
    def setup_status_bar(self):
        """设置状态栏"""
        statusbar = self.statusBar()
        
        # 应用状态
        self.app_status_label = QLabel('就绪')
        statusbar.addWidget(self.app_status_label)
        
        # 录制状态
        self.recording_status_label = QLabel('未录制')
        statusbar.addPermanentWidget(self.recording_status_label)
        
        # 数据库状态
        self.db_status_label = QLabel('数据库: 未连接')
        statusbar.addPermanentWidget(self.db_status_label)
    
    def connect_signals(self):
        """连接信号和槽"""
        # 连接录制面板信号
        self.recording_panel.recording_started.connect(self.on_recording_started)
        self.recording_panel.recording_stopped.connect(self.on_recording_stopped)
        self.recording_panel.recording_paused.connect(self.on_recording_paused)
        self.recording_panel.recording_resumed.connect(self.on_recording_resumed)
        
        # 连接脚本管理面板信号
        self.script_manager_panel.script_generated.connect(self.on_script_generated)
        self.script_manager_panel.script_executed.connect(self.on_script_executed)
    
    def new_recording(self):
        """新建录制"""
        # 如果正在录制，提示用户
        if self.recording_panel.is_recording:
            reply = QMessageBox.question(
                self, '确认', 
                '当前正在录制，是否停止并开始新的录制？',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.recording_panel.stop_recording()
            else:
                return
        
        # 清空当前录制
        self.recording_panel.clear_recording()
        self.logger.info('已新建录制会话')
    
    def toggle_recording_panel(self):
        """切换录制面板显示"""
        self.recording_panel.setVisible(not self.recording_panel.isVisible())
    
    def show_about(self):
        """显示关于对话框"""
        about_text = f"""
        <h2>{Config.APP_NAME}</h2>
        <p>版本: {Config.APP_VERSION}</p>
        <p>一个功能强大的自动化操作录制系统</p>
        <p>可以帮助您录制、生成和管理自动化脚本</p>
        <p><b>主要功能：</b></p>
        <ul>
        <li>录制鼠标和键盘操作</li>
        <li>生成Python自动化脚本</li>
        <li>脚本管理和组织</li>
        <li>视频录制同步</li>
        </ul>
        """
        
        QMessageBox.about(self, '关于', about_text)
    
    def on_recording_started(self):
        """录制开始事件处理"""
        self.recording_status_label.setText('正在录制')
        self.recording_status_label.setStyleSheet('color: green; font-weight: bold;')
        self.app_status_label.setText('录制已开始')
        
        # 更新菜单和工具栏状态
        self.start_record_action.setEnabled(False)
        self.pause_record_action.setEnabled(True)
        self.stop_record_action.setEnabled(True)
        
        self.recording_started.emit()
        self.logger.info('录制已开始')
    
    def on_recording_stopped(self, recording_data):
        """录制停止事件处理"""
        self.recording_status_label.setText('未录制')
        self.recording_status_label.setStyleSheet('color: gray;')
        self.app_status_label.setText(f'录制完成，共{recording_data["action_count"]}个操作')
        
        # 更新菜单和工具栏状态
        self.start_record_action.setEnabled(True)
        self.pause_record_action.setEnabled(False)
        self.stop_record_action.setEnabled(False)
        
        # 刷新脚本管理面板
        self.script_manager_panel.refresh_sessions()
        
        self.recording_stopped.emit()
        self.logger.info(f'录制已停止，共{recording_data["action_count"]}个操作')
    
    def on_recording_paused(self):
        """录制暂停事件处理"""
        self.recording_status_label.setText('已暂停')
        self.recording_status_label.setStyleSheet('color: orange; font-weight: bold;')
        self.app_status_label.setText('录制已暂停')
    
    def on_recording_resumed(self):
        """录制恢复事件处理"""
        self.recording_status_label.setText('正在录制')
        self.recording_status_label.setStyleSheet('color: green; font-weight: bold;')
        self.app_status_label.setText('录制已恢复')
    
    def update_status(self):
        """更新状态显示"""
        try:
            # 更新数据库状态
            if hasattr(self, 'db_manager'):
                db_info = self.db_manager.get_database_info()
                self.db_status_label.setText(f'数据库: {db_info["table_counts"]["recording_sessions"]}个会话')
                self.db_status_label.setStyleSheet('color: blue;')
            
        except Exception as e:
            self.db_status_label.setText('数据库: 连接失败')
            self.db_status_label.setStyleSheet('color: red;')
    def closeEvent(self, event):
        """窗口关闭事件处理"""
        # 如果正在录制，提示用户
        if self.recording_panel.is_recording:
            reply = QMessageBox.question(
                self, '确认退出', 
                '当前正在录制，是否停止录制并退出？',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.recording_panel.stop_recording()
            else:
                event.ignore()
                return
        
        # 停止定时器
        if hasattr(self, 'status_timer') and self.status_timer.isActive():
            self.status_timer.stop()
        
        self.logger.info("应用程序正在关闭")
        event.accept()
    
    def on_script_generated(self, script_path: str):
        """脚本生成事件处理"""
        from pathlib import Path
        self.app_status_label.setText(f'脚本已生成: {Path(script_path).name}')
        self.logger.info(f'脚本已生成: {script_path}')
    
    def on_script_executed(self, script_path: str, exit_code: int):
        """脚本执行事件处理"""
        from pathlib import Path
        if exit_code == 0:
            self.app_status_label.setText(f'脚本执行成功: {Path(script_path).name}')
        else:
            self.app_status_label.setText(f'脚本执行失败: {Path(script_path).name} (退出码: {exit_code})')
        
        self.logger.info(f'脚本执行完成: {script_path}, 退出码: {exit_code}')