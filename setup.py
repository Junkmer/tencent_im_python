"""
腾讯云 IM Python SDK 安装脚本
"""

import os
import sys
import platform
from setuptools import setup, Extension, find_packages

try:
    import pybind11
    from pybind11.setup_helpers import Pybind11Extension, build_ext
    HAS_PYBIND11 = True
except ImportError:
    HAS_PYBIND11 = False
    print("Warning: pybind11 not found. Please install it: pip install pybind11")
    from setuptools.command.build_ext import build_ext

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# SDK 路径
IMSDK_ROOT = os.path.join(PROJECT_ROOT, "ImSDK")
IMSDK_CPP_INCLUDE = os.path.join(IMSDK_ROOT, "cpp_include")

# 检测系统
system = platform.system()
machine = platform.machine()

# 检查 SDK 是否存在
SDK_EXISTS = os.path.exists(os.path.join(IMSDK_CPP_INCLUDE, "V2TIMManager.h"))
print(f"SDK exists: {SDK_EXISTS}")
print(f"SDK path: {IMSDK_CPP_INCLUDE}")

# 头文件目录
include_dirs = [
    os.path.join(PROJECT_ROOT, "src"),
]

if HAS_PYBIND11:
    include_dirs.append(pybind11.get_include())

# 编译参数
if system == "Darwin":
    extra_compile_args = ["-std=c++14", "-stdlib=libc++", "-fvisibility=hidden"]
    extra_link_args = ["-stdlib=libc++"]
    
    if SDK_EXISTS:
        include_dirs.append(IMSDK_CPP_INCLUDE)
        # Mac 上使用 Framework
        FRAMEWORK_PATH = "/tmp/ImSDKForMac_Plus.framework"
        if os.path.exists(FRAMEWORK_PATH):
            include_dirs.append(os.path.join(FRAMEWORK_PATH, "CPPHeaders", "include"))
            extra_link_args.extend([
                "-F/tmp",
                "-framework", "ImSDKForMac_Plus",
                "-Wl,-rpath,/tmp"
            ])
elif system == "Windows":
    extra_compile_args = ["/std:c++14", "/EHsc"]
    extra_link_args = []
    if SDK_EXISTS:
        include_dirs.append(IMSDK_CPP_INCLUDE)
else:
    extra_compile_args = ["-std=c++14", "-fvisibility=hidden"]
    extra_link_args = []
    if SDK_EXISTS:
        include_dirs.append(IMSDK_CPP_INCLUDE)

# 定义宏
define_macros = []

# 源文件
sources = [os.path.join(PROJECT_ROOT, "src", "im_sdk_wrapper.cpp")]

# 创建扩展
if HAS_PYBIND11:
    ext_modules = [
        Pybind11Extension(
            "python.tencent_im",
            sources=sources,
            include_dirs=include_dirs,
            define_macros=define_macros,
            extra_compile_args=extra_compile_args,
            extra_link_args=extra_link_args,
            cxx_std=14,
        )
    ]
else:
    ext_modules = [
        Extension(
            "python.tencent_im",
            sources=sources,
            include_dirs=include_dirs,
            define_macros=define_macros,
            extra_compile_args=extra_compile_args,
            extra_link_args=extra_link_args,
        )
    ]

class CustomBuildExt(build_ext):
    def build_extensions(self):
        if not SDK_EXISTS:
            print("\n" + "=" * 60)
            print("INFO: 将以 stub 模式编译（SDK 未连接）")
            print("=" * 60 + "\n")
        else:
            print("\n" + "=" * 60)
            print("INFO: 检测到 IM SDK，将连接真实 SDK")
            print("=" * 60 + "\n")
        super().build_extensions()

setup(
    name="tencent-im-python",
    version="1.0.0",
    author="Tencent Cloud IM",
    description="腾讯云即时通信 IM C++ SDK 的 Python 封装",
    packages=find_packages(),
    ext_modules=ext_modules,
    cmdclass={"build_ext": CustomBuildExt},
    python_requires=">=3.7",
    install_requires=["pybind11>=2.11.0"],
)
