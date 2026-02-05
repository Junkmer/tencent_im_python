#!/bin/bash
#
# 腾讯云 IM Python SDK 编译脚本 (macOS/Linux)
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "============================================"
echo "腾讯云 IM Python SDK 编译脚本"
echo "============================================"

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到 python3，请先安装 Python 3.7+"
    exit 1
fi

PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "Python 版本: $PYTHON_VERSION"

# 检查 pybind11
echo ""
echo "[1/4] 检查 pybind11..."
if ! python3 -c "import pybind11" 2>/dev/null; then
    echo "安装 pybind11..."
    pip3 install pybind11
fi
echo "pybind11 已安装"

# 检查 SDK
echo ""
echo "[2/4] 检查腾讯云 IM SDK..."
IMSDK_DIR="$SCRIPT_DIR/ImSDK"
if [ ! -d "$IMSDK_DIR/cpp_include" ]; then
    echo ""
    echo "警告: 未找到腾讯云 IM C++ SDK!"
    echo ""
    echo "请按以下步骤下载 SDK:"
    echo "  1. 访问 https://github.com/TencentCloud/TIMSDK"
    echo "  2. 下载对应平台的 SDK"
    echo "     - Windows: Windows/IMSDK"
    echo "     - macOS: Mac/IMSDK"
    echo "  3. 将 SDK 解压到: $IMSDK_DIR"
    echo ""
    echo "SDK 目录结构应为:"
    echo "  ImSDK/"
    echo "    ├── c_include/"
    echo "    ├── cpp_include/"
    echo "    └── shared_lib/"
    echo ""
    read -p "是否继续编译（stub 模式）? [y/N] " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
    echo "将以 stub 模式编译..."
else
    echo "SDK 已找到: $IMSDK_DIR"
fi

# 选择编译方式
echo ""
echo "[3/4] 选择编译方式:"
echo "  1. setup.py (推荐)"
echo "  2. CMake"
read -p "请输入选项 [1/2]: " BUILD_METHOD

if [ "$BUILD_METHOD" = "2" ]; then
    # CMake 编译
    echo ""
    echo "[4/4] 使用 CMake 编译..."
    
    if ! command -v cmake &> /dev/null; then
        echo "错误: 未找到 cmake，请先安装 CMake 3.14+"
        exit 1
    fi
    
    BUILD_DIR="$SCRIPT_DIR/build"
    mkdir -p "$BUILD_DIR"
    cd "$BUILD_DIR"
    
    cmake ..
    cmake --build . --config Release
    
    echo ""
    echo "编译完成! 模块已输出到: $SCRIPT_DIR/python/"
else
    # setup.py 编译
    echo ""
    echo "[4/4] 使用 setup.py 编译..."
    
    cd "$SCRIPT_DIR"
    python3 setup.py build_ext --inplace
    
    echo ""
    echo "编译完成!"
fi

# 验证
echo ""
echo "============================================"
echo "验证安装..."
echo "============================================"

cd "$SCRIPT_DIR"
python3 -c "
import sys
sys.path.insert(0, '.')
try:
    from python import TencentIMClient, gen_user_sig
    print('✓ TencentIMClient 导入成功')
    print('✓ gen_user_sig 导入成功')
    
    # 尝试导入 C++ 模块
    try:
        from python.tencent_im import get_sdk_version
        print(f'✓ C++ 模块加载成功，SDK 版本: {get_sdk_version()}')
    except ImportError:
        print('! C++ 模块未编译，使用 stub 模式')
    
    print('')
    print('安装验证通过!')
except Exception as e:
    print(f'✗ 验证失败: {e}')
    sys.exit(1)
"

echo ""
echo "============================================"
echo "使用方法:"
echo "============================================"
echo ""
echo "  from python import TencentIMClient, gen_user_sig"
echo ""
echo "  client = TencentIMClient(sdk_app_id=1400000000)"
echo "  client.init()"
echo "  client.login('user_id', 'user_sig')"
echo "  client.send_text_message('receiver', 'Hello!')"
echo ""
echo "运行示例:"
echo "  python3 examples/demo.py"
echo ""
