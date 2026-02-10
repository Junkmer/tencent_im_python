cmake_minimum_required(VERSION 3.14)
project(tencent_im_python VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 14)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

# 仅支持 Windows
if(NOT WIN32)
    message(FATAL_ERROR "本项目仅支持 Windows 平台")
endif()

# 查找 Python
find_package(Python3 REQUIRED COMPONENTS Interpreter Development)
message(STATUS "Python3 found: ${Python3_EXECUTABLE}")
message(STATUS "Python3 include: ${Python3_INCLUDE_DIRS}")

# 查找 pybind11
find_package(pybind11 CONFIG)
if(NOT pybind11_FOUND)
    include(FetchContent)
    FetchContent_Declare(
        pybind11
        GIT_REPOSITORY https://github.com/pybind/pybind11.git
        GIT_TAG        v2.11.1
    )
    FetchContent_MakeAvailable(pybind11)
endif()

# SDK 路径
set(IMSDK_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/ImSDK")
set(IMSDK_INCLUDE_DIR "${IMSDK_ROOT}/cpp_include")

# 检测 64 位还是 32 位
if(CMAKE_SIZEOF_VOID_P EQUAL 8)
    set(IMSDK_LIB_DIR "${IMSDK_ROOT}/shared_lib/Win64")
else()
    set(IMSDK_LIB_DIR "${IMSDK_ROOT}/shared_lib/Win32")
endif()

# 检查 SDK 头文件是否存在
if(EXISTS "${IMSDK_INCLUDE_DIR}/V2TIMManager.h")
    set(HAS_SDK TRUE)
    message(STATUS "腾讯云 IM C++ SDK 已找到: ${IMSDK_INCLUDE_DIR}")
else()
    set(HAS_SDK FALSE)
    message(WARNING "腾讯云 IM C++ SDK 未找到，将使用 stub 模式编译")
endif()

# 创建 pybind11 模块
pybind11_add_module(tencent_im
    src/im_sdk_wrapper.cpp
)

# 头文件目录
target_include_directories(tencent_im PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/src
)

if(HAS_SDK)
    target_include_directories(tencent_im PRIVATE
        ${IMSDK_INCLUDE_DIR}
    )
    
    if(EXISTS "${IMSDK_LIB_DIR}")
        target_link_directories(tencent_im PRIVATE ${IMSDK_LIB_DIR})
        target_link_libraries(tencent_im PRIVATE ImSDK)
    endif()
endif()

# 编译选项 (MSVC)
target_compile_options(tencent_im PRIVATE /std:c++14 /EHsc)

# 输出目录
set_target_properties(tencent_im PROPERTIES
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/python"
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/python"
)

# 打印配置信息
message(STATUS "========================================")
message(STATUS "腾讯云 IM Python SDK 配置信息:")
message(STATUS "  Python 版本: ${Python3_VERSION}")
message(STATUS "  SDK 路径: ${IMSDK_ROOT}")
message(STATUS "  SDK 头文件: ${IMSDK_INCLUDE_DIR}")
message(STATUS "  SDK 库目录: ${IMSDK_LIB_DIR}")
message(STATUS "  SDK 可用: ${HAS_SDK}")
message(STATUS "  输出目录: ${CMAKE_CURRENT_SOURCE_DIR}/python")
message(STATUS "========================================")
