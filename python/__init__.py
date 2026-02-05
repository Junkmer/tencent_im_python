"""
腾讯云即时通信 IM Python SDK

使用 pybind11 封装腾讯云 IM C++ SDK，提供 Python 接口。

Example:
    >>> from python import TencentIMClient
    >>> client = TencentIMClient(sdk_app_id=1400000000)
    >>> client.init()
    >>> client.login("user_id", "user_sig")
    >>> client.send_text_message("receiver", "Hello!")
"""

__version__ = "1.0.0"
__author__ = "Tencent Cloud IM"

# 尝试导入 C++ 扩展模块
try:
    from .tencent_im import (
        SDKConfig,
        MessageContent,
        ConversationInfo,
        IMSDKWrapper,
        get_sdk_version,
    )
    HAS_CPP_SDK = True
except ImportError:
    HAS_CPP_SDK = False
    print("Warning: C++ SDK module not found, using stub mode")

# 导入 Python 封装类
from .im_client import TencentIMClient
from .im_callbacks import IMCallbackHandler
from .user_sig import gen_user_sig

__all__ = [
    "TencentIMClient",
    "IMCallbackHandler",
    "gen_user_sig",
    "SDKConfig",
    "MessageContent", 
    "ConversationInfo",
    "IMSDKWrapper",
    "get_sdk_version",
    "HAS_CPP_SDK",
]
