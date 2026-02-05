"""
IM SDK 回调处理模块

提供消息、会话、连接状态等事件的回调处理机制。
"""

from typing import Callable, List, Optional, Any
from dataclasses import dataclass, field
from enum import IntEnum
import threading
import queue
import time


class ConnectStatus(IntEnum):
    """连接状态"""
    CONNECTING = 0      # 连接中
    CONNECTED = 1       # 已连接
    DISCONNECTED = 2    # 断开连接


class LoginStatus(IntEnum):
    """登录状态"""
    LOGOUT = 0          # 未登录
    LOGGED_IN = 1       # 已登录
    LOGGING_IN = 2      # 登录中


@dataclass
class Message:
    """消息数据类"""
    msg_id: str = ""
    sender: str = ""
    text: str = ""
    timestamp: int = 0
    msg_type: int = 0
    is_self: bool = False
    conversation_id: str = ""
    
    @classmethod
    def from_cpp(cls, cpp_msg) -> 'Message':
        """从 C++ MessageContent 转换"""
        return cls(
            msg_id=cpp_msg.msg_id,
            sender=cpp_msg.sender,
            text=cpp_msg.text,
            timestamp=cpp_msg.timestamp,
            msg_type=cpp_msg.msg_type,
            is_self=cpp_msg.is_self,
        )


@dataclass
class Conversation:
    """会话数据类"""
    conversation_id: str = ""
    user_id: str = ""
    group_id: str = ""
    show_name: str = ""
    unread_count: int = 0
    conv_type: int = 0  # 1-单聊, 2-群聊
    last_message: Optional[Message] = None
    
    @classmethod
    def from_cpp(cls, cpp_conv) -> 'Conversation':
        """从 C++ ConversationInfo 转换"""
        last_msg = None
        if hasattr(cpp_conv, 'last_message'):
            last_msg = Message.from_cpp(cpp_conv.last_message)
        
        return cls(
            conversation_id=cpp_conv.conversation_id,
            user_id=cpp_conv.user_id,
            group_id=cpp_conv.group_id,
            show_name=cpp_conv.show_name,
            unread_count=cpp_conv.unread_count,
            conv_type=cpp_conv.type,
            last_message=last_msg,
        )


# 回调函数类型定义
MessageListener = Callable[[List[Message]], None]
ConversationListener = Callable[[List[Conversation]], None]
ConnectListener = Callable[[ConnectStatus], None]
ErrorListener = Callable[[int, str], None]


class IMCallbackHandler:
    """
    IM 回调处理器
    
    管理和分发 SDK 的各种回调事件。
    支持在主线程或单独的回调线程中处理事件。
    
    Example:
        >>> handler = IMCallbackHandler()
        >>> handler.on_message(lambda msgs: print(f"收到 {len(msgs)} 条消息"))
        >>> handler.on_connect(lambda status: print(f"连接状态: {status}"))
    """
    
    def __init__(self, use_callback_thread: bool = False):
        """
        初始化回调处理器
        
        Args:
            use_callback_thread: 是否使用单独的回调线程处理事件
        """
        self._message_listeners: List[MessageListener] = []
        self._conversation_listeners: List[ConversationListener] = []
        self._connect_listeners: List[ConnectListener] = []
        self._error_listeners: List[ErrorListener] = []
        
        self._use_callback_thread = use_callback_thread
        self._callback_queue: queue.Queue = queue.Queue()
        self._callback_thread: Optional[threading.Thread] = None
        self._running = False
        
        if use_callback_thread:
            self._start_callback_thread()
    
    def _start_callback_thread(self):
        """启动回调处理线程"""
        self._running = True
        self._callback_thread = threading.Thread(
            target=self._callback_loop,
            daemon=True,
            name="IM-Callback-Thread"
        )
        self._callback_thread.start()
    
    def _callback_loop(self):
        """回调处理循环"""
        while self._running:
            try:
                callback, args = self._callback_queue.get(timeout=0.1)
                callback(*args)
            except queue.Empty:
                continue
            except Exception as e:
                print(f"[IMCallback] Error in callback: {e}")
    
    def stop(self):
        """停止回调处理线程"""
        self._running = False
        if self._callback_thread:
            self._callback_thread.join(timeout=1.0)
    
    def _dispatch(self, callback: Callable, *args):
        """分发回调"""
        if self._use_callback_thread:
            self._callback_queue.put((callback, args))
        else:
            try:
                callback(*args)
            except Exception as e:
                print(f"[IMCallback] Error in callback: {e}")
    
    # ============ 消息监听 ============
    
    def on_message(self, listener: MessageListener):
        """
        注册消息监听器
        
        Args:
            listener: 消息回调函数，参数为消息列表
        """
        self._message_listeners.append(listener)
        return self
    
    def off_message(self, listener: MessageListener):
        """移除消息监听器"""
        if listener in self._message_listeners:
            self._message_listeners.remove(listener)
        return self
    
    def _notify_message(self, messages: List[Message]):
        """通知消息事件"""
        for listener in self._message_listeners:
            self._dispatch(listener, messages)
    
    def handle_cpp_messages(self, cpp_messages):
        """处理 C++ SDK 返回的消息"""
        messages = [Message.from_cpp(m) for m in cpp_messages]
        self._notify_message(messages)
    
    # ============ 会话监听 ============
    
    def on_conversation(self, listener: ConversationListener):
        """
        注册会话变更监听器
        
        Args:
            listener: 会话回调函数，参数为会话列表
        """
        self._conversation_listeners.append(listener)
        return self
    
    def off_conversation(self, listener: ConversationListener):
        """移除会话监听器"""
        if listener in self._conversation_listeners:
            self._conversation_listeners.remove(listener)
        return self
    
    def _notify_conversation(self, conversations: List[Conversation]):
        """通知会话变更事件"""
        for listener in self._conversation_listeners:
            self._dispatch(listener, conversations)
    
    def handle_cpp_conversations(self, cpp_conversations):
        """处理 C++ SDK 返回的会话"""
        conversations = [Conversation.from_cpp(c) for c in cpp_conversations]
        self._notify_conversation(conversations)
    
    # ============ 连接状态监听 ============
    
    def on_connect(self, listener: ConnectListener):
        """
        注册连接状态监听器
        
        Args:
            listener: 连接状态回调函数，参数为 ConnectStatus
        """
        self._connect_listeners.append(listener)
        return self
    
    def off_connect(self, listener: ConnectListener):
        """移除连接状态监听器"""
        if listener in self._connect_listeners:
            self._connect_listeners.remove(listener)
        return self
    
    def _notify_connect(self, status: ConnectStatus):
        """通知连接状态变更"""
        for listener in self._connect_listeners:
            self._dispatch(listener, status)
    
    def handle_cpp_connect(self, status: int):
        """处理 C++ SDK 返回的连接状态"""
        self._notify_connect(ConnectStatus(status))
    
    # ============ 错误监听 ============
    
    def on_error(self, listener: ErrorListener):
        """
        注册错误监听器
        
        Args:
            listener: 错误回调函数，参数为 (error_code, error_message)
        """
        self._error_listeners.append(listener)
        return self
    
    def off_error(self, listener: ErrorListener):
        """移除错误监听器"""
        if listener in self._error_listeners:
            self._error_listeners.remove(listener)
        return self
    
    def _notify_error(self, code: int, message: str):
        """通知错误事件"""
        for listener in self._error_listeners:
            self._dispatch(listener, code, message)
    
    def handle_cpp_error(self, code: int, message: str):
        """处理 C++ SDK 返回的错误"""
        self._notify_error(code, message)


class AsyncCallbackHandler:
    """
    异步回调处理器
    
    将 SDK 的回调转换为 asyncio 兼容的 Future/协程。
    """
    
    def __init__(self):
        self._pending_futures = {}
        self._lock = threading.Lock()
    
    def create_callbacks(self, future_id: str):
        """
        创建成功/失败回调对
        
        Returns:
            (on_success, on_error) 回调函数元组
        """
        import asyncio
        
        loop = asyncio.get_event_loop()
        future = loop.create_future()
        
        with self._lock:
            self._pending_futures[future_id] = future
        
        def on_success():
            def _complete():
                with self._lock:
                    f = self._pending_futures.pop(future_id, None)
                if f and not f.done():
                    f.set_result(True)
            loop.call_soon_threadsafe(_complete)
        
        def on_error(code: int, message: str):
            def _complete():
                with self._lock:
                    f = self._pending_futures.pop(future_id, None)
                if f and not f.done():
                    f.set_exception(IMError(code, message))
            loop.call_soon_threadsafe(_complete)
        
        return on_success, on_error, future


class IMError(Exception):
    """IM SDK 错误"""
    
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")
