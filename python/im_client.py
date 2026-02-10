"""
腾讯云 IM Python 客户端

提供高层封装的 IM 客户端接口，简化 SDK 的使用。
"""

import os
import sys
import time
import threading
from typing import Optional, List, Callable, Any
from dataclasses import dataclass
from enum import IntEnum

from .im_callbacks import (
    IMCallbackHandler,
    Message,
    Conversation,
    ConnectStatus,
    LoginStatus,
    IMError,
)

# 尝试导入 C++ 模块
try:
    from .tencent_im import IMSDKWrapper, SDKConfig
    HAS_CPP_SDK = True
except ImportError:
    HAS_CPP_SDK = False
    IMSDKWrapper = None
    SDKConfig = None


# ============================================================
# Windows 消息处理（解决 SDK 回调问题）
# ============================================================

def _pump_windows_messages():
    """
    处理 Windows 消息队列
    
    IM SDK 在 Windows 上通过消息队列分发回调，
    Python 程序需要手动处理消息才能收到回调。
    """
    if sys.platform != 'win32':
        return
    
    try:
        import ctypes
        from ctypes import wintypes
        
        user32 = ctypes.windll.user32
        
        class MSG(ctypes.Structure):
            _fields_ = [
                ("hWnd", wintypes.HWND),
                ("message", wintypes.UINT),
                ("wParam", wintypes.WPARAM),
                ("lParam", wintypes.LPARAM),
                ("time", wintypes.DWORD),
                ("pt", wintypes.POINT),
            ]
        
        PM_REMOVE = 0x0001
        msg = MSG()
        
        # 处理所有待处理的消息
        while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_REMOVE):
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
    except Exception:
        pass  # 忽略错误，非 Windows 平台或权限问题


def _wait_with_message_pump(event: threading.Event, timeout: float, interval: float = 0.05) -> bool:
    """
    等待事件，同时处理 Windows 消息
    
    Args:
        event: 要等待的事件
        timeout: 超时时间（秒）
        interval: 消息处理间隔（秒）
    
    Returns:
        事件是否被设置
    """
    start_time = time.time()
    while not event.is_set():
        if time.time() - start_time >= timeout:
            return False
        _pump_windows_messages()
        time.sleep(interval)
    return True


@dataclass
class IMClientConfig:
    """客户端配置"""
    sdk_app_id: int
    log_path: str = "./im_logs"
    data_path: str = "./im_data"
    log_level: int = 3  # 0-None, 1-Error, 2-Warning, 3-Info, 4-Debug


class TencentIMClient:
    """
    腾讯云 IM 客户端
    
    提供简单易用的 IM 接口，封装了底层 C++ SDK 的复杂性。
    
    Example:
        >>> client = TencentIMClient(sdk_app_id=1400000000)
        >>> client.init()
        >>> 
        >>> # 设置监听器
        >>> client.on_message(lambda msgs: print(f"收到消息: {msgs}"))
        >>> 
        >>> # 登录
        >>> client.login("user_id", "user_sig")
        >>> 
        >>> # 发送消息
        >>> client.send_text_message("receiver", "Hello!")
        >>> 
        >>> # 退出
        >>> client.logout()
        >>> client.uninit()
    """
    
    def __init__(
        self,
        sdk_app_id: int,
        log_path: str = "./im_logs",
        data_path: str = "./im_data",
        log_level: int = 3,
    ):
        """
        初始化客户端
        
        Args:
            sdk_app_id: 腾讯云 IM 应用 ID
            log_path: 日志存储路径
            data_path: 数据存储路径
            log_level: 日志级别 (0-None, 1-Error, 2-Warning, 3-Info, 4-Debug)
        """
        self._config = IMClientConfig(
            sdk_app_id=sdk_app_id,
            log_path=log_path,
            data_path=data_path,
            log_level=log_level,
        )
        
        self._wrapper: Optional[Any] = None
        self._callback_handler = IMCallbackHandler()
        self._initialized = False
        self._logged_in = False
        self._current_user_id = ""
        
        # 同步事件
        self._login_event = threading.Event()
        self._logout_event = threading.Event()
        self._send_event = threading.Event()
        
        self._last_error: Optional[IMError] = None
    
    @property
    def is_initialized(self) -> bool:
        """是否已初始化"""
        return self._initialized
    
    @property
    def is_logged_in(self) -> bool:
        """是否已登录"""
        return self._logged_in
    
    @property
    def current_user_id(self) -> str:
        """当前登录用户 ID"""
        return self._current_user_id
    
    @property
    def sdk_version(self) -> str:
        """获取 SDK 版本"""
        if HAS_CPP_SDK and self._wrapper:
            return self._wrapper.get_version()
        return "stub-1.0.0"
    
    # ============ 初始化相关 ============
    
    def init(self) -> bool:
        """
        初始化 SDK
        
        Returns:
            是否成功
        """
        if self._initialized:
            print("[IMClient] Already initialized")
            return True
        
        # 创建目录
        os.makedirs(self._config.log_path, exist_ok=True)
        os.makedirs(self._config.data_path, exist_ok=True)
        
        if HAS_CPP_SDK:
            self._wrapper = IMSDKWrapper()
            config = SDKConfig(
                self._config.log_path,
                self._config.data_path,
                self._config.log_level
            )
            
            result = self._wrapper.init(self._config.sdk_app_id, config)
            
            if result:
                # 设置监听器
                self._setup_listeners()
                self._initialized = True
                print(f"[IMClient] SDK initialized, version: {self.sdk_version}")
            
            return result
        else:
            # Stub 模式
            print("[IMClient] SDK initialized (stub mode)")
            self._initialized = True
            return True
    
    def uninit(self):
        """反初始化 SDK"""
        if not self._initialized:
            return
        
        if self._logged_in:
            self.logout()
        
        if HAS_CPP_SDK and self._wrapper:
            self._wrapper.uninit()
        
        self._callback_handler.stop()
        self._initialized = False
        print("[IMClient] SDK uninitialized")
    
    def _setup_listeners(self):
        """设置内部监听器"""
        if not self._wrapper:
            return
        
        # 消息监听
        self._wrapper.set_message_listener(self._callback_handler.handle_cpp_messages)
        
        # 连接状态监听
        self._wrapper.set_connect_listener(self._callback_handler.handle_cpp_connect)
        
        # 会话监听
        self._wrapper.set_conversation_listener(self._callback_handler.handle_cpp_conversations)
    
    # ============ 登录登出 ============
    
    def login(
        self,
        user_id: str,
        user_sig: str,
        timeout: float = 10.0,
    ) -> bool:
        """
        登录 IM
        
        Args:
            user_id: 用户 ID
            user_sig: 用户签名
            timeout: 超时时间（秒）
            
        Returns:
            是否成功
        """
        if not self._initialized:
            raise IMError(-1, "SDK not initialized")
        
        if self._logged_in:
            print(f"[IMClient] Already logged in as {self._current_user_id}")
            return True
        
        self._login_event.clear()
        self._last_error = None
        
        def on_success():
            self._logged_in = True
            self._current_user_id = user_id
            self._login_event.set()
            print(f"[IMClient] Login success: {user_id}")
        
        def on_error(code: int, message: str):
            self._last_error = IMError(code, message)
            self._login_event.set()
            print(f"[IMClient] Login failed: [{code}] {message}")
        
        if HAS_CPP_SDK and self._wrapper:
            self._wrapper.login(user_id, user_sig, on_success, on_error)
        else:
            # Stub 模式
            on_success()
        
        # 等待结果（使用消息 pump 以接收 Windows 回调）
        if _wait_with_message_pump(self._login_event, timeout):
            if self._last_error:
                raise self._last_error
            return True
        else:
            raise IMError(-2, "Login timeout")
    
    def login_async(
        self,
        user_id: str,
        user_sig: str,
        on_success: Optional[Callable[[], None]] = None,
        on_error: Optional[Callable[[int, str], None]] = None,
    ):
        """
        异步登录 IM
        
        Args:
            user_id: 用户 ID
            user_sig: 用户签名
            on_success: 成功回调
            on_error: 失败回调
        """
        if not self._initialized:
            if on_error:
                on_error(-1, "SDK not initialized")
            return
        
        def _on_success():
            self._logged_in = True
            self._current_user_id = user_id
            if on_success:
                on_success()
        
        def _on_error(code: int, message: str):
            if on_error:
                on_error(code, message)
        
        if HAS_CPP_SDK and self._wrapper:
            self._wrapper.login(user_id, user_sig, _on_success, _on_error)
        else:
            _on_success()
    
    def logout(self, timeout: float = 5.0) -> bool:
        """
        登出 IM
        
        Args:
            timeout: 超时时间（秒）
            
        Returns:
            是否成功
        """
        if not self._logged_in:
            return True
        
        self._logout_event.clear()
        self._last_error = None
        
        def on_success():
            self._logged_in = False
            self._current_user_id = ""
            self._logout_event.set()
            print("[IMClient] Logout success")
        
        def on_error(code: int, message: str):
            self._last_error = IMError(code, message)
            self._logout_event.set()
            print(f"[IMClient] Logout failed: [{code}] {message}")
        
        if HAS_CPP_SDK and self._wrapper:
            self._wrapper.logout(on_success, on_error)
        else:
            on_success()
        
        # 等待结果（使用消息 pump 以接收 Windows 回调）
        if _wait_with_message_pump(self._logout_event, timeout):
            if self._last_error:
                raise self._last_error
            return True
        else:
            raise IMError(-2, "Logout timeout")
    
    # ============ 消息发送 ============
    
    def send_text_message(
        self,
        to_user_id: str,
        text: str,
        timeout: float = 10.0,
    ) -> bool:
        """
        发送文本消息（单聊）
        
        Args:
            to_user_id: 接收者用户 ID
            text: 文本内容
            timeout: 超时时间（秒）
            
        Returns:
            是否成功
        """
        if not self._logged_in:
            raise IMError(-1, "Not logged in")
        
        self._send_event.clear()
        self._last_error = None
        
        def on_success():
            self._send_event.set()
            print(f"[IMClient] Message sent to {to_user_id}")
        
        def on_error(code: int, message: str):
            self._last_error = IMError(code, message)
            self._send_event.set()
            print(f"[IMClient] Send failed: [{code}] {message}")
        
        if HAS_CPP_SDK and self._wrapper:
            self._wrapper.send_text_message(to_user_id, text, on_success, on_error)
        else:
            print(f"[IMClient] (stub) Send to {to_user_id}: {text}")
            on_success()
        
        # 等待结果（使用消息 pump 以接收 Windows 回调）
        if _wait_with_message_pump(self._send_event, timeout):
            if self._last_error:
                raise self._last_error
            return True
        else:
            raise IMError(-2, "Send message timeout")
    
    def send_text_message_async(
        self,
        to_user_id: str,
        text: str,
        on_success: Optional[Callable[[], None]] = None,
        on_error: Optional[Callable[[int, str], None]] = None,
    ):
        """
        异步发送文本消息（单聊）
        
        Args:
            to_user_id: 接收者用户 ID
            text: 文本内容
            on_success: 成功回调
            on_error: 失败回调
        """
        if not self._logged_in:
            if on_error:
                on_error(-1, "Not logged in")
            return
        
        if HAS_CPP_SDK and self._wrapper:
            self._wrapper.send_text_message(to_user_id, text, on_success, on_error)
        else:
            print(f"[IMClient] (stub) Send to {to_user_id}: {text}")
            if on_success:
                on_success()
    
    def send_group_message(
        self,
        group_id: str,
        text: str,
        timeout: float = 10.0,
    ) -> bool:
        """
        发送群聊文本消息
        
        Args:
            group_id: 群组 ID
            text: 文本内容
            timeout: 超时时间（秒）
            
        Returns:
            是否成功
        """
        if not self._logged_in:
            raise IMError(-1, "Not logged in")
        
        self._send_event.clear()
        self._last_error = None
        
        def on_success():
            self._send_event.set()
            print(f"[IMClient] Group message sent to {group_id}")
        
        def on_error(code: int, message: str):
            self._last_error = IMError(code, message)
            self._send_event.set()
        
        if HAS_CPP_SDK and self._wrapper:
            self._wrapper.send_group_text_message(group_id, text, on_success, on_error)
        else:
            print(f"[IMClient] (stub) Send to group {group_id}: {text}")
            on_success()
        
        # 等待结果（使用消息 pump 以接收 Windows 回调）
        if _wait_with_message_pump(self._send_event, timeout):
            if self._last_error:
                raise self._last_error
            return True
        else:
            raise IMError(-2, "Send message timeout")
    
    # ============ 会话和消息获取 ============
    
    def get_conversation_list(
        self,
        count: int = 20,
        next_seq: int = 0,
    ) -> List[Conversation]:
        """
        获取会话列表
        
        Args:
            count: 获取数量
            next_seq: 分页标识
            
        Returns:
            会话列表
        """
        if not self._logged_in:
            raise IMError(-1, "Not logged in")
        
        result = []
        event = threading.Event()
        error_holder = [None]
        
        def on_callback(conversations):
            result.extend([Conversation.from_cpp(c) for c in conversations])
            event.set()
        
        def on_error(code: int, message: str):
            error_holder[0] = IMError(code, message)
            event.set()
        
        if HAS_CPP_SDK and self._wrapper:
            self._wrapper.get_conversation_list(next_seq, count, on_callback, on_error)
        else:
            event.set()
        
        event.wait(10.0)
        
        if error_holder[0]:
            raise error_holder[0]
        
        return result
    
    def get_history_messages(
        self,
        conversation_id: str,
        count: int = 20,
        last_msg_id: str = "",
    ) -> List[Message]:
        """
        获取历史消息
        
        Args:
            conversation_id: 会话 ID
            count: 获取数量
            last_msg_id: 最后一条消息 ID（用于分页）
            
        Returns:
            消息列表
        """
        if not self._logged_in:
            raise IMError(-1, "Not logged in")
        
        result = []
        event = threading.Event()
        error_holder = [None]
        
        def on_callback(messages):
            result.extend([Message.from_cpp(m) for m in messages])
            event.set()
        
        def on_error(code: int, message: str):
            error_holder[0] = IMError(code, message)
            event.set()
        
        if HAS_CPP_SDK and self._wrapper:
            self._wrapper.get_history_message_list(
                conversation_id, count, last_msg_id, on_callback, on_error
            )
        else:
            event.set()
        
        event.wait(10.0)
        
        if error_holder[0]:
            raise error_holder[0]
        
        return result
    
    # ============ 监听器注册 ============
    
    def on_message(self, callback: Callable[[List[Message]], None]):
        """
        注册消息监听器
        
        Args:
            callback: 消息回调函数
        """
        self._callback_handler.on_message(callback)
        return self
    
    def on_conversation(self, callback: Callable[[List[Conversation]], None]):
        """
        注册会话变更监听器
        
        Args:
            callback: 会话回调函数
        """
        self._callback_handler.on_conversation(callback)
        return self
    
    def on_connect(self, callback: Callable[[ConnectStatus], None]):
        """
        注册连接状态监听器
        
        Args:
            callback: 连接状态回调函数
        """
        self._callback_handler.on_connect(callback)
        return self
    
    def on_error(self, callback: Callable[[int, str], None]):
        """
        注册错误监听器
        
        Args:
            callback: 错误回调函数
        """
        self._callback_handler.on_error(callback)
        return self
    
    # ============ 上下文管理器支持 ============
    
    def __enter__(self):
        """进入上下文"""
        self.init()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文"""
        self.uninit()
        return False
