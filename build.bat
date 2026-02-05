@echo off
REM 腾讯云 IM Python SDK 编译脚本 (Windows)

setlocal enabledelayedexpansion

echo ============================================
echo 腾讯云 IM Python SDK 编译脚本
echo ============================================

REM 获取脚本目录
set SCRIPT_DIR=%~dp0
cd /d %SCRIPT_DIR%

REM 检查 Python
where python >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo 错误: 未找到 python，请先安装 Python 3.7+
    exit /b 1
)

for /f "tokens=*" %%i in ('python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"') do set PYTHON_VERSION=%%i
echo Python 版本: %PYTHON_VERSION%

REM 检查 pybind11
echo.
echo [1/4] 检查 pybind11...
python -c "import pybind11" >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo 安装 pybind11...
    pip install pybind11
)
echo pybind11 已安装

REM 检查 SDK
echo.
echo [2/4] 检查腾讯云 IM SDK...
set IMSDK_DIR=%SCRIPT_DIR%ImSDK
if not exist "%IMSDK_DIR%\cpp_include" (
    echo.
    echo 警告: 未找到腾讯云 IM C++ SDK!
    echo.
    echo 请按以下步骤下载 SDK:
    echo   1. 访问 https://github.com/TencentCloud/TIMSDK
    echo   2. 下载 Windows SDK: Windows/IMSDK
    echo   3. 将 SDK 解压到: %IMSDK_DIR%
    echo.
    echo SDK 目录结构应为:
    echo   ImSDK\
    echo     ├── c_include\
    echo     ├── cpp_include\
    echo     └── shared_lib\
    echo.
    set /p CONTINUE="是否继续编译（stub 模式）? [y/N] "
    if /i not "!CONTINUE!"=="y" exit /b 1
    echo 将以 stub 模式编译...
) else (
    echo SDK 已找到: %IMSDK_DIR%
)

REM 选择编译方式
echo.
echo [3/4] 选择编译方式:
echo   1. setup.py （推荐）
echo   2. CMake
set /p BUILD_METHOD="请输入选项 [1/2]: "

if "%BUILD_METHOD%"=="2" (
    REM CMake 编译
    echo.
    echo [4/4] 使用 CMake 编译...
    
    where cmake >nul 2>nul
    if %ERRORLEVEL% neq 0 (
        echo 错误: 未找到 cmake，请先安装 CMake 3.14+
        exit /b 1
    )
    
    set BUILD_DIR=%SCRIPT_DIR%build
    if not exist "!BUILD_DIR!" mkdir "!BUILD_DIR!"
    cd /d "!BUILD_DIR!"
    
    cmake ..
    cmake --build . --config Release
    
    echo.
    echo 编译完成! 模块已输出到: %SCRIPT_DIR%python\
) else (
    REM setup.py 编译
    echo.
    echo [4/4] 使用 setup.py 编译...
    
    cd /d %SCRIPT_DIR%
    python setup.py build_ext --inplace
    
    echo.
    echo 编译完成!
)

REM 验证
echo.
echo ============================================
echo 验证安装...
echo ============================================

cd /d %SCRIPT_DIR%
python -c "import sys; sys.path.insert(0, '.'); from python import TencentIMClient, gen_user_sig; print('安装验证通过!')"

echo.
echo ============================================
echo 使用方法:
echo ============================================
echo.
echo   from python import TencentIMClient, gen_user_sig
echo.
echo   client = TencentIMClient(sdk_app_id=1400000000)
echo   client.init()
echo   client.login('user_id', 'user_sig')
echo   client.send_text_message('receiver', 'Hello!')
echo.
echo 运行示例:
echo   python examples\demo.py
echo.

endlocal
