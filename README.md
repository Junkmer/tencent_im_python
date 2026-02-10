# 腾讯云 IM Python SDK Demo (Windows)

本项目演示如何在 **Windows** 平台使用 Python 调用腾讯云即时通信 IM 的 C++ SDK，包含 **Web 可视化界面** 和 **终端命令行** 两种运行方式。

> ⚠️ **注意**：本分支仅支持 Windows 平台。如需 macOS/Linux 支持，请切换到对应分支。

## 📁 项目结构

```
tencent_im_python/
├── README.md                 # 项目说明文档（本文件）
├── requirements.txt          # Python 依赖
├── setup.py                  # C++ 扩展编译脚本
├── CMakeLists.txt            # CMake 编译配置
│
├── src/                      # C++ 源码
│   ├── im_sdk_wrapper.cpp    # pybind11 封装层
│   └── im_sdk_wrapper.h      # 头文件
│
├── python/                   # Python 封装层
│   ├── __init__.py
│   ├── im_client.py          # 高层客户端封装
│   ├── im_callbacks.py       # 回调处理器
│   ├── user_sig.py           # UserSig 生成工具
│   ├── im_sdk_wrapper.pyd    # 编译后的 C++ 扩展（Windows，自动生成）
│   └── ImSDK.dll             # SDK 动态库（自动复制）
│
├── examples/                 # 演示程序
│   ├── sdkappid_config.py    # ⚙️ SDK 配置文件（需要修改）
│   ├── web_demo.py           # 🌐 Web 可视化界面
│   ├── console_demo.py       # 💻 终端交互演示（彩色日志）
│   ├── demo.py               # 📖 基础 API 使用示例
│   └── gui_demo.py           # 🖥️ GUI 桌面应用（需 tkinter）
│
├── ImSDK/                    # 腾讯云 IM C++ SDK（需下载放置）
│   ├── cpp_include/          # 头文件
│   └── shared_lib/           # 动态库（Win64/Win32）
│
└── venv/                     # Python 虚拟环境（建议创建）
```

## 🛠️ 环境要求

- **操作系统**: Windows 10/11（64位）
- **Python**: 3.8+
- **C++ 编译器**: Visual Studio 2019+ (需安装 "使用 C++ 的桌面开发" 工作负载)

## 🚀 快速开始

### 1. 下载腾讯云 IM C++ SDK

从腾讯云官网下载 Windows 平台的 C++ SDK：

**直接下载链接**：
- [ImSDK_Windows_8.8.7354.zip](https://im.sdk.qcloud.com/download/plus/8.8.7354/cross_platform/ImSDK_Windows_8.8.7354.zip)

或从 GitHub 下载：
- [Windows SDK](https://github.com/TencentCloud/TIMSDK/tree/master/Windows/IMSDK)

将下载的 SDK 解压到 `ImSDK/` 目录下，确保目录结构如下：

```
ImSDK/
├── cpp_include/          # 头文件
│   ├── V2TIMManager.h
│   └── ...
└── shared_lib/
    └── Win64/            # 64位动态库
        └── ImSDK.dll
```

### 2. 配置 SDKAppID 和 SecretKey ⚙️

**重要**：运行演示程序前，需要先配置您的腾讯云 IM 账号信息。

编辑 `examples/sdkappid_config.py` 文件：

```python
# =============================================================================
# 腾讯云 IM SDKAppID
# 
# 在腾讯云 IM 控制台创建应用后获取
# =============================================================================
SDKAPPID = 1400000000  # ← 替换为您的 SDKAppID

# =============================================================================
# 计算 UserSig 所需的密钥
#
# 在腾讯云 IM 控制台应用详情页面获取
# 注意：请勿将密钥提交到公开仓库！
# =============================================================================
SECRETKEY = "your_secret_key_here"  # ← 替换为您的密钥

# =============================================================================
# UserSig 有效期，单位：秒
# 默认值：604800（7天）
# =============================================================================
EXPIRETIME = 604800
```

**获取方式**：
1. 登录 [腾讯云 IM 控制台](https://console.cloud.tencent.com/im)
2. 创建应用（如已有应用可跳过）
3. 点击应用进入「基本配置」页面
4. 在「账号体系集成」中查看 **SDKAppID**
5. 点击「查看密钥」获取 **SecretKey**

> ⚠️ **安全提示**：SecretKey 是敏感信息，请勿提交到公开仓库！

### 3. 创建虚拟环境并安装依赖

```bash
# 进入项目目录
cd tencent_im_python

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 4. 编译 C++ 扩展

使用 `setup.py` 编译 C++ 扩展模块：

```bash
# 确保虚拟环境已激活
venv\Scripts\activate

# 编译 C++ 扩展
python setup.py build_ext --inplace
```

**编译脚本说明**：

`setup.py` 是项目的编译入口，它会：
1. 自动检测 SDK 路径（`ImSDK/cpp_include` 和 `ImSDK/shared_lib`）
2. 配置 C++ 编译选项（链接 ImSDK.lib）
3. 使用 pybind11 编译 C++ 扩展为 `.pyd` 文件
4. 自动复制 `ImSDK.dll` 到 `python/` 目录

编译成功后，`python/` 目录下会生成：
- `im_sdk_wrapper.cp3xx-win_amd64.pyd` - C++ 扩展模块
- `ImSDK.dll` - SDK 动态库（自动复制）

### 5. 验证安装

```bash
python -c "from python.im_sdk_wrapper import IMSDKWrapper; print('SDK loaded successfully!')"
```

---

## 🌐 运行方式一：Web 可视化界面（推荐）

Web 可视化界面提供友好的图形操作，支持：
- 初始化/反初始化 SDK
- 登录/登出
- 发送单聊/群聊消息
- 实时查看日志

### 启动 Web 服务

```bash
# 激活虚拟环境
venv\Scripts\activate

# 启动 Web 演示
python examples/web_demo.py
```

### 访问界面

启动成功后，在浏览器打开：**http://localhost:8888**

### Web 界面使用说明

1. **配置已自动填充**：
   - 如果已配置 `examples/sdkappid_config.py`，SDKAppID 和 SecretKey 会自动填充
   - User ID：自定义用户 ID（如 `user001`）

2. **操作步骤**：
   - 点击「初始化」按钮初始化 SDK
   - 点击「登录」按钮登录 IM
   - 输入目标用户 ID 和消息内容，点击「发送」
   - 使用完毕后点击「登出」和「反初始化」

3. **日志区域**：实时显示 SDK 操作日志和回调信息

---

## 💻 运行方式二：终端命令行

终端演示提供交互式命令行界面，带有彩色日志输出。

### 启动终端演示

```bash
# 激活虚拟环境
venv\Scripts\activate

# 启动终端演示
python examples/console_demo.py
```

### 终端菜单选项

```
请选择演示内容:
  1. UserSig 生成演示
  2. 客户端完整操作演示
  3. 异步操作演示
  0. 运行所有演示
  q. 退出
```

> **注意**：终端演示使用的是代码内置的测试配置，如需使用您的账号，请修改 `console_demo.py` 中的配置变量，或参考 `sdkappid_config.py` 的配置方式。

---

## 🖥️ 运行方式三：GUI 桌面应用

GUI 演示提供原生桌面应用界面（基于 tkinter），功能与 Web 版类似。

### 环境要求

需要安装 tkinter（Python GUI 库）。Windows 系统通常随 Python 安装自带 tkinter。

如果提示缺少 tkinter，请重新安装 Python 并确保勾选 "tcl/tk and IDLE" 选项。

### 启动 GUI 演示

```bash
# 激活虚拟环境
venv\Scripts\activate

# 启动 GUI 演示
python examples/gui_demo.py
```

### GUI 界面使用说明

1. **配置已自动填充**：如果已配置 `examples/sdkappid_config.py`，SDKAppID 和 SecretKey 会自动填充
2. **操作流程**：
   - 点击「初始化」→「登录」
   - 输入目标 User ID 和消息，点击「发送」
   - 使用完毕后点击「登出」→「反初始化」
3. **日志区域**：实时显示 SDK 操作日志

---

## 📖 API 示例代码

`examples/demo.py` 提供了完整的 API 使用示例代码，适合学习参考：

```bash
python examples/demo.py
```

包含以下示例：
1. **基本使用**：初始化、登录、发消息、登出
2. **上下文管理器**：使用 `with` 语句自动管理生命周期
3. **监听器使用**：消息监听、连接状态监听
4. **异步操作**：异步登录、异步发送消息
5. **会话管理**：获取会话列表、历史消息

---

## 📊 演示程序对比

| 演示程序 | 启动命令 | 特点 | 适用场景 |
|---------|---------|------|---------|
| **Web 可视化** | `python examples/web_demo.py` | 浏览器界面，无需额外依赖 | 推荐首选，最直观 |
| **终端交互** | `python examples/console_demo.py` | 彩色日志，命令行交互 | 服务器/无 GUI 环境 |
| **GUI 桌面** | `python examples/gui_demo.py` | 原生桌面窗口 | 桌面应用开发参考 |
| **API 示例** | `python examples/demo.py` | 代码示例集合 | 学习 API 用法 |

---

## 🔑 UserSig 生成

UserSig 是腾讯云 IM 的用户认证票据，可使用内置工具生成：

```python
from python.user_sig import gen_user_sig

user_sig = gen_user_sig(
    sdk_app_id=1400000000,      # 您的 SDKAppID
    key="your_secret_key",       # 您的密钥
    user_id="your_user_id",      # 用户 ID
    expire=86400 * 180           # 有效期（秒），默认 180 天
)
```

---

## ⚠️ 注意事项

### 1. Windows 消息泵机制

本项目在 Windows 上使用消息泵机制处理 SDK 回调。各 demo 已内置消息泵：
- `web_demo.py`: 在 HTTP 服务器主循环中处理消息
- `gui_demo.py`: 通过 Tkinter 的 `after()` 机制处理消息
- `demo.py`: 在等待循环中处理消息

如果自行开发，需要定期调用消息泵以接收 SDK 回调。

### 2. SDK 版本匹配

确保下载的 C++ SDK 与您的 Python 架构匹配：
- 64位 Python → 使用 `Win64` 目录下的 DLL
- 32位 Python → 使用 `Win32` 目录下的 DLL

可通过以下命令检查 Python 位数：
```bash
python -c "import sys; print('64-bit' if sys.maxsize > 2**32 else '32-bit')"
```

### 3. 动态库加载

编译时会自动将 `ImSDK.dll` 复制到 `python/` 目录。如果运行时提示找不到动态库，请手动复制：

```bash
copy ImSDK\shared_lib\Win64\ImSDK.dll python\
```

### 4. 重新编译

如果修改了 C++ 代码（`src/im_sdk_wrapper.cpp`），需要重新编译：

```bash
# 关闭所有使用 SDK 的 Python 进程
taskkill /F /IM python.exe

# 清理旧的编译产物
rmdir /s /q build
del python\*.pyd

# 重新编译
python setup.py build_ext --inplace
```

> **注意**：如果编译时提示文件被占用，请确保所有 Python 进程已关闭。

---

## 📋 常见问题

### Q: 编译报错找不到头文件？
**A**: 检查 `ImSDK/cpp_include` 路径是否正确，确保 SDK 已正确放置，目录中应包含 `V2TIMManager.h` 等头文件。

### Q: 运行时报错找不到 ImSDK.dll？
**A**: 手动复制 DLL 到 python 目录：`copy ImSDK\shared_lib\Win64\ImSDK.dll python\`

### Q: 编译时提示文件被占用？
**A**: 关闭所有 Python 进程后重试：`taskkill /F /IM python.exe`

### Q: 登录超时？
**A**: 
1. 检查网络连接
2. 确认 SDKAppID、UserID、UserSig 正确
3. 查看控制台日志获取详细错误信息

### Q: 收不到消息回调？
**A**: 确保程序中有消息泵在运行。参考 `web_demo.py` 中的 `pump_windows_messages()` 实现。

---

## 📚 参考文档

- [腾讯云 IM 官方文档](https://cloud.tencent.com/document/product/269)
- [C++ SDK 接入指南](https://cloud.tencent.com/document/product/269/75287)
- [pybind11 文档](https://pybind11.readthedocs.io/)

---

## 📄 License

MIT License
