#!/usr/bin/env python3
"""
腾讯云 IM Python SDK - 控制台演示（带详细日志）

在控制台中演示 IM SDK 的使用，带有彩色日志输出。
"""

import sys
import os
import time
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from python.im_client import TencentIMClient
from python.im_callbacks import ConnectStatus
from python.user_sig import gen_user_sig, decode_user_sig


# ========== 彩色日志工具 ==========

class Colors:
    """终端颜色代码"""
    RESET = "\033[0m"
    BOLD = "\033[1m"
    
    # 前景色
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"
    
    # 亮色
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"
    
    # 背景色
    BG_BLACK = "\033[40m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"


class Logger:
    """彩色日志类"""
    
    @staticmethod
    def _timestamp():
        return datetime.now().strftime("%H:%M:%S.%f")[:-3]
    
    @staticmethod
    def info(msg: str):
        print(f"{Colors.CYAN}[{Logger._timestamp()}]{Colors.RESET} "
              f"{Colors.BRIGHT_CYAN}[INFO]{Colors.RESET} {msg}")
    
    @staticmethod
    def success(msg: str):
        print(f"{Colors.CYAN}[{Logger._timestamp()}]{Colors.RESET} "
              f"{Colors.BRIGHT_GREEN}[SUCCESS]{Colors.RESET} {Colors.GREEN}{msg}{Colors.RESET}")
    
    @staticmethod
    def warn(msg: str):
        print(f"{Colors.CYAN}[{Logger._timestamp()}]{Colors.RESET} "
              f"{Colors.BRIGHT_YELLOW}[WARN]{Colors.RESET} {Colors.YELLOW}{msg}{Colors.RESET}")
    
    @staticmethod
    def error(msg: str):
        print(f"{Colors.CYAN}[{Logger._timestamp()}]{Colors.RESET} "
              f"{Colors.BRIGHT_RED}[ERROR]{Colors.RESET} {Colors.RED}{msg}{Colors.RESET}")
    
    @staticmethod
    def debug(msg: str):
        print(f"{Colors.CYAN}[{Logger._timestamp()}]{Colors.RESET} "
              f"{Colors.WHITE}[DEBUG]{Colors.RESET} {Colors.WHITE}{msg}{Colors.RESET}")
    
    @staticmethod
    def msg_sent(to_user: str, text: str):
        print(f"{Colors.CYAN}[{Logger._timestamp()}]{Colors.RESET} "
              f"{Colors.BRIGHT_BLUE}[发送]{Colors.RESET} "
              f"{Colors.BLUE}我 → {to_user}: {text}{Colors.RESET}")
    
    @staticmethod
    def msg_received(from_user: str, text: str):
        print(f"{Colors.CYAN}[{Logger._timestamp()}]{Colors.RESET} "
              f"{Colors.BRIGHT_GREEN}[收到]{Colors.RESET} "
              f"{Colors.GREEN}{from_user} → 我: {text}{Colors.RESET}")
    
    @staticmethod
    def separator(title: str = ""):
        if title:
            padding = (50 - len(title)) // 2
            print(f"\n{Colors.MAGENTA}{'═' * padding} {title} {'═' * padding}{Colors.RESET}\n")
        else:
            print(f"\n{Colors.MAGENTA}{'═' * 60}{Colors.RESET}\n")


# ========== 演示逻辑 ==========

def print_banner():
    """打印横幅"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║      腾讯云 IM Python SDK - 控制台演示                       ║
║      Tencent Cloud IM Python SDK Console Demo                ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(f"{Colors.BRIGHT_CYAN}{banner}{Colors.RESET}")


def demo_user_sig():
    """演示 UserSig 生成"""
    Logger.separator("UserSig 生成演示")
    
    SDK_APP_ID = 1400000000
    SECRET_KEY = "your_secret_key_12345"
    USER_ID = "demo_user"
    
    Logger.info(f"SDKAppID: {SDK_APP_ID}")
    Logger.info(f"UserID: {USER_ID}")
    Logger.info(f"SecretKey: {'*' * 10}...")
    
    Logger.debug("正在生成 UserSig...")
    user_sig = gen_user_sig(SDK_APP_ID, SECRET_KEY, USER_ID)
    Logger.success(f"UserSig 生成成功!")
    Logger.debug(f"UserSig: {user_sig[:40]}...")
    
    Logger.debug("正在解码 UserSig...")
    decoded = decode_user_sig(user_sig)
    Logger.success("UserSig 解码成功!")
    Logger.info(f"  - SDK App ID: {decoded['sdk_app_id']}")
    Logger.info(f"  - User ID: {decoded['user_id']}")
    Logger.info(f"  - 创建时间: {datetime.fromtimestamp(decoded['create_time'])}")
    Logger.info(f"  - 有效期: {decoded['expire'] // 86400} 天")
    Logger.info(f"  - 剩余时间: {decoded['remaining_seconds'] // 86400} 天")
    
    return user_sig


def demo_client_operations():
    """演示客户端操作"""
    Logger.separator("客户端操作演示")
    
    SDK_APP_ID = 1400000000
    SECRET_KEY = "your_secret_key_12345"
    USER_ID = "console_demo_user"
    TARGET_USER = "friend_user"
    GROUP_ID = "demo_group_001"
    
    # 消息计数
    stats = {"sent": 0, "received": 0, "errors": 0}
    
    # ===== 回调函数 =====
    def on_message(messages):
        for msg in messages:
            stats["received"] += 1
            Logger.msg_received(msg.sender, msg.text)
    
    def on_connect(status):
        status_names = {
            ConnectStatus.CONNECTING: "🔄 连接中...",
            ConnectStatus.CONNECTED: "✅ 已连接",
            ConnectStatus.DISCONNECTED: "❌ 已断开",
        }
        Logger.info(f"连接状态: {status_names.get(status, status)}")
    
    def on_error(code, message):
        stats["errors"] += 1
        Logger.error(f"错误 [{code}]: {message}")
    
    # ===== 创建客户端 =====
    Logger.info("创建 TencentIMClient 实例...")
    client = TencentIMClient(
        sdk_app_id=SDK_APP_ID,
        log_path="./console_logs",
        data_path="./console_data",
        log_level=4  # Debug
    )
    
    # 注册监听器
    Logger.info("注册事件监听器...")
    client.on_message(on_message)
    client.on_connect(on_connect)
    client.on_error(on_error)
    Logger.success("监听器注册完成")
    
    try:
        # ===== 初始化 =====
        Logger.separator("步骤 1: 初始化 SDK")
        Logger.info("正在初始化 SDK...")
        
        start_time = time.time()
        result = client.init()
        elapsed = (time.time() - start_time) * 1000
        
        if result:
            Logger.success(f"SDK 初始化成功! (耗时 {elapsed:.1f}ms)")
            Logger.info(f"SDK 版本: {client.sdk_version}")
        else:
            Logger.error("SDK 初始化失败!")
            return
        
        # ===== 生成 UserSig =====
        Logger.separator("步骤 2: 生成 UserSig")
        Logger.debug("正在生成 UserSig...")
        user_sig = gen_user_sig(SDK_APP_ID, SECRET_KEY, USER_ID)
        Logger.success("UserSig 生成成功")
        
        # ===== 登录 =====
        Logger.separator("步骤 3: 用户登录")
        Logger.info(f"正在登录用户: {USER_ID}...")
        
        start_time = time.time()
        client.login(USER_ID, user_sig)
        elapsed = (time.time() - start_time) * 1000
        
        Logger.success(f"登录成功! (耗时 {elapsed:.1f}ms)")
        Logger.info(f"当前用户: {client.current_user_id}")
        Logger.info(f"登录状态: {'✅ 已登录' if client.is_logged_in else '❌ 未登录'}")
        
        # ===== 发送单聊消息 =====
        Logger.separator("步骤 4: 发送单聊消息")
        
        messages_to_send = [
            "Hello from Python! 🐍",
            "这是腾讯云 IM Python SDK 演示",
            "支持中文和 emoji 😊",
        ]
        
        for i, msg in enumerate(messages_to_send, 1):
            Logger.info(f"发送第 {i} 条消息...")
            start_time = time.time()
            client.send_text_message(TARGET_USER, msg)
            elapsed = (time.time() - start_time) * 1000
            stats["sent"] += 1
            Logger.msg_sent(TARGET_USER, msg)
            Logger.debug(f"发送耗时: {elapsed:.1f}ms")
            time.sleep(0.3)  # 稍微间隔一下
        
        Logger.success(f"单聊消息发送完成! 共 {len(messages_to_send)} 条")
        
        # ===== 发送群聊消息 =====
        Logger.separator("步骤 5: 发送群聊消息")
        Logger.info(f"向群组 {GROUP_ID} 发送消息...")
        
        client.send_group_message(GROUP_ID, "大家好，这是群消息测试！")
        stats["sent"] += 1
        Logger.msg_sent(f"[群]{GROUP_ID}", "大家好，这是群消息测试！")
        Logger.success("群聊消息发送完成!")
        
        # ===== 获取会话列表 =====
        Logger.separator("步骤 6: 获取会话列表")
        Logger.info("正在获取会话列表...")
        
        conversations = client.get_conversation_list(count=10)
        Logger.success(f"获取到 {len(conversations)} 个会话")
        
        if conversations:
            for i, conv in enumerate(conversations, 1):
                conv_type = "单聊" if conv.conv_type == 1 else "群聊"
                Logger.info(f"  {i}. [{conv_type}] {conv.show_name} - 未读: {conv.unread_count}")
        else:
            Logger.info("  (暂无会话)")
        
        # ===== 模拟等待消息 =====
        Logger.separator("步骤 7: 等待消息")
        Logger.info("等待接收消息... (2秒)")
        time.sleep(2)
        
        # ===== 登出 =====
        Logger.separator("步骤 8: 用户登出")
        Logger.info("正在登出...")
        
        start_time = time.time()
        client.logout()
        elapsed = (time.time() - start_time) * 1000
        
        Logger.success(f"登出成功! (耗时 {elapsed:.1f}ms)")
        Logger.info(f"登录状态: {'✅ 已登录' if client.is_logged_in else '❌ 未登录'}")
        
    except Exception as e:
        Logger.error(f"发生异常: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # ===== 清理 =====
        Logger.separator("步骤 9: 清理资源")
        Logger.info("正在释放 SDK 资源...")
        client.uninit()
        Logger.success("SDK 资源已释放")
        
        # ===== 统计 =====
        Logger.separator("统计信息")
        Logger.info(f"📤 发送消息: {stats['sent']} 条")
        Logger.info(f"📥 接收消息: {stats['received']} 条")
        Logger.info(f"❌ 错误次数: {stats['errors']} 次")


def demo_async_operations():
    """演示异步操作"""
    Logger.separator("异步操作演示")
    
    import threading
    
    SDK_APP_ID = 1400000000
    SECRET_KEY = "your_secret_key_12345"
    USER_ID = "async_demo_user"
    
    client = TencentIMClient(sdk_app_id=SDK_APP_ID)
    events = {"login": threading.Event(), "send": threading.Event()}
    results = {"login": False, "send_count": 0}
    
    def on_login_success():
        Logger.success("异步登录成功!")
        results["login"] = True
        events["login"].set()
    
    def on_login_error(code, msg):
        Logger.error(f"异步登录失败: [{code}] {msg}")
        events["login"].set()
    
    def on_send_success():
        results["send_count"] += 1
        Logger.success(f"异步消息 #{results['send_count']} 发送成功!")
        if results["send_count"] >= 3:
            events["send"].set()
    
    def on_send_error(code, msg):
        Logger.error(f"异步发送失败: [{code}] {msg}")
    
    try:
        client.init()
        user_sig = gen_user_sig(SDK_APP_ID, SECRET_KEY, USER_ID)
        
        # 异步登录
        Logger.info("开始异步登录...")
        client.login_async(USER_ID, user_sig, on_login_success, on_login_error)
        
        Logger.info("等待登录结果...")
        events["login"].wait(timeout=10)
        
        if results["login"]:
            # 异步发送多条消息
            Logger.info("开始异步发送消息...")
            for i in range(3):
                client.send_text_message_async(
                    "async_friend",
                    f"Async message #{i + 1}",
                    on_send_success,
                    on_send_error
                )
            
            Logger.info("等待所有消息发送完成...")
            events["send"].wait(timeout=30)
            
            client.logout()
        
    finally:
        client.uninit()


def main():
    """主函数"""
    print_banner()
    
    print(f"{Colors.YELLOW}请选择演示内容:{Colors.RESET}")
    print(f"  {Colors.CYAN}1{Colors.RESET}. UserSig 生成演示")
    print(f"  {Colors.CYAN}2{Colors.RESET}. 客户端完整操作演示")
    print(f"  {Colors.CYAN}3{Colors.RESET}. 异步操作演示")
    print(f"  {Colors.CYAN}0{Colors.RESET}. 运行所有演示")
    print(f"  {Colors.CYAN}q{Colors.RESET}. 退出")
    print()
    
    while True:
        try:
            choice = input(f"{Colors.BRIGHT_CYAN}请输入选项 > {Colors.RESET}").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print("\n再见!")
            break
        
        if choice == 'q':
            print("再见!")
            break
        elif choice == '1':
            demo_user_sig()
        elif choice == '2':
            demo_client_operations()
        elif choice == '3':
            demo_async_operations()
        elif choice == '0':
            demo_user_sig()
            demo_client_operations()
            demo_async_operations()
            Logger.separator("所有演示完成")
        else:
            Logger.warn("无效选项，请重新输入")


if __name__ == "__main__":
    main()
