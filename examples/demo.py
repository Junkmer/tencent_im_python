#!/usr/bin/env python3
"""
腾讯云 IM Python SDK 使用示例

演示如何使用 Python 调用腾讯云 IM C++ SDK 进行：
1. 初始化和登录
2. 发送和接收消息
3. 会话管理
4. 监听器使用
"""

import os
import sys
import time
import threading
import ctypes

# 添加项目根目录到 Python 路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from python.im_client import TencentIMClient
from python.im_callbacks import ConnectStatus, Message, Conversation
from python.user_sig import gen_user_sig


# ============================================================
# Windows 消息泵（用于接收 SDK 回调）
# ============================================================

def pump_windows_messages():
    """处理 Windows 消息队列，使 SDK 回调能够被触发"""
    if sys.platform != 'win32':
        return
    
    try:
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
        
        while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_REMOVE):
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
    except Exception:
        pass


def wait_with_pump(event: threading.Event, timeout: float, interval: float = 0.05) -> bool:
    """等待事件的同时处理 Windows 消息"""
    start_time = time.time()
    while not event.is_set():
        if time.time() - start_time >= timeout:
            return False
        pump_windows_messages()
        time.sleep(interval)
    return True


# ============================================================
# 配置信息（请替换为您的实际配置）
# ============================================================

# 从腾讯云控制台获取
SDK_APP_ID = 1400000000  # 替换为您的 SDKAppID
SECRET_KEY = "your_secret_key"  # 替换为您的密钥

# 测试用户
USER_ID = "test_user_001"
TARGET_USER_ID = "test_user_002"


# ============================================================
# 示例 1: 基本使用
# ============================================================

def basic_example():
    """基本使用示例"""
    print("\n" + "=" * 60)
    print("示例 1: 基本使用")
    print("=" * 60)
    
    # 创建客户端
    client = TencentIMClient(
        sdk_app_id=SDK_APP_ID,
        log_path="./im_logs",
        data_path="./im_data",
        log_level=3,  # Info 级别
    )
    
    try:
        # 初始化
        print("[Demo] Initializing SDK...")
        if not client.init():
            print("[Demo] SDK initialization failed!")
            return
        
        print(f"[Demo] SDK version: {client.sdk_version}")
        
        # 生成 UserSig
        print("[Demo] Generating UserSig...")
        user_sig = gen_user_sig(SDK_APP_ID, SECRET_KEY, USER_ID)
        print(f"[Demo] UserSig: {user_sig[:50]}...")
        
        # 登录
        print(f"[Demo] Logging in as {USER_ID}...")
        client.login(USER_ID, user_sig)
        print(f"[Demo] Login success! Current user: {client.current_user_id}")
        
        # 发送消息
        print(f"[Demo] Sending message to {TARGET_USER_ID}...")
        client.send_text_message(TARGET_USER_ID, "Hello from Python!")
        print("[Demo] Message sent!")
        
        # 等待一会儿
        time.sleep(2)
        
        # 登出
        print("[Demo] Logging out...")
        client.logout()
        print("[Demo] Logout success!")
        
    except Exception as e:
        print(f"[Demo] Error: {e}")
    finally:
        # 反初始化
        print("[Demo] Uninitializing SDK...")
        client.uninit()
        print("[Demo] Done!")


# ============================================================
# 示例 2: 使用上下文管理器
# ============================================================

def context_manager_example():
    """使用上下文管理器的示例"""
    print("\n" + "=" * 60)
    print("示例 2: 使用上下文管理器")
    print("=" * 60)
    
    user_sig = gen_user_sig(SDK_APP_ID, SECRET_KEY, USER_ID)
    
    # 使用 with 语句自动管理生命周期
    with TencentIMClient(sdk_app_id=SDK_APP_ID) as client:
        print(f"[Demo] SDK initialized, version: {client.sdk_version}")
        
        client.login(USER_ID, user_sig)
        print(f"[Demo] Logged in as {client.current_user_id}")
        
        client.send_text_message(TARGET_USER_ID, "Hello with context manager!")
        print("[Demo] Message sent!")
        
        client.logout()
        print("[Demo] Logged out!")
    
    print("[Demo] Context exited, SDK automatically uninitialized")


# ============================================================
# 示例 3: 监听器使用
# ============================================================

def listener_example():
    """监听器使用示例"""
    print("\n" + "=" * 60)
    print("示例 3: 监听器使用")
    print("=" * 60)
    
    # 消息计数器
    message_count = 0
    stop_event = threading.Event()
    
    def on_message(messages):
        """消息回调"""
        nonlocal message_count
        for msg in messages:
            message_count += 1
            print(f"[Listener] 收到消息 #{message_count}:")
            print(f"           发送者: {msg.sender}")
            print(f"           内容: {msg.text}")
            print(f"           时间: {msg.timestamp}")
    
    def on_connect(status):
        """连接状态回调"""
        status_names = {
            ConnectStatus.CONNECTING: "连接中",
            ConnectStatus.CONNECTED: "已连接",
            ConnectStatus.DISCONNECTED: "已断开",
        }
        print(f"[Listener] 连接状态变化: {status_names.get(status, status)}")
    
    def on_conversation(conversations):
        """会话变化回调"""
        print(f"[Listener] 会话变化，共 {len(conversations)} 个会话")
        for conv in conversations:
            print(f"           - {conv.show_name}: 未读 {conv.unread_count}")
    
    def on_error(code, message):
        """错误回调"""
        print(f"[Listener] 错误: [{code}] {message}")
    
    # 创建客户端并注册监听器
    client = TencentIMClient(sdk_app_id=SDK_APP_ID)
    
    # 链式调用注册监听器
    (client
        .on_message(on_message)
        .on_connect(on_connect)
        .on_conversation(on_conversation)
        .on_error(on_error))
    
    try:
        client.init()
        
        user_sig = gen_user_sig(SDK_APP_ID, SECRET_KEY, USER_ID)
        client.login(USER_ID, user_sig)
        
        print("[Demo] 监听中... 按 Ctrl+C 退出")
        
        # 持续监听
        while not stop_event.is_set():
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n[Demo] 收到退出信号")
    finally:
        client.logout()
        client.uninit()


# ============================================================
# 示例 4: 异步发送消息
# ============================================================

def async_example():
    """异步操作示例"""
    print("\n" + "=" * 60)
    print("示例 4: 异步操作")
    print("=" * 60)
    
    client = TencentIMClient(sdk_app_id=SDK_APP_ID)
    
    # 用于同步的事件
    login_done = threading.Event()
    send_done = threading.Event()
    
    try:
        client.init()
        
        user_sig = gen_user_sig(SDK_APP_ID, SECRET_KEY, USER_ID)
        
        # 异步登录
        def on_login_success():
            print("[Async] 登录成功!")
            login_done.set()
        
        def on_login_error(code, msg):
            print(f"[Async] 登录失败: [{code}] {msg}")
            login_done.set()
        
        print("[Async] 开始异步登录...")
        client.login_async(USER_ID, user_sig, on_login_success, on_login_error)
        
        # 等待登录完成（使用消息泵以接收 Windows 回调）
        wait_with_pump(login_done, timeout=10)
        
        if client.is_logged_in:
            # 异步发送消息
            messages_sent = 0
            
            def on_send_success():
                nonlocal messages_sent
                messages_sent += 1
                print(f"[Async] 消息 #{messages_sent} 发送成功!")
                if messages_sent >= 3:
                    send_done.set()
            
            def on_send_error(code, msg):
                print(f"[Async] 消息发送失败: [{code}] {msg}")
            
            # 连续发送 3 条消息
            print("[Async] 开始异步发送消息...")
            for i in range(3):
                client.send_text_message_async(
                    TARGET_USER_ID,
                    f"Async message #{i + 1}",
                    on_send_success,
                    on_send_error
                )
            
            # 等待所有消息发送完成（使用消息泵以接收 Windows 回调）
            wait_with_pump(send_done, timeout=30)
            
            client.logout()
            
    finally:
        client.uninit()


# ============================================================
# 示例 5: 获取会话和历史消息
# ============================================================

def conversation_example():
    """会话和历史消息示例"""
    print("\n" + "=" * 60)
    print("示例 5: 会话和历史消息")
    print("=" * 60)
    
    client = TencentIMClient(sdk_app_id=SDK_APP_ID)
    
    try:
        client.init()
        
        user_sig = gen_user_sig(SDK_APP_ID, SECRET_KEY, USER_ID)
        client.login(USER_ID, user_sig)
        
        # 获取会话列表
        print("[Demo] 获取会话列表...")
        conversations = client.get_conversation_list(count=10)
        
        print(f"[Demo] 共 {len(conversations)} 个会话:")
        for i, conv in enumerate(conversations, 1):
            conv_type = "单聊" if conv.conv_type == 1 else "群聊"
            print(f"  {i}. [{conv_type}] {conv.show_name} - 未读: {conv.unread_count}")
            
            # 获取该会话的历史消息
            if conv.conversation_id:
                print(f"     获取历史消息...")
                messages = client.get_history_messages(
                    conv.conversation_id,
                    count=5
                )
                
                for msg in messages:
                    direction = "→" if msg.is_self else "←"
                    print(f"     {direction} {msg.sender}: {msg.text}")
        
        client.logout()
        
    finally:
        client.uninit()


# ============================================================
# 主函数
# ============================================================

def main():
    """主函数"""
    print("=" * 60)
    print("腾讯云 IM Python SDK 演示程序")
    print("=" * 60)
    
    print("\n请选择要运行的示例:")
    print("  1. 基本使用")
    print("  2. 使用上下文管理器")
    print("  3. 监听器使用")
    print("  4. 异步操作")
    print("  5. 会话和历史消息")
    print("  0. 运行所有示例")
    print("  q. 退出")
    
    while True:
        choice = input("\n请输入选项: ").strip().lower()
        
        if choice == 'q':
            print("再见!")
            break
        elif choice == '1':
            basic_example()
        elif choice == '2':
            context_manager_example()
        elif choice == '3':
            listener_example()
        elif choice == '4':
            async_example()
        elif choice == '5':
            conversation_example()
        elif choice == '0':
            basic_example()
            context_manager_example()
            async_example()
            conversation_example()
            print("\n所有示例运行完成!")
        else:
            print("无效选项，请重新输入")


if __name__ == "__main__":
    main()
