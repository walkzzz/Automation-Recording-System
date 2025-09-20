# 设计文档

## 概述

自动化操作录制系统是一个基于Python的桌面应用程序，采用模块化架构设计。系统使用PyQt6作为GUI框架，SQLite作为本地数据库，集成多个Python库来实现操作录制、脚本生成和媒体处理功能。

## 架构

### 系统架构图

```mermaid
graph TB
    A[用户界面层 - PyQt6] --> B[业务逻辑层]
    B --> C[数据访问层]
    B --> D[录制引擎]
    B --> E[脚本生成器]
    B --> F[媒体处理器]
    
    C --> G[(SQLite数据库)]
    D --> H[系统API钩子]
    E --> I[Python代码模板]
    F --> J[视频编码器]
    
    subgraph "核心模块"
        D
        E
        F
    end
    
    subgraph "数据层"
        C
        G
    end
```

### 技术栈选择

- **GUI框架**: PyQt6 - 提供现代化的桌面应用界面
- **数据库**: SQLite - 轻量级本地数据库，无需额外配置
- **操作录制**: pynput - 跨平台的键盘鼠标事件监听
- **脚本执行**: subprocess + pyautogui - 安全的脚本执行环境
- **视频录制**: opencv-python + pyautogui - 屏幕录制和视频处理
- **代码生成**: Jinja2 - 模板引擎用于生成Python脚本

## 组件和接口

### 1. 用户界面组件

#### MainWindow (主窗口)
```python
class MainWindow(QMainWindow):
    def __init__(self):
        # 初始化主界面布局
        # 包含录制控制面板、脚本管理面板、设置面板
    
    def setup_ui(self):
        # 设置界面布局和控件
    
    def connect_signals(self):
        # 连接信号和槽函数
```

#### RecordingPanel (录制面板)
```python
class RecordingPanel(QWidget):
    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal(dict)  # 传递录制数据
    
    def start_recording(self):
        # 开始录制操作
    
    def stop_recording(self):
        # 停止录制并返回数据
    
    def update_status(self, status: str):
        # 更新录制状态显示
```

#### ScriptManagerPanel (脚本管理面板)
```python
class ScriptManagerPanel(QWidget):
    script_selected = pyqtSignal(int)  # 脚本ID
    
    def load_scripts(self):
        # 从数据库加载脚本列表
    
    def execute_script(self, script_id: int):
        # 执行选定的脚本
    
    def delete_script(self, script_id: int):
        # 删除脚本及相关数据
```

### 2. 业务逻辑组件

#### RecordingEngine (录制引擎)
```python
class RecordingEngine:
    def __init__(self):
        self.is_recording = False
        self.recorded_actions = []
        self.video_recorder = None
    
    def start_recording(self) -> bool:
        # 开始录制鼠标键盘操作和屏幕视频
    
    def stop_recording(self) -> dict:
        # 停止录制并返回录制数据
    
    def on_mouse_event(self, event):
        # 处理鼠标事件
    
    def on_keyboard_event(self, event):
        # 处理键盘事件
```

#### ScriptGenerator (脚本生成器)
```python
class ScriptGenerator:
    def __init__(self):
        self.template_env = jinja2.Environment()
    
    def generate_script(self, actions: list) -> str:
        # 根据录制的操作生成Python脚本
    
    def optimize_actions(self, actions: list) -> list:
        # 优化操作序列，合并连续操作
    
    def generate_coordinates(self, action: dict) -> str:
        # 生成坐标定位代码
```

#### VideoRecorder (视频录制器)
```python
class VideoRecorder:
    def __init__(self):
        self.is_recording = False
        self.output_file = None
        self.video_writer = None
    
    def start_recording(self, output_path: str) -> bool:
        # 开始屏幕录制
    
    def stop_recording(self) -> str:
        # 停止录制并返回视频文件路径
    
    def capture_frame(self):
        # 捕获屏幕帧
```

### 3. 数据访问组件

#### DatabaseManager (数据库管理器)
```python
class DatabaseManager:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.init_database()
    
    def save_recording_session(self, session_data: dict) -> int:
        # 保存录制会话数据
    
    def get_all_scripts(self) -> list:
        # 获取所有脚本记录
    
    def delete_script(self, script_id: int) -> bool:
        # 删除脚本及相关文件
    
    def update_script(self, script_id: int, content: str) -> bool:
        # 更新脚本内容
```

## 数据模型

### 数据库表结构

```sql
-- 录制会话表
CREATE TABLE recording_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    duration INTEGER NOT NULL,  -- 录制时长（秒）
    action_count INTEGER NOT NULL,  -- 操作步骤数量
    video_path VARCHAR(500),  -- 视频文件路径
    screenshots_path VARCHAR(500),  -- 截图文件夹路径
    script_content TEXT NOT NULL,  -- 生成的Python脚本
    metadata TEXT  -- JSON格式的元数据
);

-- 操作记录表
CREATE TABLE recorded_actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    action_type VARCHAR(50) NOT NULL,  -- 'mouse_click', 'mouse_move', 'key_press'
    timestamp REAL NOT NULL,  -- 相对于录制开始的时间戳
    x_coordinate INTEGER,  -- 鼠标X坐标
    y_coordinate INTEGER,  -- 鼠标Y坐标
    button VARCHAR(20),  -- 鼠标按键类型
    key_code VARCHAR(50),  -- 键盘按键代码
    key_char VARCHAR(10),  -- 键盘字符
    modifiers TEXT,  -- 修饰键（JSON格式）
    screenshot_path VARCHAR(500),  -- 关联的截图文件路径
    FOREIGN KEY (session_id) REFERENCES recording_sessions(id)
);

-- 用户设置表
CREATE TABLE user_settings (
    key VARCHAR(100) PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 数据传输对象

```python
@dataclass
class RecordedAction:
    action_type: str
    timestamp: float
    x_coordinate: Optional[int] = None
    y_coordinate: Optional[int] = None
    button: Optional[str] = None
    key_code: Optional[str] = None
    key_char: Optional[str] = None
    modifiers: Optional[dict] = None

@dataclass
class RecordingSession:
    id: Optional[int]
    name: str
    created_at: datetime
    duration: int
    action_count: int
    video_path: Optional[str]
    script_content: str
    actions: List[RecordedAction]
```

## 错误处理

### 错误类型定义

```python
class RecordingError(Exception):
    """录制过程中的错误"""
    pass

class ScriptGenerationError(Exception):
    """脚本生成错误"""
    pass

class DatabaseError(Exception):
    """数据库操作错误"""
    pass

class VideoRecordingError(Exception):
    """视频录制错误"""
    pass
```

### 错误处理策略

1. **录制错误处理**
   - 权限不足：提示用户以管理员身份运行
   - 设备占用：检测并提示关闭冲突应用
   - 存储空间不足：检查磁盘空间并提示清理

2. **脚本执行错误处理**
   - 语法错误：显示错误位置和建议修复
   - 运行时错误：提供错误日志和调试信息
   - 权限错误：提示所需权限和解决方案

3. **数据库错误处理**
   - 连接失败：尝试重新连接或重建数据库
   - 数据损坏：提供数据恢复选项
   - 磁盘空间不足：提示清理或更改存储位置

## 测试策略

### 单元测试

1. **录制引擎测试**
   - 模拟鼠标键盘事件的捕获
   - 测试事件过滤和去重逻辑
   - 验证录制数据的完整性

2. **脚本生成器测试**
   - 测试各种操作类型的代码生成
   - 验证生成脚本的语法正确性
   - 测试坐标优化算法

3. **数据库操作测试**
   - 测试CRUD操作的正确性
   - 验证数据完整性约束
   - 测试并发访问处理

### 集成测试

1. **端到端录制流程测试**
   - 完整的录制→生成→保存→执行流程
   - 测试不同操作序列的处理
   - 验证视频和脚本的同步性

2. **用户界面集成测试**
   - 测试界面响应性和稳定性
   - 验证用户操作流程的完整性
   - 测试错误情况下的界面表现

### 性能测试

1. **录制性能测试**
   - 长时间录制的内存使用情况
   - 高频操作的处理能力
   - 视频录制的CPU占用率

2. **数据库性能测试**
   - 大量数据的查询性能
   - 并发操作的处理能力
   - 数据库文件大小的增长趋势

### 兼容性测试

1. **操作系统兼容性**
   - Windows 10/11的不同版本
   - 不同屏幕分辨率和DPI设置
   - 多显示器环境的支持

2. **Python环境兼容性**
   - Python 3.8+ 版本兼容性
   - 依赖库版本兼容性
   - 虚拟环境中的运行测试