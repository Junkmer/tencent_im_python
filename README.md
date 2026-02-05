# 腾讯云 IM Python SDK Demo

本项目演示如何使用 Python 调用腾讯云即时通信 IM 的 C++ SDK，包含 **Web 可视化界面** 和 **终端命令行** 两种运行方式。

## 📁 项目结构

```
tencent_im_python/
├── README.md                 # 项目说明文档（本文件）
├── requirements.txt          # Python 依赖
├── setup.py                  # C++ 扩展编译脚本
├── CMakeLists.txt            # CMake 编译配置
├── build.sh                  # Linux/macOS 编译脚本
├── build.bat                 # Windows 编译脚本
│
├── src/                      # C++ 源码
│   └── im_sdk_wrapper.cpp    # pybind11 封装层（包含 SDK 调用）
│
├── python/                   # Python 封装层
│   ├── __init__.py
│   ├── im_client.py          # 高层客户端封装
│   ├── im_callbacks.py       # 回调处理器
│   ├── user_sig.py           # UserSig 生成工具
│   └── tencent_im.*.so       # 编译后的 C++ 扩展（自动生成）
│
├── examples/                 # 演示程序
│   ├── sdkappid_config.py    # ⚙️ SDK 配置文件（需要修改）
│   ├── web_demo.py           # 🌐 Web 可视化界面
│   ├── console_demo.py       # 💻 终端交互演示（彩色日志）
│   ├── demo.py               # 📖 基础 API 使用示例
│   └── gui_demo.py           # 🖥️ GUI 桌面应用（需 tkinter）
│
├── ImSDK/                    # 腾讯云 IM C++ SDK（需下载放置）
│   ├── include/              # 头文件
│   └── lib/                  # 动态库（.dylib/.so/.dll）
│
└── venv/                     # Python 虚拟环境（建议创建）
```

## 🛠️ 环境要求

- **Python**: 3.8+
- **CMake**: 3.14+（用于编译 C++ 扩展）
- **C++ 编译器**: 支持 C++14
  - macOS: Xcode Command Line Tools (`xcode-select --install`)
  - Linux: GCC 7+ / Clang 5+
  - Windows: Visual Studio 2019+

## 🚀 快速开始

### 1. 下载腾讯云 IM C++ SDK

从腾讯云官网下载对应平台的 C++ SDK：
- **macOS**: [Mac SDK](https://github.com/TencentCloud/TIMSDK/tree/master/Mac/IMSDK)
- **Windows**: [Windows SDK](https://github.com/TencentCloud/TIMSDK/tree/master/Windows/IMSDK)
- **Linux**: [Linux SDK](https://github.com/TencentCloud/TIMSDK/tree/master/Linux/IMSDK)

将下载的 SDK 解压到 `ImSDK/` 目录下。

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
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate  # Linux/macOS
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 4. 编译 C++ 扩展

```bash
# 确保虚拟环境已激活
source venv/bin/activate

# 编译 C++ 扩展
python setup.py build_ext --inplace
```

编译成功后，`python/` 目录下会生成 `tencent_im.*.so` 文件。

### 5. 验证安装

```bash
python -c "from python.tencent_im import IMSDKWrapper; print('SDK loaded successfully!')"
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
source venv/bin/activate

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
source venv/bin/activate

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

需要安装 tkinter（Python GUI 库）：

```bash
# macOS
brew install python-tk

# Ubuntu/Debian
sudo apt-get install python3-tk

# CentOS/RHEL
sudo yum install python3-tkinter

# Windows: tkinter 通常随 Python 安装
```

### 启动 GUI 演示

```bash
# 激活虚拟环境
source venv/bin/activate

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

### 1. 回调线程问题

本项目已在 C++ 层添加了 `disableCallbackOnMainThread` 配置，解决了 Python 环境没有 GCD/RunLoop 导致回调无法触发的问题。无需额外配置。

### 2. SDK 版本匹配

确保下载的 C++ SDK 版本与您的操作系统和 CPU 架构匹配：
- macOS: 区分 Intel (x86_64) 和 Apple Silicon (arm64)
- Linux: 区分 x86_64 和 aarch64

### 3. 动态库加载

如果运行时提示找不到动态库，可尝试：

```bash
# macOS/Linux
export DYLD_LIBRARY_PATH=$PWD/ImSDK/lib:$DYLD_LIBRARY_PATH  # macOS
export LD_LIBRARY_PATH=$PWD/ImSDK/lib:$LD_LIBRARY_PATH      # Linux
```

### 4. 重新编译

如果修改了 C++ 代码，需要重新编译：

```bash
# 清理旧的编译产物
rm -rf build/
rm -f python/*.so

# 重新编译
python setup.py build_ext --inplace
```

---

## 📋 常见问题

### Q: 编译报错找不到头文件？
**A**: 检查 `ImSDK/include` 路径是否正确，确保 SDK 已正确放置。

### Q: 运行时报错找不到动态库？
**A**: 设置环境变量 `DYLD_LIBRARY_PATH`（macOS）或 `LD_LIBRARY_PATH`（Linux）。

### Q: 登录超时？
**A**: 
1. 检查网络连接
2. 确认 SDKAppID、UserID、UserSig 正确
3. 查看控制台日志获取详细错误信息

### Q: 收不到消息回调？
**A**: 确保 C++ 扩展已正确编译，`disableCallbackOnMainThread` 逻辑已生效。

---

## 📚 参考文档

- [腾讯云 IM 官方文档](https://cloud.tencent.com/document/product/269)
- [C++ SDK 接入指南](https://cloud.tencent.com/document/product/269/75287)
- [pybind11 文档](https://pybind11.readthedocs.io/)

---

## 📄 License

MIT License
