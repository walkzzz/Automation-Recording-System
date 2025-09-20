"""
视频录制器模块
负责录制屏幕视频
"""

import cv2
import numpy as np
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple, Dict, Any, List
from PIL import ImageGrab

from ..utils.logger import LoggerMixin
from ..utils.exceptions import VideoRecordingError
from ..utils.config import Config


class VideoRecorder(LoggerMixin):
    """
    视频录制器类
    负责录制屏幕操作视频
    """
    
    def __init__(self):
        super().__init__()
        self.is_recording = False
        self.output_file: Optional[str] = None
        self.video_writer: Optional[cv2.VideoWriter] = None
        self.recording_thread: Optional[threading.Thread] = None
        
        # 录制参数
        self.fps = Config.DEFAULT_VIDEO_FPS
        self.quality = Config.DEFAULT_VIDEO_QUALITY
        self.screen_size: Optional[Tuple[int, int]] = None
        self.recording_region: Optional[Tuple[int, int, int, int]] = None  # (x, y, width, height)
        
        # 线程控制
        self._stop_event = threading.Event()
        self._lock = threading.RLock()
        
        self.logger.info("视频录制器初始化完成")
    
    def start_recording(
        self, 
        output_path: str, 
        fps: Optional[int] = None,
        quality: Optional[str] = None,
        region: Optional[Tuple[int, int, int, int]] = None
    ) -> bool:
        """
        开始视频录制
        
        Args:
            output_path: 输出视频文件路径
            fps: 帧率，默认使用配置值
            quality: 视频质量，默认使用配置值
            region: 录制区域(x, y, width, height)，默认全屏
        
        Returns:
            bool: 是否成功开始录制
        
        Raises:
            VideoRecordingError: 视频录制启动失败时抛出
        """
        with self._lock:
            if self.is_recording:
                self.logger.warning("视频录制已在进行中")
                return False
            
            try:
                # 设置参数
                self.fps = fps or self.fps
                self.quality = quality or self.quality
                self.recording_region = region
                self.output_file = output_path
                
                # 确保输出目录存在
                output_path_obj = Path(output_path)
                output_path_obj.parent.mkdir(parents=True, exist_ok=True)
                
                # 获取屏幕尺寸
                self.screen_size = self._get_screen_size()
                if not self.screen_size:
                    raise VideoRecordingError("无法获取屏幕尺寸")
                
                # 初始化视频写入器
                self._setup_video_writer()
                
                # 重置停止事件
                self._stop_event.clear()
                
                # 启动录制线程
                self.recording_thread = threading.Thread(
                    target=self._recording_loop,
                    name="VideoRecordingThread"
                )
                self.recording_thread.daemon = True
                self.recording_thread.start()
                
                self.is_recording = True
                
                self.logger.info(
                    f"视频录制已开始，输出: {output_path}，"
                    f"FPS: {self.fps}，尺寸: {self.screen_size}"
                )
                
                return True
                
            except Exception as e:
                self.logger.error(f"启动视频录制失败: {e}")
                self._cleanup()
                raise VideoRecordingError(f"无法启动视频录制: {e}")
    
    def stop_recording(self) -> Optional[str]:
        """
        停止视频录制
        
        Returns:
            Optional[str]: 录制完成的视频文件路径，失败时返回None
        """
        with self._lock:
            if not self.is_recording:
                self.logger.warning("当前没有进行视频录制")
                return None
            
            try:
                # 设置停止事件
                self._stop_event.set()
                
                # 等待录制线程结束
                if self.recording_thread and self.recording_thread.is_alive():
                    self.recording_thread.join(timeout=5.0)
                    if self.recording_thread.is_alive():
                        self.logger.warning("录制线程未能正常结束")
                
                # 清理资源
                self._cleanup()
                
                output_file = self.output_file
                self.is_recording = False
                self.output_file = None
                
                self.logger.info(f"视频录制已停止，文件: {output_file}")
                
                # 验证文件是否成功创建
                if output_file and Path(output_file).exists():
                    return output_file
                else:
                    self.logger.warning("视频文件未成功创建")
                    return None
                    
            except Exception as e:
                self.logger.error(f"停止视频录制失赅: {e}")
                return None
    
    def capture_screenshot(self, output_path: str) -> bool:
        """
        捕获屏幕截图
        
        Args:
            output_path: 截图保存路径
        
        Returns:
            bool: 是否成功保存截图
        """
        try:
            # 确保输出目录存在
            output_path_obj = Path(output_path)
            output_path_obj.parent.mkdir(parents=True, exist_ok=True)
            
            # 捕获屏幕
            if self.recording_region:
                x, y, width, height = self.recording_region
                screenshot = ImageGrab.grab(bbox=(x, y, x + width, y + height))
            else:
                screenshot = ImageGrab.grab()
            
            # 保存截图
            screenshot.save(output_path)
            
            self.logger.info(f"截图已保存: {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"截图失败: {e}")
            return False
    
    def _get_screen_size(self) -> Optional[Tuple[int, int]]:
        """获取屏幕尺寸"""
        try:
            if self.recording_region:
                _, _, width, height = self.recording_region
                return (width, height)
            else:
                # 获取全屏尺寸
                screenshot = ImageGrab.grab()
                return screenshot.size
        except Exception as e:
            self.logger.error(f"获取屏幕尺寸失败: {e}")
            return None
    
    def _setup_video_writer(self):
        """设置视频写入器"""
        try:
            # 设置编码器
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            
            # 设置尺寸
            width, height = self.screen_size
            
            # 创建视频写入器
            self.video_writer = cv2.VideoWriter(
                self.output_file,
                fourcc,
                float(self.fps),
                (width, height)
            )
            
            if not self.video_writer.isOpened():
                raise VideoRecordingError("无法初始化视频写入器")
            
            self.logger.debug(f"视频写入器初始化成功，FPS: {self.fps}，尺寸: {width}x{height}")
            
        except Exception as e:
            self.logger.error(f"设置视频写入器失败: {e}")
            raise VideoRecordingError(f"无法设置视频写入器: {e}")
    
    def _recording_loop(self):
        """录制循环"""
        try:
            frame_interval = 1.0 / self.fps
            last_frame_time = time.time()
            
            self.logger.debug("开始视频录制循环")
            
            while not self._stop_event.is_set():
                try:
                    current_time = time.time()
                    
                    # 控制帧率
                    if current_time - last_frame_time < frame_interval:
                        time.sleep(0.001)  # 短暂休眠
                        continue
                    
                    # 捕获屏幕
                    if self.recording_region:
                        x, y, width, height = self.recording_region
                        screenshot = ImageGrab.grab(bbox=(x, y, x + width, y + height))
                    else:
                        screenshot = ImageGrab.grab()
                    
                    # 转换为OpenCV格式
                    frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
                    
                    # 写入视频
                    if self.video_writer and self.video_writer.isOpened():
                        self.video_writer.write(frame)
                    
                    last_frame_time = current_time
                    
                except Exception as e:
                    self.logger.error(f"录制帧失败: {e}")
                    # 继续循环，不中断录制
                    time.sleep(0.1)
            
            self.logger.debug("视频录制循环结束")
            
        except Exception as e:
            self.logger.error(f"录制循环发生错误: {e}")
        finally:
            # 确保清理资源
            self._cleanup()
    
    def _cleanup(self):
        """清理资源"""
        try:
            if self.video_writer:
                self.video_writer.release()
                self.video_writer = None
                self.logger.debug("视频写入器已释放")
        except Exception as e:
            self.logger.error(f"清理视频写入器失败: {e}")
    
    def set_fps(self, fps: int):
        """设置FPS"""
        if fps <= 0 or fps > 60:
            raise ValueError("FPS必须在1-60之间")
        self.fps = fps
        self.logger.debug(f"FPS设置为: {fps}")
    
    def set_quality(self, quality: str):
        """设置视频质量"""
        valid_qualities = ['low', 'medium', 'high']
        if quality not in valid_qualities:
            raise ValueError(f"质量必须是: {valid_qualities}")
        self.quality = quality
        self.logger.debug(f"视频质量设置为: {quality}")
    
    def set_recording_region(self, x: int, y: int, width: int, height: int):
        """设置录制区域"""
        if width <= 0 or height <= 0:
            raise ValueError("宽度和高度必须大于0")
        
        self.recording_region = (x, y, width, height)
        self.logger.debug(f"录制区域设置为: ({x}, {y}, {width}, {height})")
    
    def clear_recording_region(self):
        """清除录制区域（全屏录制）"""
        self.recording_region = None
        self.logger.debug("已清除录制区域，将进行全屏录制")
    
    def get_recording_status(self) -> Dict[str, Any]:
        """获取录制状态信息"""
        with self._lock:
            return {
                'is_recording': self.is_recording,
                'output_file': self.output_file,
                'fps': self.fps,
                'quality': self.quality,
                'screen_size': self.screen_size,
                'recording_region': self.recording_region,
                'thread_alive': self.recording_thread.is_alive() if self.recording_thread else False
            }
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的视频格式"""
        return Config.get_supported_video_formats()
    
    def __del__(self):
        """析构函数，确保资源清理"""
        try:
            if self.is_recording:
                self._stop_event.set()
                self._cleanup()
        except Exception:
            pass