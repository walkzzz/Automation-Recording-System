"""
Flask Web应用主文件
提供AutoKMR自动化录制系统的Web界面
"""

import os
import sys
import json
import argparse
from datetime import datetime
from typing import Dict, List, Optional
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import threading
import time

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from ..services.recording_engine import RecordingEngine
from ..services.script_generator import ScriptGenerator
from ..services.video_recorder import VideoRecorder
from ..database.database_manager import DatabaseManager
from ..utils.config import Config
from ..utils.logger import LoggerMixin


class AutoKMRWebApp(LoggerMixin):
    """AutoKMR Web应用类"""
    
    def __init__(self):
        """初始化Web应用"""
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = 'autokmr_secret_key_2024'
        
        # 启用CORS
        CORS(self.app)
        
        # 初始化SocketIO
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        
        # 初始化服务组件
        self.recording_engine = RecordingEngine()
        self.script_generator = ScriptGenerator()
        self.video_recorder = VideoRecorder()
        self.database_manager = DatabaseManager(str(Config.DEFAULT_DATABASE_PATH))
        
        # 初始化数据库
        self.database_manager.init_database()
        
        # 设置录制引擎的动作回调函数
        self.recording_engine.set_action_callback(self._on_action_recorded)
        
        # 录制状态
        self.current_session = None
        self.is_recording = False
        
        # 注册路由和事件
        self._register_routes()
        self._register_socket_events()
        
        self.logger.info("AutoKMR Web应用初始化完成")
    
    def _on_action_recorded(self, action):
        """录制动作的回调函数"""
        try:
            # 获取当前录制状态
            status = self.recording_engine.get_recording_status()
            
            # 实时通知前端动作计数更新
            self.socketio.emit('action_recorded', {
                'action_count': status['action_count'],
                'duration': f"{status['duration']:.2f}s",
                'action_type': action.action_type.value,
                'description': self.script_generator._get_action_description(action),
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            self.logger.error(f"动作回调失败: {e}")
    
    def _register_routes(self):
        """注册Flask路由"""
        
        @self.app.route('/')
        def index():
            """主页"""
            return render_template('index.html')
        
        @self.app.route('/api/sessions')
        def get_sessions():
            """获取录制会话列表"""
            try:
                sessions = self.database_manager.get_sessions_summary()
                return jsonify({
                    'success': True,
                    'sessions': sessions
                })
            except Exception as e:
                self.logger.error(f"获取会话列表失败: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/sessions/<session_id>')
        def get_session(session_id):
            """获取特定会话详情"""
            try:
                session = self.database_manager.get_session(session_id)
                if session:
                    return jsonify({
                        'success': True,
                        'session': session
                    })
                else:
                    return jsonify({
                        'success': False,
                        'error': '会话不存在'
                    }), 404
            except Exception as e:
                self.logger.error(f"获取会话详情失败: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/recording/start', methods=['POST'])
        def start_recording():
            """开始录制"""
            try:
                data = request.get_json() or {}
                session_name = data.get('session_name', f'Recording_{datetime.now().strftime("%Y%m%d_%H%M%S")}')
                
                if self.is_recording:
                    return jsonify({
                        'success': False,
                        'error': '录制已在进行中'
                    }), 400
                
                # 创建新会话
                self.current_session = self.database_manager.create_session(session_name)
                
                # 开始录制
                self.recording_engine.start_recording()
                self.is_recording = True
                
                # 通知前端录制开始
                self.socketio.emit('recording_started', {
                    'session_id': self.current_session['id'],
                    'session_name': session_name,
                    'timestamp': datetime.now().isoformat()
                })
                
                self.logger.info(f"开始录制会话: {session_name}")
                return jsonify({
                    'success': True,
                    'session_id': self.current_session['id'],
                    'message': '录制已开始'
                })
                
            except Exception as e:
                self.logger.error(f"开始录制失败: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/recording/pause', methods=['POST'])
        def pause_recording():
            """暂停录制"""
            try:
                if not self.is_recording:
                    return jsonify({
                        'success': False,
                        'error': '当前没有进行录制'
                    }), 400
                
                self.recording_engine.pause_recording()
                
                # 通知前端录制暂停
                self.socketio.emit('recording_paused', {
                    'timestamp': datetime.now().isoformat()
                })
                
                self.logger.info("录制已暂停")
                return jsonify({
                    'success': True,
                    'message': '录制已暂停'
                })
                
            except Exception as e:
                self.logger.error(f"暂停录制失败: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/recording/resume', methods=['POST'])
        def resume_recording():
            """恢复录制"""
            try:
                if not self.is_recording:
                    return jsonify({
                        'success': False,
                        'error': '当前没有进行录制'
                    }), 400
                
                self.recording_engine.resume_recording()
                
                # 通知前端录制恢复
                self.socketio.emit('recording_resumed', {
                    'timestamp': datetime.now().isoformat()
                })
                
                self.logger.info("录制已恢复")
                return jsonify({
                    'success': True,
                    'message': '录制已恢复'
                })
                
            except Exception as e:
                self.logger.error(f"恢复录制失败: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/recording/stop', methods=['POST'])
        def stop_recording():
            """停止录制"""
            try:
                if not self.is_recording:
                    return jsonify({
                        'success': False,
                        'error': '当前没有进行录制'
                    }), 400
                
                # 停止录制并获取动作列表
                actions = self.recording_engine.stop_recording()
                self.is_recording = False
                
                # 保存动作到数据库
                if self.current_session and actions:
                    for action in actions:
                        self.database_manager.add_action(
                            self.current_session['id'],
                            action
                        )
                
                # 通知前端录制停止
                self.socketio.emit('recording_stopped', {
                    'session_id': self.current_session['id'] if self.current_session else None,
                    'actions_count': len(actions) if actions else 0,
                    'timestamp': datetime.now().isoformat()
                })
                
                self.logger.info(f"录制已停止，共记录 {len(actions) if actions else 0} 个动作")
                return jsonify({
                    'success': True,
                    'actions_count': len(actions) if actions else 0,
                    'message': '录制已停止'
                })
                
            except Exception as e:
                self.logger.error(f"停止录制失败: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/scripts/generate', methods=['POST'])
        def generate_script():
            """生成脚本"""
            try:
                data = request.get_json() or {}
                session_id = data.get('session_id')
                
                if not session_id:
                    return jsonify({
                        'success': False,
                        'error': '缺少会话ID'
                    }), 400
                
                # 获取会话动作
                actions = self.database_manager.get_session_actions(session_id)
                
                if not actions:
                    return jsonify({
                        'success': False,
                        'error': '会话中没有动作记录'
                    }), 400
                
                # 生成脚本
                script_content = self.script_generator.generate_script(actions)
                script_path = self.script_generator.save_script_to_file(
                    script_content,
                    f"session_{session_id}_script.py"
                )
                
                # 转换Path对象为字符串以便JSON序列化
                script_path_str = str(script_path)
                
                # 通知前端脚本生成完成
                self.socketio.emit('script_generated', {
                    'session_id': session_id,
                    'script_path': script_path_str,
                    'timestamp': datetime.now().isoformat()
                })
                
                self.logger.info(f"脚本生成完成: {script_path}")
                return jsonify({
                    'success': True,
                    'script_path': script_path_str,
                    'script_content': script_content,
                    'message': '脚本生成完成'
                })
                
            except Exception as e:
                self.logger.error(f"生成脚本失败: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/recording/status')
        def get_recording_status():
            """获取录制状态"""
            try:
                # 获取录制引擎的实时状态
                engine_status = self.recording_engine.get_recording_status()
                
                return jsonify({
                    'success': True,
                    'is_recording': self.is_recording,
                    'is_paused': engine_status.get('is_paused', False),
                    'action_count': engine_status.get('action_count', 0),
                    'duration': f"{engine_status.get('duration', 0):.2f}s",
                    'current_session': self.current_session
                })
            except Exception as e:
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/sessions/<session_id>/description')
        def get_session_description(session_id):
            """获取会话操作描述"""
            try:
                # 获取会话动作
                actions = self.database_manager.get_session_actions(session_id)
                
                if not actions:
                    return jsonify({
                        'success': False,
                        'error': '会话中没有动作记录'
                    }), 400
                
                # 生成操作描述列表
                descriptions = []
                for i, action in enumerate(actions, 1):
                    desc = self.script_generator._get_action_description(action)
                    descriptions.append({
                        'step': i,
                        'timestamp': f"{action.timestamp:.3f}s",
                        'description': desc,
                        'action_type': action.action_type.value
                    })
                
                return jsonify({
                    'success': True,
                    'total_steps': len(descriptions),
                    'total_duration': f"{actions[-1].timestamp:.2f}s" if actions else "0s",
                    'descriptions': descriptions
                })
                
            except Exception as e:
                self.logger.error(f"获取会话描述失败: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
    
    def _register_socket_events(self):
        """注册SocketIO事件"""
        
        @self.socketio.on('connect')
        def handle_connect():
            """客户端连接"""
            emit('connected', {'message': '已连接到AutoKMR服务器'})
            self.logger.info("客户端已连接")
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """客户端断开连接"""
            self.logger.info("客户端已断开连接")
        
        @self.socketio.on('request_status')
        def handle_status_request():
            """请求状态更新"""
            emit('status_update', {
                'is_recording': self.is_recording,
                'is_paused': self.recording_engine.is_paused if hasattr(self.recording_engine, 'is_paused') else False,
                'current_session': self.current_session
            })
    
    def run(self, host='127.0.0.1', port=5000, debug=False):
        """运行Web应用"""
        self.logger.info(f"启动AutoKMR Web服务器 - http://{host}:{port}")
        self.socketio.run(self.app, host=host, port=port, debug=debug)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="AutoKMR Web应用")
    parser.add_argument('--host', default='127.0.0.1', help='服务器主机地址')
    parser.add_argument('--port', type=int, default=5000, help='服务器端口')
    parser.add_argument('--debug', action='store_true', help='调试模式')
    
    args = parser.parse_args()
    
    # 创建并运行Web应用
    app = AutoKMRWebApp()
    app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == '__main__':
    main()