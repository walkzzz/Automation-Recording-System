# AutoKMR 自动化录制系统完善设计

## 项目概述

AutoKMR 是一个集操作录制、脚本生成、存储管理于一体的综合性自动化系统。当前项目已具备良好的架构基础，但核心功能尚未完全实现。本设计文档旨在指导项目的进一步完善和功能实现。

### 当前状态分析

**已完成部分：**
- ✅ 项目结构设计完整
- ✅ 基础配置管理
- ✅ 数据模型定义
- ✅ 主窗口框架
- ✅ 包管理和依赖配置
- ✅ 测试框架搭建

**待实现部分：**
- ❌ 核心录制引擎功能
- ❌ 用户界面组件
- ❌ 脚本生成器
- ❌ 视频录制功能
- ❌ 数据库操作实现
- ❌ 脚本管理功能

## 技术架构

### 系统分层架构

```mermaid
graph TB
    A[用户界面层] --> B[服务层]
    B --> C[数据访问层]
    B --> D[工具层]
    
    A1[MainWindow] --> A
    A2[RecordingPanel] --> A
    A3[ScriptManagerPanel] --> A
    
    B1[RecordingEngine] --> B
    B2[ScriptGenerator] --> B
    B3[VideoRecorder] --> B
    
    C1[DatabaseManager] --> C
    C2[DataAccess] --> C
    
    D1[Config] --> D
    D2[Logger] --> D
    D3[Exceptions] --> D
```

### 核心组件关系

```mermaid
classDiagram
    class MainWindow {
        +setup_ui()
        +connect_signals()
        +show_recording_panel()
        +show_script_manager()
    }
    
    class RecordingEngine {
        +start_recording()
        +stop_recording()
        +pause_recording()
        +get_recorded_actions()
    }
    
    class ScriptGenerator {
        +generate_script()
        +save_script()
        +load_template()
    }
    
    class VideoRecorder {
        +start_video_recording()
        +stop_video_recording()
        +save_video()
    }
    
    class DatabaseManager {
        +save_recording()
        +load_recordings()
        +delete_recording()
    }
    
    MainWindow --> RecordingEngine
    MainWindow --> ScriptGenerator
    MainWindow --> VideoRecorder
    RecordingEngine --> DatabaseManager
    ScriptGenerator --> DatabaseManager
```

## 核心功能模块设计

### 1. 录制引擎模块 (RecordingEngine)

#### 功能职责
- 监听鼠标和键盘事件
- 记录操作时间戳和坐标
- 管理录制状态（开始/停止/暂停）
- 事件过滤和优化

#### 技术实现要点

**鼠标事件捕获：**
```mermaid
sequenceDigram
    participant User
    participant RecordingEngine
    participant MouseListener
    participant ActionRecorder
    
    User->>RecordingEngine: start_recording()
    RecordingEngine->>MouseListener: 启动监听
    MouseListener->>ActionRecorder: 记录鼠标事件
    ActionRecorder->>RecordingEngine: 返回RecordedAction
```

**键盘事件处理：**
- 使用 pynput 库监听全局键盘事件
- 支持组合键识别（Ctrl+C, Alt+Tab等）
- 特殊按键处理（方向键、功能键等）
- 输入法状态检测

#### 数据结构设计

| 字段名 | 类型 | 描述 |
|--------|------|------|
| action_type | ActionType | 操作类型（鼠标点击/移动/键盘输入） |
| timestamp | float | 操作时间戳 |
| coordinates | Tuple[int, int] | 屏幕坐标 |
| button | Optional[str] | 鼠标按键或键盘按键 |
| text | Optional[str] | 输入的文本内容 |
| modifiers | List[str] | 修饰键（Ctrl, Alt, Shift） |

### 2. 用户界面模块 (UI Components)

#### 主窗口设计 (MainWindow)

**布局结构：**
```mermaid
graph TD
    A[MainWindow] --> B[MenuBar]
    A --> C[ToolBar]
    A --> D[CentralWidget]
    A --> E[StatusBar]
    
    D --> F[RecordingPanel]
    D --> G[ScriptManagerPanel]
    D --> H[VideoPreviewPanel]
```

**菜单栏功能：**
- 文件菜单：新建、打开、保存、导出
- 编辑菜单：撤销、重做、设置
- 视图菜单：面板切换、主题选择
- 帮助菜单：关于、文档、更新

#### 录制面板设计 (RecordingPanel)

**控制按钮组：**
| 按钮 | 功能 | 快捷键 |
|------|------|--------|
| 开始录制 | 启动录制 | F9 |
| 停止录制 | 结束录制 | F10 |
| 暂停录制 | 暂停/恢复 | F11 |
| 截图 | 手动截图 | F12 |

**状态显示区域：**
- 录制时长实时显示
- 已录制操作数量
- 当前录制状态指示
- 存储空间使用情况

#### 脚本管理面板设计 (ScriptManagerPanel)

**功能布局：**
```mermaid
graph LR
    A[脚本列表] --> B[脚本预览]
    A --> C[脚本执行]
    B --> D[脚本编辑]
    C --> E[执行日志]
```

### 3. 脚本生成模块 (ScriptGenerator)

#### 生成策略
- **基础策略**: 直接坐标映射
- **智能策略**: 元素识别 + 相对定位
- **混合策略**: 结合OCR和图像识别

#### 模板引擎设计

**脚本模板结构：**
```python
# 模板变量
{
    "imports": ["import pyautogui", "import time"],
    "setup_code": ["pyautogui.PAUSE = 0.5"],
    "actions": [action_list],
    "cleanup_code": ["print('脚本执行完成')"]
}
```

**代码生成流程：**
```mermaid
flowchart TD
    A[录制数据] --> B[动作分析]
    B --> C[坐标优化]
    C --> D[模板渲染]
    D --> E[代码格式化]
    E --> F[生成脚本文件]
```

### 4. 视频录制模块 (VideoRecorder)

#### 技术实现
- 使用 OpenCV 进行屏幕捕获
- 支持多种视频格式（MP4, AVI, MOV）
- 可配置帧率和分辨率
- 音频录制集成（可选）

#### 录制参数配置

| 参数 | 默认值 | 说明 |
|------|--------|------|
| 帧率 | 24 FPS | 视频帧率 |
| 分辨率 | 自动检测 | 屏幕分辨率 |
| 编码格式 | H.264 | 视频编码 |
| 质量 | 中等 | 压缩质量 |

#### 同步机制
- 视频时间戳与操作时间戳对齐
- 支持录制区域选择
- 鼠标光标高亮显示
- 按键提示显示

### 5. 数据管理模块 (Database)

#### 数据库表设计

**recordings 表：**
| 字段 | 类型 | 描述 |
|------|------|------|
| id | INTEGER PRIMARY KEY | 录制ID |
| name | TEXT NOT NULL | 录制名称 |
| description | TEXT | 录制描述 |
| created_at | TIMESTAMP | 创建时间 |
| duration | INTEGER | 录制时长（秒） |
| actions_count | INTEGER | 操作数量 |
| video_path | TEXT | 视频文件路径 |
| script_path | TEXT | 脚本文件路径 |

**actions 表：**
| 字段 | 类型 | 描述 |
|------|------|------|
| id | INTEGER PRIMARY KEY | 动作ID |
| recording_id | INTEGER | 关联录制ID |
| action_type | TEXT | 动作类型 |
| timestamp | REAL | 时间戳 |
| x_coordinate | INTEGER | X坐标 |
| y_coordinate | INTEGER | Y坐标 |
| button | TEXT | 按键信息 |
| text_content | TEXT | 文本内容 |
| modifiers | TEXT | 修饰键（JSON） |

#### 数据访问接口

**CRUD 操作：**
```python
# 录制管理接口
create_recording(name, description) -> Recording
get_recording(recording_id) -> Recording
update_recording(recording_id, **kwargs) -> bool
delete_recording(recording_id) -> bool
list_recordings(limit, offset) -> List[Recording]

# 动作管理接口
save_actions(recording_id, actions) -> bool
get_actions(recording_id) -> List[RecordedAction]
```

## 用户交互流程

### 录制工作流

```mermaid
flowchart TD
    A[启动应用] --> B[选择录制模式]
    B --> C{包含视频录制?}
    C -->|是| D[配置录制参数]
    C -->|否| E[开始录制]
    D --> E
    E --> F[执行操作]
    F --> G[停止录制]
    G --> H[生成脚本]
    H --> I[保存录制]
    I --> J{需要编辑脚本?}
    J -->|是| K[脚本编辑器]
    J -->|否| L[完成]
    K --> L
```

### 脚本管理工作流

```mermaid
flowchart TD
    A[打开脚本管理] --> B[浏览脚本列表]
    B --> C{选择操作}
    C -->|查看| D[脚本预览]
    C -->|执行| E[运行脚本]
    C -->|编辑| F[脚本编辑]
    C -->|删除| G[确认删除]
    D --> H[返回列表]
    E --> I[查看执行日志]
    F --> J[保存修改]
    G --> K[删除完成]
    I --> H
    J --> H
    K --> H
```

## 配置系统设计

### 配置文件结构

```json
{
  "recording": {
    "video_enabled": true,
    "video_fps": 24,
    "video_quality": "medium",
    "audio_enabled": false,
    "auto_save": true,
    "capture_cursor": true
  },
  "script_generation": {
    "default_library": "pyautogui",
    "coordinate_mode": "absolute",
    "add_comments": true,
    "delay_between_actions": 0.5,
    "error_handling": true
  },
  "ui": {
    "theme": "default",
    "language": "zh-CN",
    "window_size": [1200, 800],
    "remember_window_state": true
  },
  "hotkeys": {
    "start_recording": "F9",
    "stop_recording": "F10",
    "pause_recording": "F11",
    "take_screenshot": "F12"
  },
  "storage": {
    "data_directory": "~/.automation_recording_system",
    "max_storage_size": "1GB",
    "auto_cleanup_days": 30,
    "backup_enabled": false
  }
}
```

### 配置管理接口

```python
class ConfigManager:
    def get(self, key_path: str, default=None)
    def set(self, key_path: str, value)
    def save(self) -> bool
    def reload(self) -> bool
    def reset_to_defaults(self) -> bool
```

## 错误处理与日志

### 异常分类

| 异常类型 | 基类 | 用途 |
|----------|------|------|
| RecordingError | AutomationRecordingSystemError | 录制相关错误 |
| ScriptGenerationError | AutomationRecordingSystemError | 脚本生成错误 |
| DatabaseError | AutomationRecordingSystemError | 数据库操作错误 |
| ConfigError | AutomationRecordingSystemError | 配置相关错误 |
| VideoRecordingError | AutomationRecordingSystemError | 视频录制错误 |

### 日志级别配置

```python
# 日志配置
LOGGING_CONFIG = {
    'DEBUG': '详细调试信息',
    'INFO': '常规操作信息',
    'WARNING': '警告信息',
    'ERROR': '错误信息',
    'CRITICAL': '严重错误'
}
```

## 性能优化策略

### 录制性能优化
- **事件过滤**: 过滤无意义的鼠标移动
- **批量处理**: 缓存事件批量写入数据库
- **内存管理**: 大型录制的分段处理
- **多线程**: UI线程与录制线程分离

### 视频录制优化
- **硬件加速**: 利用GPU编码（如可用）
- **分辨率适配**: 根据内容自动调整分辨率
- **压缩算法**: 实时压缩减少存储空间
- **区域录制**: 只录制操作区域

### 数据库优化
- **索引优化**: 为常用查询字段建立索引
- **连接池**: 数据库连接复用
- **批量操作**: 减少数据库事务次数
- **定期维护**: 自动清理过期数据

## 测试策略

### 单元测试覆盖

```mermaid
graph TD
    A[Models] --> A1[RecordingModels]
    A --> A2[UserSettings]
    
    B[Services] --> B1[RecordingEngine]
    B --> B2[ScriptGenerator]
    B --> B3[VideoRecorder]
    
    C[Database] --> C1[DatabaseManager]
    C --> C2[DataAccess]
    
    D[Utils] --> D1[Config]
    D --> D2[Logger]
    D --> D3[Exceptions]
```

### 集成测试场景

| 测试场景 | 覆盖功能 | 预期结果 |
|----------|----------|----------|
| 完整录制流程 | 录制→生成→保存 | 成功生成可执行脚本 |
| 视频同步录制 | 视频+操作录制 | 视频与操作时间同步 |
| 脚本执行验证 | 生成的脚本执行 | 重现原始操作 |
| 数据持久化 | 数据保存与恢复 | 数据完整性保证 |
| 配置管理 | 配置修改与应用 | 配置正确生效 |

### 用户接受测试

**测试用例设计：**
1. **新用户初次使用流程**
2. **复杂操作录制测试**
3. **长时间录制稳定性测试**
4. **多窗口操作录制测试**
5. **脚本编辑和修改测试**

## 部署与发布

### 打包配置

```python
# setup.py 关键配置
setup(
    name="automation-recording-system",
    entry_points={
        'console_scripts': [
            'automation-recording-system=automation_recording_system.main:main',
        ],
    },
    package_data={
        'automation_recording_system': [
            'templates/*.j2',
            'ui/resources/*',
            'translations/*.qm'
        ]
    }
)
```

### 依赖管理

**核心依赖版本锁定：**
- PyQt6 >= 6.5.0
- pynput >= 1.7.6
- pyautogui >= 0.9.54
- opencv-python >= 4.8.0
- pillow >= 10.0.0

### 发布流程

```mermaid
flowchart LR
    A[代码提交] --> B[自动测试]
    B --> C[构建包]
    C --> D[版本标记]
    D --> E[发布到PyPI]
    E --> F[更新文档]
```