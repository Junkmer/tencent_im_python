#!/usr/bin/env python3
"""
腾讯云 IM Python SDK - Web 可视化界面演示

使用简单的 HTTP 服务器提供 Web 界面，无需额外依赖。
"""

import sys
import os
import json
import time
import threading
import ctypes
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from python.im_client import TencentIMClient
from python.user_sig import gen_user_sig
from sdkappid_config import SDKAPPID, SECRETKEY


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


class WindowsMessagePumpThread(threading.Thread):
    """
    后台线程持续处理 Windows 消息，确保 SDK 回调能够触发
    """
    def __init__(self):
        super().__init__(daemon=True)
        self._stop_event = threading.Event()
    
    def run(self):
        while not self._stop_event.is_set():
            pump_windows_messages()
            time.sleep(0.05)  # 20 FPS
    
    def stop(self):
        self._stop_event.set()

# 全局状态
class AppState:
    client = None
    logs = []
    messages = []
    is_initialized = False
    is_logged_in = False
    current_user = ""
    sdk_app_id = 0
    secret_key = ""
    message_pump_thread = None  # Windows 消息泵线程
    
    @classmethod
    def add_log(cls, level, message):
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        log_entry = {
            "time": timestamp,
            "level": level,
            "message": message
        }
        cls.logs.append(log_entry)
        if len(cls.logs) > 200:
            cls.logs = cls.logs[-200:]
        print(f"[{timestamp}] [{level.upper()}] {message}")
    
    @classmethod
    def add_message(cls, msg_type, sender, text):
        timestamp = datetime.now().strftime("%H:%M:%S")
        msg_entry = {
            "time": timestamp,
            "type": msg_type,
            "sender": sender,
            "text": text
        }
        cls.messages.append(msg_entry)
        if len(cls.messages) > 100:
            cls.messages = cls.messages[-100:]


# HTML 页面（使用 f-string 填充默认配置）
def get_html_page():
    return f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>腾讯云 IM Python SDK 演示</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 15px;
        }}
        
        .container {{ max-width: 1200px; margin: 0 auto; }}
        
        h1 {{
            color: white;
            text-align: center;
            margin-bottom: 15px;
            font-size: 1.5rem;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.2);
        }}
        
        .card {{
            background: white;
            border-radius: 10px;
            padding: 15px;
            margin-bottom: 15px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
        }}
        
        .card h2 {{
            color: #333;
            margin-bottom: 12px;
            padding-bottom: 8px;
            border-bottom: 2px solid #eee;
            font-size: 1rem;
        }}
        
        .config-row {{
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            align-items: flex-end;
            margin-bottom: 10px;
        }}
        
        .config-item {{
            display: flex;
            flex-direction: column;
            gap: 3px;
        }}
        
        .config-item label {{
            font-size: 11px;
            color: #888;
            font-weight: 500;
        }}
        
        .config-item input {{
            padding: 6px 10px;
            border: 1px solid #ddd;
            border-radius: 5px;
            font-size: 12px;
            width: 150px;
        }}
        
        .config-item input:focus {{
            outline: none;
            border-color: #667eea;
        }}
        
        .config-item.wide input {{ width: 300px; }}
        
        /* 操作按钮区 */
        .btn-row {{
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
            align-items: center;
            padding: 10px 0;
            border-top: 1px solid #eee;
            margin-top: 10px;
        }}
        
        button {{
            padding: 8px 16px;
            border: none;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
        }}
        
        button:hover:not(:disabled) {{
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        }}
        
        button:disabled {{
            opacity: 0.4;
            cursor: not-allowed;
        }}
        
        .btn-init {{ background: #17a2b8; color: white; }}
        .btn-login {{ background: #28a745; color: white; }}
        .btn-logout {{ background: #ffc107; color: #333; }}
        .btn-uninit {{ background: #dc3545; color: white; }}
        .btn-send {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; }}
        .btn-clear {{ background: #6c757d; color: white; }}
        
        .status-bar {{
            display: flex;
            gap: 15px;
            align-items: center;
            margin-left: auto;
        }}
        
        .status-badge {{
            padding: 5px 12px;
            border-radius: 15px;
            font-size: 11px;
            font-weight: 500;
        }}
        
        .status-badge.init {{ background: #d1ecf1; color: #0c5460; }}
        .status-badge.logged {{ background: #d4edda; color: #155724; }}
        .status-badge.off {{ background: #f8d7da; color: #721c24; }}
        
        .chat-area {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
        }}
        
        @media (max-width: 900px) {{
            .chat-area {{ grid-template-columns: 1fr; }}
        }}
        
        .messages-box, .logs-box {{
            height: 350px;
            overflow-y: auto;
            border: 1px solid #e0e0e0;
            border-radius: 6px;
            padding: 10px;
            font-size: 12px;
        }}
        
        .logs-box {{
            background: #1e1e1e;
            color: #d4d4d4;
            font-family: 'Courier New', monospace;
            font-size: 11px;
        }}
        
        .message {{
            padding: 6px 10px;
            margin-bottom: 6px;
            border-radius: 6px;
            max-width: 85%;
        }}
        
        .message-sent {{
            background: #007AFF;
            color: white;
            margin-left: auto;
        }}
        
        .message-received {{
            background: #e9ecef;
            color: #333;
        }}
        
        .message-system {{
            background: #f8f9fa;
            color: #6c757d;
            text-align: center;
            max-width: 100%;
            font-style: italic;
        }}
        
        .message-time {{
            font-size: 10px;
            opacity: 0.7;
            margin-top: 3px;
        }}
        
        .log-entry {{ margin-bottom: 2px; line-height: 1.4; }}
        .log-info {{ color: #4ec9b0; }}
        .log-success {{ color: #6a9955; }}
        .log-warn {{ color: #dcdcaa; }}
        .log-error {{ color: #f14c4c; }}
        
        .input-area {{
            display: flex;
            gap: 8px;
            margin-top: 10px;
        }}
        
        .input-area input {{
            flex: 1;
            padding: 8px 12px;
            border: 1px solid #ddd;
            border-radius: 6px;
            font-size: 13px;
        }}
        
        .section-label {{
            font-size: 11px;
            color: #666;
            margin-bottom: 5px;
            font-weight: 500;
        }}
        
        .stats {{
            display: flex;
            gap: 15px;
            margin-top: 12px;
        }}
        
        .stat-item {{
            padding: 8px 15px;
            background: #f8f9fa;
            border-radius: 6px;
            text-align: center;
        }}
        
        .stat-value {{
            font-size: 18px;
            font-weight: bold;
            color: #667eea;
        }}
        
        .stat-label {{
            font-size: 10px;
            color: #6c757d;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 腾讯云 IM Python SDK 演示</h1>
        
        <!-- 配置区域 -->
        <div class="card">
            <h2>⚙️ 配置</h2>
            <div class="config-row">
                <div class="config-item">
                    <label>SDKAppID</label>
                    <input type="text" id="sdkAppId" value="{SDKAPPID}">
                </div>
                <div class="config-item wide">
                    <label>SecretKey</label>
                    <input type="password" id="secretKey" value="{SECRETKEY}">
                </div>
            </div>
            <div class="config-row">
                <div class="config-item">
                    <label>我的 UserID</label>
                    <input type="text" id="userId" value="aaa">
                </div>
                <div class="config-item">
                    <label>对方 UserID</label>
                    <input type="text" id="targetUser" value="bbb">
                </div>
            </div>
            
            <!-- 操作按钮 -->
            <div class="btn-row">
                <button class="btn-init" id="btnInit" onclick="doInit()">1️⃣ 初始化</button>
                <button class="btn-login" id="btnLogin" onclick="doLogin()" disabled>2️⃣ 登录</button>
                <button class="btn-logout" id="btnLogout" onclick="doLogout()" disabled>3️⃣ 登出</button>
                <button class="btn-uninit" id="btnUninit" onclick="doUninit()" disabled>4️⃣ 反初始化</button>
                
                <div class="status-bar">
                    <span id="initStatus" class="status-badge off">未初始化</span>
                    <span id="loginStatus" class="status-badge off">未登录</span>
                </div>
            </div>
        </div>
        
        <!-- 聊天区域 -->
        <div class="card">
            <h2>💬 聊天 & 日志</h2>
            <div class="chat-area">
                <div>
                    <div class="section-label">消息记录</div>
                    <div class="messages-box" id="messagesBox"></div>
                    <div class="input-area">
                        <input type="text" id="messageInput" placeholder="输入消息..." onkeypress="handleKeyPress(event)">
                        <button class="btn-send" id="btnSend" onclick="sendMessage()">发送</button>
                    </div>
                </div>
                <div>
                    <div class="section-label">日志输出</div>
                    <div class="logs-box" id="logsBox"></div>
                    <div class="input-area">
                        <button class="btn-clear" onclick="clearLogs()" style="width:100%;">清除日志</button>
                    </div>
                </div>
            </div>
            <div class="stats">
                <div class="stat-item">
                    <div class="stat-value" id="sentCount">0</div>
                    <div class="stat-label">📤 发送</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value" id="receivedCount">0</div>
                    <div class="stat-label">📥 接收</div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        let stats = {{ sent: 0, received: 0 }};
        
        setInterval(refreshState, 500);
        
        async function api(action, data = {{}}) {{
            const response = await fetch('/api', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{ action, ...data }})
            }});
            return response.json();
        }}
        
        async function refreshState() {{
            try {{
                const state = await api('get_state');
                updateUI(state);
            }} catch (e) {{
                console.error('刷新失败:', e);
            }}
        }}
        
        function updateUI(state) {{
            const isInit = state.is_initialized;
            const isLogged = state.is_logged_in;
            
            // 按钮状态
            document.getElementById('btnInit').disabled = isInit;
            document.getElementById('btnLogin').disabled = !isInit || isLogged;
            document.getElementById('btnLogout').disabled = !isLogged;
            document.getElementById('btnUninit').disabled = !isInit || isLogged;
            
            // 发送按钮：只要登录了就可以用
            document.getElementById('btnSend').disabled = !isLogged;
            
            // 状态标签
            const initBadge = document.getElementById('initStatus');
            const loginBadge = document.getElementById('loginStatus');
            
            if (isInit) {{
                initBadge.className = 'status-badge init';
                initBadge.textContent = '已初始化';
            }} else {{
                initBadge.className = 'status-badge off';
                initBadge.textContent = '未初始化';
            }}
            
            if (isLogged) {{
                loginBadge.className = 'status-badge logged';
                loginBadge.textContent = '已登录: ' + state.current_user;
            }} else {{
                loginBadge.className = 'status-badge off';
                loginBadge.textContent = '未登录';
            }}
            
            // 日志
            const logsBox = document.getElementById('logsBox');
            logsBox.innerHTML = state.logs.map(log => {{
                return `<div class="log-entry log-${{log.level}}">[$${{log.time}}] [${{log.level.toUpperCase()}}] ${{log.message}}</div>`;
            }}).join('');
            logsBox.scrollTop = logsBox.scrollHeight;
            
            // 消息
            const messagesBox = document.getElementById('messagesBox');
            messagesBox.innerHTML = state.messages.map(msg => {{
                let content = msg.type === 'system' ? msg.text : `${{msg.sender}}: ${{msg.text}}`;
                return `<div class="message message-${{msg.type}}"><div>${{content}}</div><div class="message-time">${{msg.time}}</div></div>`;
            }}).join('');
            messagesBox.scrollTop = messagesBox.scrollHeight;
        }}
        
        async function doInit() {{
            const config = {{
                sdk_app_id: document.getElementById('sdkAppId').value,
                secret_key: document.getElementById('secretKey').value
            }};
            await api('init', config);
        }}
        
        async function doLogin() {{
            const config = {{
                user_id: document.getElementById('userId').value
            }};
            await api('login', config);
        }}
        
        async function doLogout() {{
            await api('logout');
        }}
        
        async function doUninit() {{
            await api('uninit');
        }}
        
        async function sendMessage() {{
            const input = document.getElementById('messageInput');
            const text = input.value.trim();
            const targetUser = document.getElementById('targetUser').value;
            
            if (!text) return;
            
            const result = await api('send_message', {{ target_user: targetUser, text: text }});
            if (!result.error) {{
                input.value = '';
                stats.sent++;
                document.getElementById('sentCount').textContent = stats.sent;
            }}
        }}
        
        async function clearLogs() {{
            await api('clear_logs');
        }}
        
        function handleKeyPress(event) {{
            if (event.key === 'Enter') {{
                sendMessage();
            }}
        }}
    </script>
</body>
</html>
"""


class RequestHandler(BaseHTTPRequestHandler):
    """HTTP 请求处理器"""
    
    def log_message(self, format, *args):
        pass
    
    def do_GET(self):
        if self.path == '/' or self.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(get_html_page().encode('utf-8'))
        else:
            self.send_error(404)
    
    def do_POST(self):
        if self.path == '/api':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode('utf-8'))
                action = data.get('action', '')
                result = self.handle_action(action, data)
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(result).encode('utf-8'))
                
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
        else:
            self.send_error(404)
    
    def handle_action(self, action: str, data: dict) -> dict:
        """处理 API 动作"""
        
        if action == 'get_state':
            return {
                'is_initialized': AppState.is_initialized,
                'is_logged_in': AppState.is_logged_in,
                'current_user': AppState.current_user,
                'logs': AppState.logs[-100:],
                'messages': AppState.messages[-50:]
            }
        
        elif action == 'init':
            return self.do_init(data)
        
        elif action == 'login':
            return self.do_login(data)
        
        elif action == 'logout':
            return self.do_logout()
        
        elif action == 'uninit':
            return self.do_uninit()
        
        elif action == 'send_message':
            return self.do_send_message(data)
        
        elif action == 'clear_logs':
            AppState.logs = []
            return {'success': True}
        
        else:
            return {'error': f'Unknown action: {action}'}
    
    def do_init(self, data: dict) -> dict:
        """初始化 SDK"""
        try:
            if AppState.is_initialized:
                AppState.add_log('warn', 'SDK 已经初始化')
                return {'success': True}
            
            sdk_app_id = int(data.get('sdk_app_id', 0))
            secret_key = data.get('secret_key', '')
            
            if not sdk_app_id or not secret_key:
                raise Exception('请填写 SDKAppID 和 SecretKey')
            
            AppState.sdk_app_id = sdk_app_id
            AppState.secret_key = secret_key
            
            AppState.add_log('info', f'创建客户端... SDKAppID={sdk_app_id}')
            
            AppState.client = TencentIMClient(
                sdk_app_id=sdk_app_id,
                log_path='./im_logs',
                data_path='./im_data'
            )
            
            # 注册监听器
            def on_message(messages):
                for msg in messages:
                    AppState.add_message('received', msg.sender, msg.text)
                    AppState.add_log('info', f'收到消息: {msg.sender} -> {msg.text}')
            
            def on_connect(status):
                status_names = {0: '连接中', 1: '已连接', 2: '已断开'}
                AppState.add_log('info', f'连接状态: {status_names.get(status, status)}')
            
            AppState.client.on_message(on_message)
            AppState.client.on_connect(on_connect)
            
            AppState.add_log('info', '初始化 SDK...')
            result = AppState.client.init()
            
            if result:
                AppState.is_initialized = True
                AppState.add_log('success', f'初始化成功! SDK 版本: {AppState.client.sdk_version}')
                return {'success': True}
            else:
                raise Exception('SDK 初始化返回失败')
                
        except Exception as e:
            AppState.add_log('error', f'初始化失败: {e}')
            return {'error': str(e)}
    
    def do_login(self, data: dict) -> dict:
        """登录"""
        try:
            if not AppState.is_initialized:
                raise Exception('请先初始化 SDK')
            
            if AppState.is_logged_in:
                AppState.add_log('warn', '已经登录')
                return {'success': True}
            
            user_id = data.get('user_id', '')
            if not user_id:
                raise Exception('请填写 UserID')
            
            AppState.add_log('info', f'生成 UserSig...')
            user_sig = gen_user_sig(AppState.sdk_app_id, AppState.secret_key, user_id)
            AppState.add_log('success', 'UserSig 生成成功')
            
            AppState.add_log('info', f'登录用户: {user_id}...')
            
            # 使用异步登录，不阻塞
            def on_success():
                AppState.is_logged_in = True
                AppState.current_user = user_id
                AppState.add_log('success', f'登录成功! 用户: {user_id}')
                AppState.add_message('system', '', f'已登录为 {user_id}')
            
            def on_error(code, msg):
                AppState.add_log('error', f'登录失败: [{code}] {msg}')
            
            AppState.client.login_async(user_id, user_sig, on_success, on_error)
            
            return {'success': True, 'message': '登录请求已发送'}
            
        except Exception as e:
            AppState.add_log('error', f'登录失败: {e}')
            return {'error': str(e)}
    
    def do_logout(self) -> dict:
        """登出"""
        try:
            if not AppState.is_logged_in:
                AppState.add_log('warn', '未登录')
                return {'success': True}
            
            AppState.add_log('info', '登出...')
            
            if AppState.client:
                AppState.client.logout()
            
            AppState.is_logged_in = False
            AppState.current_user = ""
            AppState.add_log('success', '登出成功')
            AppState.add_message('system', '', '已登出')
            
            return {'success': True}
            
        except Exception as e:
            AppState.add_log('error', f'登出失败: {e}')
            return {'error': str(e)}
    
    def do_uninit(self) -> dict:
        """反初始化"""
        try:
            if AppState.is_logged_in:
                raise Exception('请先登出')
            
            if not AppState.is_initialized:
                AppState.add_log('warn', 'SDK 未初始化')
                return {'success': True}
            
            AppState.add_log('info', '反初始化 SDK...')
            
            if AppState.client:
                AppState.client.uninit()
                AppState.client = None
            
            AppState.is_initialized = False
            AppState.add_log('success', '反初始化成功')
            
            return {'success': True}
            
        except Exception as e:
            AppState.add_log('error', f'反初始化失败: {e}')
            return {'error': str(e)}
    
    def do_send_message(self, data: dict) -> dict:
        """发送消息"""
        try:
            if not AppState.is_logged_in:
                raise Exception('请先登录')
            
            target_user = data.get('target_user', '')
            text = data.get('text', '')
            
            if not target_user:
                raise Exception('请输入对方 UserID')
            if not text:
                raise Exception('请输入消息内容')
            
            AppState.add_log('info', f'发送消息到 {target_user}: {text}')
            AppState.client.send_text_message(target_user, text)
            
            AppState.add_message('sent', f'我 → {target_user}', text)
            AppState.add_log('success', '消息发送成功')
            
            return {'success': True}
            
        except Exception as e:
            AppState.add_log('error', f'发送失败: {e}')
            return {'error': str(e)}


def main():
    """主函数"""
    port = 8888
    
    print("=" * 60)
    print("腾讯云 IM Python SDK - Web 演示")
    print("=" * 60)
    print()
    print(f"🌐 请在浏览器中打开: http://localhost:{port}")
    print()
    print("按 Ctrl+C 退出")
    print()
    
    AppState.add_log('info', 'Web 服务器已启动')
    AppState.add_log('info', f'访问地址: http://localhost:{port}')
    
    server = HTTPServer(('0.0.0.0', port), RequestHandler)
    server.timeout = 0.1  # 100ms 超时，以便定期处理消息
    
    try:
        while True:
            # 处理 HTTP 请求（带超时）
            server.handle_request()
            # 在主线程中 pump Windows 消息，使 SDK 回调能够触发
            pump_windows_messages()
    except KeyboardInterrupt:
        print("\n正在关闭服务器...")
        if AppState.message_pump_thread:
            AppState.message_pump_thread.stop()
        if AppState.client:
            try:
                AppState.client.logout()
                AppState.client.uninit()
            except:
                pass
        server.server_close()
        print("服务器已关闭")


if __name__ == "__main__":
    main()
