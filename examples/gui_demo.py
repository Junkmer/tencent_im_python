#!/usr/bin/env python3
"""
腾讯云 IM Python SDK - GUI 桌面应用演示

使用 Tkinter 创建桌面聊天界面，演示 IM SDK 的使用。

运行方式：
    python examples/gui_demo.py

依赖：
    - tkinter（Python 内置，部分 Linux 需额外安装）
    - 已编译的 C++ 扩展
"""

import sys
import os
import threading
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import tkinter as tk
    from tkinter import ttk, scrolledtext, messagebox
except ImportError:
    print("=" * 60)
    print("错误: 未安装 tkinter")
    print("=" * 60)
    print()
    print("请根据您的系统安装 tkinter:")
    print()
    print("  macOS:")
    print("    brew install python-tk")
    print()
    print("  Ubuntu/Debian:")
    print("    sudo apt-get install python3-tk")
    print()
    print("  CentOS/RHEL:")
    print("    sudo yum install python3-tkinter")
    print()
    print("  Windows:")
    print("    tkinter 通常随 Python 安装，请重新安装 Python 并勾选 tcl/tk")
    print()
    sys.exit(1)

from python.im_client import TencentIMClient
from python.im_callbacks import ConnectStatus
from python.user_sig import gen_user_sig
from sdkappid_config import SDKAPPID, SECRETKEY


class IMChatGUI:
    """IM 聊天桌面应用"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("腾讯云 IM Python SDK - GUI 演示")
        self.root.geometry("900x750")
        self.root.minsize(800, 650)
        
        # IM 客户端
        self.client = None
        self.is_initialized = False
        self.is_logged_in = False
        
        # Windows 消息泵定时器 ID
        self._pump_timer_id = None
        
        # 配置默认值（从 sdkappid_config.py 读取）
        self.default_sdk_app_id = str(SDKAPPID)
        self.default_secret_key = SECRETKEY
        self.default_user_id = "test_user_001"
        self.default_target_user = "test_user_002"
        
        self._setup_ui()
        self._setup_styles()
        
        # 启动 Windows 消息泵（通过 Tkinter 的 after 机制）
        self._start_message_pump()
        
    def _setup_styles(self):
        """设置样式"""
        style = ttk.Style()
        style.configure("Success.TLabel", foreground="green")
        style.configure("Error.TLabel", foreground="red")
        style.configure("Info.TLabel", foreground="blue")
        style.configure("Warning.TLabel", foreground="orange")
        
    def _setup_ui(self):
        """设置界面"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # ========== 配置区域 ==========
        config_frame = ttk.LabelFrame(main_frame, text="配置信息", padding="10")
        config_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 第一行：SDKAppID 和 SecretKey
        row1 = ttk.Frame(config_frame)
        row1.pack(fill=tk.X, pady=2)
        
        ttk.Label(row1, text="SDK App ID:").pack(side=tk.LEFT)
        self.sdk_app_id_var = tk.StringVar(value=self.default_sdk_app_id)
        ttk.Entry(row1, textvariable=self.sdk_app_id_var, width=15).pack(side=tk.LEFT, padx=(5, 20))
        
        ttk.Label(row1, text="Secret Key:").pack(side=tk.LEFT)
        self.secret_key_var = tk.StringVar(value=self.default_secret_key)
        ttk.Entry(row1, textvariable=self.secret_key_var, width=35, show="*").pack(side=tk.LEFT, padx=5)
        
        # 第二行：用户ID 和 目标用户
        row2 = ttk.Frame(config_frame)
        row2.pack(fill=tk.X, pady=2)
        
        ttk.Label(row2, text="我的 User ID:").pack(side=tk.LEFT)
        self.user_id_var = tk.StringVar(value=self.default_user_id)
        ttk.Entry(row2, textvariable=self.user_id_var, width=20).pack(side=tk.LEFT, padx=(5, 20))
        
        ttk.Label(row2, text="目标 User ID:").pack(side=tk.LEFT)
        self.target_user_var = tk.StringVar(value=self.default_target_user)
        ttk.Entry(row2, textvariable=self.target_user_var, width=20).pack(side=tk.LEFT, padx=5)
        
        # 按钮行 - 四个独立按钮
        btn_frame = ttk.Frame(config_frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.init_btn = ttk.Button(btn_frame, text="初始化", command=self._on_init, width=10)
        self.init_btn.pack(side=tk.LEFT, padx=5)
        
        self.login_btn = ttk.Button(btn_frame, text="登录", command=self._on_login, state=tk.DISABLED, width=10)
        self.login_btn.pack(side=tk.LEFT, padx=5)
        
        self.logout_btn = ttk.Button(btn_frame, text="登出", command=self._on_logout, state=tk.DISABLED, width=10)
        self.logout_btn.pack(side=tk.LEFT, padx=5)
        
        self.uninit_btn = ttk.Button(btn_frame, text="反初始化", command=self._on_uninit, state=tk.DISABLED, width=10)
        self.uninit_btn.pack(side=tk.LEFT, padx=5)
        
        # 状态标签
        self.status_var = tk.StringVar(value="未初始化")
        self.status_label = ttk.Label(btn_frame, textvariable=self.status_var, font=("", 10, "bold"))
        self.status_label.pack(side=tk.LEFT, padx=20)
        
        # ========== 聊天区域 ==========
        chat_frame = ttk.LabelFrame(main_frame, text="聊天", padding="10")
        chat_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 消息显示区
        self.chat_display = scrolledtext.ScrolledText(
            chat_frame, 
            wrap=tk.WORD, 
            height=12,
            font=("Courier", 11)
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        self.chat_display.config(state=tk.DISABLED)
        
        # 配置标签样式
        self.chat_display.tag_configure("sent", foreground="#007AFF")
        self.chat_display.tag_configure("received", foreground="#34C759")
        self.chat_display.tag_configure("system", foreground="#8E8E93")
        self.chat_display.tag_configure("error", foreground="#FF3B30")
        self.chat_display.tag_configure("time", foreground="#AEAEB2")
        
        # 输入区
        input_frame = ttk.Frame(chat_frame)
        input_frame.pack(fill=tk.X)
        
        self.message_var = tk.StringVar()
        self.message_entry = ttk.Entry(input_frame, textvariable=self.message_var, font=("", 12))
        self.message_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.message_entry.bind("<Return>", lambda e: self._on_send())
        
        self.send_btn = ttk.Button(input_frame, text="发送", command=self._on_send, state=tk.DISABLED, width=10)
        self.send_btn.pack(side=tk.RIGHT)
        
        # ========== 日志区域 ==========
        log_frame = ttk.LabelFrame(main_frame, text="日志输出", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_display = scrolledtext.ScrolledText(
            log_frame, 
            wrap=tk.WORD, 
            height=10,
            font=("Courier", 10),
            bg="#1E1E1E",
            fg="#D4D4D4"
        )
        self.log_display.pack(fill=tk.BOTH, expand=True)
        self.log_display.config(state=tk.DISABLED)
        
        # 日志标签样式
        self.log_display.tag_configure("info", foreground="#4EC9B0")
        self.log_display.tag_configure("warn", foreground="#DCDCAA")
        self.log_display.tag_configure("error", foreground="#F14C4C")
        self.log_display.tag_configure("debug", foreground="#808080")
        self.log_display.tag_configure("success", foreground="#6A9955")
        
        # 清除日志按钮
        clear_btn = ttk.Button(log_frame, text="清除日志", command=self._clear_logs)
        clear_btn.pack(anchor=tk.E, pady=(5, 0))
        
    def _log(self, message: str, level: str = "info"):
        """添加日志"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        level_prefix = {
            "info": "[INFO]",
            "warn": "[WARN]",
            "error": "[ERROR]",
            "debug": "[DEBUG]",
            "success": "[OK]"
        }.get(level, "[INFO]")
        
        log_line = f"[{timestamp}] {level_prefix} {message}\n"
        
        def update_log():
            self.log_display.config(state=tk.NORMAL)
            self.log_display.insert(tk.END, log_line, level)
            self.log_display.see(tk.END)
            self.log_display.config(state=tk.DISABLED)
        
        # 确保在主线程更新 UI
        if threading.current_thread() is threading.main_thread():
            update_log()
        else:
            self.root.after(0, update_log)
        
        # 同时输出到控制台
        print(log_line.strip())
        
    def _add_chat_message(self, text: str, msg_type: str = "system"):
        """添加聊天消息"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        def update_chat():
            self.chat_display.config(state=tk.NORMAL)
            self.chat_display.insert(tk.END, f"[{timestamp}] ", "time")
            self.chat_display.insert(tk.END, f"{text}\n", msg_type)
            self.chat_display.see(tk.END)
            self.chat_display.config(state=tk.DISABLED)
        
        if threading.current_thread() is threading.main_thread():
            update_chat()
        else:
            self.root.after(0, update_chat)
        
    def _clear_logs(self):
        """清除日志"""
        self.log_display.config(state=tk.NORMAL)
        self.log_display.delete(1.0, tk.END)
        self.log_display.config(state=tk.DISABLED)
        
    def _update_status(self, status: str, style: str = "Info.TLabel"):
        """更新状态"""
        def update():
            self.status_var.set(status)
            self.status_label.configure(style=style)
        
        if threading.current_thread() is threading.main_thread():
            update()
        else:
            self.root.after(0, update)
    
    def _update_buttons(self):
        """更新按钮状态"""
        def update():
            if not self.is_initialized:
                self.init_btn.config(state=tk.NORMAL)
                self.login_btn.config(state=tk.DISABLED)
                self.logout_btn.config(state=tk.DISABLED)
                self.uninit_btn.config(state=tk.DISABLED)
                self.send_btn.config(state=tk.DISABLED)
            elif not self.is_logged_in:
                self.init_btn.config(state=tk.DISABLED)
                self.login_btn.config(state=tk.NORMAL)
                self.logout_btn.config(state=tk.DISABLED)
                self.uninit_btn.config(state=tk.NORMAL)
                self.send_btn.config(state=tk.DISABLED)
            else:
                self.init_btn.config(state=tk.DISABLED)
                self.login_btn.config(state=tk.DISABLED)
                self.logout_btn.config(state=tk.NORMAL)
                self.uninit_btn.config(state=tk.DISABLED)
                self.send_btn.config(state=tk.NORMAL)
        
        if threading.current_thread() is threading.main_thread():
            update()
        else:
            self.root.after(0, update)
    
    # ========== 初始化 ==========
    def _on_init(self):
        """初始化按钮点击"""
        self._log("开始初始化 SDK...", "info")
        self._update_status("初始化中...", "Warning.TLabel")
        threading.Thread(target=self._do_init, daemon=True).start()
        
    def _do_init(self):
        """执行初始化"""
        try:
            sdk_app_id = int(self.sdk_app_id_var.get())
            
            self._log(f"SDK App ID: {sdk_app_id}", "debug")
            
            # 创建客户端
            self._log("创建 IM 客户端...", "info")
            self.client = TencentIMClient(
                sdk_app_id=sdk_app_id,
                log_path="./im_logs",
                data_path="./im_data",
                log_level=4  # Debug 级别
            )
            
            # 注册监听器
            self._log("注册事件监听器...", "info")
            self.client.on_message(self._on_message_received)
            self.client.on_connect(self._on_connect_status)
            self.client.on_error(self._on_sdk_error)
            
            # 初始化
            self._log("调用 SDK init()...", "info")
            if not self.client.init():
                raise Exception("SDK 初始化失败")
            
            self._log(f"SDK 版本: {self.client.sdk_version}", "success")
            
            self.is_initialized = True
            self._update_status("已初始化", "Info.TLabel")
            self._update_buttons()
            self._add_chat_message("SDK 初始化成功", "system")
            
        except Exception as e:
            self._log(f"初始化失败: {e}", "error")
            self._update_status("初始化失败", "Error.TLabel")
            self.root.after(0, lambda: messagebox.showerror("错误", f"初始化失败: {e}"))
    
    # ========== 登录 ==========
    def _on_login(self):
        """登录按钮点击"""
        self._log("开始登录...", "info")
        self._update_status("登录中...", "Warning.TLabel")
        threading.Thread(target=self._do_login, daemon=True).start()
        
    def _do_login(self):
        """执行登录"""
        try:
            sdk_app_id = int(self.sdk_app_id_var.get())
            secret_key = self.secret_key_var.get()
            user_id = self.user_id_var.get()
            
            self._log(f"User ID: {user_id}", "debug")
            
            # 生成 UserSig
            self._log("生成 UserSig...", "info")
            user_sig = gen_user_sig(sdk_app_id, secret_key, user_id)
            self._log(f"UserSig: {user_sig[:30]}...", "debug")
            
            # 异步登录
            self._log(f"登录用户: {user_id}...", "info")
            
            login_event = threading.Event()
            login_result = {"success": False, "error": None}
            
            def on_success():
                login_result["success"] = True
                login_event.set()
            
            def on_error(code, msg):
                login_result["error"] = f"[{code}] {msg}"
                login_event.set()
            
            self.client.login_async(user_id, user_sig, on_success, on_error)
            
            # 等待登录结果
            if login_event.wait(timeout=15):
                if login_result["success"]:
                    self.is_logged_in = True
                    self._log("登录成功!", "success")
                    self._update_status(f"已登录 ({user_id})", "Success.TLabel")
                    self._add_chat_message(f"已登录为 {user_id}", "system")
                else:
                    raise Exception(login_result["error"])
            else:
                raise Exception("登录超时")
            
            self._update_buttons()
            
        except Exception as e:
            self._log(f"登录失败: {e}", "error")
            self._update_status("登录失败", "Error.TLabel")
            self._update_buttons()
            self.root.after(0, lambda: messagebox.showerror("错误", f"登录失败: {e}"))
    
    # ========== 登出 ==========
    def _on_logout(self):
        """登出按钮点击"""
        self._log("开始登出...", "info")
        threading.Thread(target=self._do_logout, daemon=True).start()
        
    def _do_logout(self):
        """执行登出"""
        try:
            if self.client:
                self.client.logout()
                self._log("登出成功", "success")
            
            self.is_logged_in = False
            self._update_status("已登出", "Info.TLabel")
            self._update_buttons()
            self._add_chat_message("已登出", "system")
            
        except Exception as e:
            self._log(f"登出失败: {e}", "error")
    
    # ========== 反初始化 ==========
    def _on_uninit(self):
        """反初始化按钮点击"""
        self._log("开始反初始化...", "info")
        threading.Thread(target=self._do_uninit, daemon=True).start()
        
    def _do_uninit(self):
        """执行反初始化"""
        try:
            if self.client:
                self.client.uninit()
                self._log("SDK 已释放", "success")
                self.client = None
            
            self.is_initialized = False
            self.is_logged_in = False
            self._update_status("未初始化", "Info.TLabel")
            self._update_buttons()
            self._add_chat_message("SDK 已释放", "system")
            
        except Exception as e:
            self._log(f"反初始化失败: {e}", "error")
                
    # ========== 发送消息 ==========
    def _on_send(self):
        """发送消息"""
        message = self.message_var.get().strip()
        if not message:
            return
            
        target_user = self.target_user_var.get().strip()
        if not target_user:
            messagebox.showwarning("提示", "请输入目标 User ID")
            return
            
        self.message_var.set("")  # 清空输入框
        threading.Thread(target=lambda: self._do_send(target_user, message), daemon=True).start()
        
    def _do_send(self, target_user: str, message: str):
        """执行发送"""
        try:
            self._log(f"发送消息到 {target_user}: {message}", "info")
            self.client.send_text_message(target_user, message)
            self._add_chat_message(f"我 → {target_user}: {message}", "sent")
            self._log("消息发送成功", "success")
            
        except Exception as e:
            self._log(f"发送失败: {e}", "error")
            self._add_chat_message(f"发送失败: {e}", "error")
            
    # ========== SDK 回调 ==========
    def _on_message_received(self, messages):
        """收到消息回调"""
        for msg in messages:
            self._log(f"收到消息: {msg.sender} -> {msg.text}", "info")
            self._add_chat_message(f"{msg.sender} → 我: {msg.text}", "received")
            
    def _on_connect_status(self, status):
        """连接状态回调"""
        status_names = {
            ConnectStatus.CONNECTING: "连接中",
            ConnectStatus.CONNECTED: "已连接",
            ConnectStatus.DISCONNECTED: "已断开",
        }
        name = status_names.get(status, str(status))
        self._log(f"连接状态变化: {name}", "info")
        
    def _on_sdk_error(self, code: int, message: str):
        """错误回调"""
        self._log(f"SDK 错误 [{code}]: {message}", "error")
        
    def run(self):
        """运行界面"""
        self._log("腾讯云 IM Python SDK - GUI 演示程序已启动", "info")
        self._add_chat_message("欢迎使用腾讯云 IM Python SDK", "system")
        self._add_chat_message("请先填写配置信息，然后依次点击「初始化」→「登录」", "system")
        
        self.root.mainloop()
        
    def cleanup(self):
        """清理资源"""
        self._stop_message_pump()
        if self.client:
            try:
                if self.is_logged_in:
                    self.client.logout()
                if self.is_initialized:
                    self.client.uninit()
            except:
                pass


def main():
    """主函数"""
    print("=" * 60)
    print("腾讯云 IM Python SDK - GUI 桌面应用演示")
    print("=" * 60)
    print()
    print("提示: 请确保已编译 C++ 扩展")
    print("      python setup.py build_ext --inplace")
    print()
    
    app = IMChatGUI()
    
    try:
        app.run()
    finally:
        app.cleanup()
        print("\n程序已退出")


if __name__ == "__main__":
    main()
