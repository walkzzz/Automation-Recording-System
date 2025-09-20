# 自动化操作录制系统 (Automation Recording System)

一个集操作录制、脚本生成、存储管理于一体的综合性系统。该系统提供直观的操作界面，允许用户录制鼠标和键盘操作，自动生成Python自动化测试脚本，并提供完整的脚本管理功能。

## 功能特性

- **操作录制**: 实时录制鼠标点击、移动和键盘输入操作
- **视频录制**: 同步录制屏幕操作视频，便于回顾和调试
- **脚本生成**: 自动将录制的操作转换为可执行的Python脚本
- **数据管理**: 完整的录制数据、脚本和视频存储管理
- **脚本管理**: 查看、执行、修改和删除已保存的脚本
- **用户界面**: 直观易用的图形界面
- **系统配置**: 灵活的系统设置和用户偏好配置

## 系统要求

- Python 3.8 或更高版本
- Windows 10/11 操作系统
- 至少 4GB 内存
- 500MB 可用磁盘空间

## 安装

### 使用 pip 安装

```bash
pip install automation-recording-system
```

### 从源码安装

```bash
git clone https://github.com/automation-recording-system/automation-recording-system.git
cd automation-recording-system
pip install -e .
```

### 开发环境安装

```bash
git clone https://github.com/automation-recording-system/automation-recording-system.git
cd automation-recording-system
pip install -e ".[dev]"
```

## 快速开始

### 启动应用程序

```bash
automation-recording-system
```

或者使用Python模块方式：

```bash
python -m automation_recording_system
```

### 基本使用流程

1. **开始录制**: 点击"开始录制"按钮开始捕获操作
2. **执行操作**: 在屏幕上执行需要录制的鼠标和键盘操作
3. **停止录制**: 点击"停止录制"按钮结束录制
4. **生成脚本**: 系统自动生成对应的Python脚本
5. **管理脚本**: 在脚本管理界面查看、执行或修改生成的脚本

## 项目结构

```
automation_recording_system/
├── __init__.py                 # 包初始化
├── main.py                     # 应用程序入口
├── models/                     # 数据模型
│   ├── __init__.py
│   ├── recording_models.py     # 录制相关数据模型
│   └── user_settings.py        # 用户设置模型
├── services/                   # 业务逻辑服务
│   ├── __init__.py
│   ├── recording_engine.py     # 录制引擎
│   ├── script_generator.py     # 脚本生成器
│   └── video_recorder.py       # 视频录制器
├── ui/                         # 用户界面
│   ├── __init__.py
│   ├── main_window.py          # 主窗口
│   ├── recording_panel.py      # 录制面板
│   └── script_manager_panel.py # 脚本管理面板
├── database/                   # 数据访问层
│   ├── __init__.py
│   ├── database_manager.py     # 数据库管理器
│   └── migrations.py           # 数据库迁移
└── utils/                      # 工具模块
    ├── __init__.py
    ├── config.py               # 配置管理
    ├── logger.py               # 日志配置
    └── exceptions.py           # 异常定义
```

## 开发

### 设置开发环境

```bash
# 克隆仓库
git clone https://github.com/automation-recording-system/automation-recording-system.git
cd automation-recording-system

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装开发依赖
pip install -e ".[dev]"
```

### 运行测试

```bash
# 运行所有测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=automation_recording_system

# 运行特定测试
pytest tests/test_models.py
```

### 代码格式化

```bash
# 格式化代码
black automation_recording_system/

# 检查代码风格
flake8 automation_recording_system/

# 类型检查
mypy automation_recording_system/
```

## 配置

系统配置文件位于用户目录下的 `.automation_recording_system/settings.json`。

主要配置项包括：

- **录制设置**: 视频帧率、音频质量、截图选项等
- **脚本设置**: 默认库、注释选项、坐标模式等
- **存储设置**: 保存路径、自动保存、存储限制等
- **界面设置**: 主题、语言、窗口大小等
- **快捷键设置**: 录制控制快捷键配置

## 许可证

本项目采用 MIT 许可证。详见 [LICENSE](LICENSE) 文件。

## 贡献

欢迎贡献代码！请阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 了解贡献指南。

## 支持

如果遇到问题或有功能建议，请在 [GitHub Issues](https://github.com/automation-recording-system/automation-recording-system/issues) 中提交。

## 更新日志

详见 [CHANGELOG.md](CHANGELOG.md) 文件。