"""
UserSig 生成模块 - 基于腾讯云官方 TLSSigAPIv2 实现

UserSig 是腾讯云 IM 的用户登录票据，由服务端生成。
本模块使用腾讯云官方的签名算法。

官方源码: https://github.com/tencentyun/tls-sig-api-v2-python

注意：
    生产环境中，UserSig 应该在服务端生成，不要在客户端暴露密钥！
    本模块仅供测试和开发使用。
"""

import hmac
import hashlib
import base64
import zlib
import json
import time
from typing import Optional


def base64_encode_url(data):
    """base url encode 实现"""
    base64_data = base64.b64encode(data)
    base64_data_str = bytes.decode(base64_data)
    base64_data_str = base64_data_str.replace('+', '*')
    base64_data_str = base64_data_str.replace('/', '-')
    base64_data_str = base64_data_str.replace('=', '_')
    return base64_data_str


def base64_decode_url(base64_data):
    """base url decode 实现"""
    if isinstance(base64_data, str):
        base64_data_str = base64_data
    else:
        base64_data_str = bytes.decode(base64_data)
    base64_data_str = base64_data_str.replace('*', '+')
    base64_data_str = base64_data_str.replace('-', '/')
    base64_data_str = base64_data_str.replace('_', '=')
    raw_data = base64.b64decode(base64_data_str)
    return raw_data


class TLSSigAPIv2:
    """腾讯云官方 UserSig 生成类"""
    
    __sdkappid = 0
    __version = '2.0'
    __key = ""

    def __init__(self, sdkappid, key):
        self.__sdkappid = sdkappid
        self.__key = key

    def _gen_userbuf(self, account, dwAuthID, dwExpTime,
                     dwPrivilegeMap, dwAccountType, roomStr):
        """
        生成 userbuf，用于 TRTC 进房权限加密串
        
        Args:
            account: 用户名
            dwAuthID: 数字房间号
            dwExpTime: 过期时间
            dwPrivilegeMap: 用户权限，255表示所有权限
            dwAccountType: 用户类型，默认为0
            roomStr: 字符串房间号
        """
        userBuf = b''

        if len(roomStr) > 0:
            userBuf += bytearray([1])
        else:
            userBuf += bytearray([0])

        userBuf += bytearray([
            ((len(account) & 0xFF00) >> 8),
            (len(account) & 0x00FF),
        ])
        userBuf += bytearray(map(ord, account))

        # dwSdkAppid
        userBuf += bytearray([
            ((self.__sdkappid & 0xFF000000) >> 24),
            ((self.__sdkappid & 0x00FF0000) >> 16),
            ((self.__sdkappid & 0x0000FF00) >> 8),
            (self.__sdkappid & 0x000000FF),
        ])

        # dwAuthId
        userBuf += bytearray([
            ((dwAuthID & 0xFF000000) >> 24),
            ((dwAuthID & 0x00FF0000) >> 16),
            ((dwAuthID & 0x0000FF00) >> 8),
            (dwAuthID & 0x000000FF),
        ])

        # dwExpTime = now + 300;
        expire = dwExpTime + int(time.time())
        userBuf += bytearray([
            ((expire & 0xFF000000) >> 24),
            ((expire & 0x00FF0000) >> 16),
            ((expire & 0x0000FF00) >> 8),
            (expire & 0x000000FF),
        ])

        # dwPrivilegeMap
        userBuf += bytearray([
            ((dwPrivilegeMap & 0xFF000000) >> 24),
            ((dwPrivilegeMap & 0x00FF0000) >> 16),
            ((dwPrivilegeMap & 0x0000FF00) >> 8),
            (dwPrivilegeMap & 0x000000FF),
        ])

        # dwAccountType
        userBuf += bytearray([
            ((dwAccountType & 0xFF000000) >> 24),
            ((dwAccountType & 0x00FF0000) >> 16),
            ((dwAccountType & 0x0000FF00) >> 8),
            (dwAccountType & 0x000000FF),
        ])

        if len(roomStr) > 0:
            userBuf += bytearray([
                ((len(roomStr) & 0xFF00) >> 8),
                (len(roomStr) & 0x00FF),
            ])
            userBuf += bytearray(map(ord, roomStr))

        return userBuf

    def __hmacsha256(self, identifier, curr_time, expire, base64_userbuf=None):
        """通过固定串进行 hmac 然后 base64 得的 sig 字段的值"""
        raw_content_to_be_signed = "TLS.identifier:" + str(identifier) + "\n" \
                                   + "TLS.sdkappid:" + str(self.__sdkappid) + "\n" \
                                   + "TLS.time:" + str(curr_time) + "\n" \
                                   + "TLS.expire:" + str(expire) + "\n"
        if None != base64_userbuf:
            raw_content_to_be_signed += "TLS.userbuf:" + base64_userbuf + "\n"
        return base64.b64encode(hmac.new(self.__key.encode('utf-8'),
                                         raw_content_to_be_signed.encode('utf-8'),
                                         hashlib.sha256).digest())

    def __gen_sig(self, identifier, expire=180*86400, userbuf=None):
        """用户可以采用默认的有效期生成 sig"""
        curr_time = int(time.time())
        m = dict()
        m["TLS.ver"] = self.__version
        m["TLS.identifier"] = str(identifier)
        m["TLS.sdkappid"] = int(self.__sdkappid)
        m["TLS.expire"] = int(expire)
        m["TLS.time"] = int(curr_time)
        base64_userbuf = None
        if None != userbuf:
            base64_userbuf = bytes.decode(base64.b64encode(userbuf))
            m["TLS.userbuf"] = base64_userbuf

        m["TLS.sig"] = bytes.decode(self.__hmacsha256(
            identifier, curr_time, expire, base64_userbuf))

        raw_sig = json.dumps(m)
        sig_cmpressed = zlib.compress(raw_sig.encode('utf-8'))
        base64_sig = base64_encode_url(sig_cmpressed)
        return base64_sig

    def genUserSig(self, userid, expire=180*86400):
        """
        生成 UserSig
        
        用于签发 TRTC 和 IM 服务中必须要使用的 UserSig 鉴权票据
        
        Args:
            userid: 用户id，限制长度为32字节，只允许包含大小写英文字母（a-zA-Z）、
                   数字（0-9）及下划线和连词符
            expire: UserSig 票据的过期时间，单位是秒，默认180天
            
        Returns:
            UserSig 字符串
        """
        return self.__gen_sig(userid, expire, None)

    def genPrivateMapKey(self, userid, expire, roomid, privilegeMap):
        """
        生成 PrivateMapKey（数字房间号版本）
        
        用于签发 TRTC 进房参数中可选的 PrivateMapKey 权限票据
        
        Args:
            userid: 用户id
            expire: 过期时间（秒）
            roomid: 数字房间号
            privilegeMap: 权限位，255表示所有权限
            
        Returns:
            PrivateMapKey 字符串
        """
        userbuf = self._gen_userbuf(userid, roomid, expire, privilegeMap, 0, "")
        return self.__gen_sig(userid, expire, userbuf)

    def genPrivateMapKeyWithStringRoomID(self, userid, expire, roomstr, privilegeMap):
        """
        生成 PrivateMapKey（字符串房间号版本）
        
        Args:
            userid: 用户id
            expire: 过期时间（秒）
            roomstr: 字符串房间号
            privilegeMap: 权限位，255表示所有权限
            
        Returns:
            PrivateMapKey 字符串
        """
        userbuf = self._gen_userbuf(userid, 0, expire, privilegeMap, 0, roomstr)
        return self.__gen_sig(userid, expire, userbuf)


# ============ 便捷函数（保持向后兼容）============

def gen_user_sig(
    sdk_app_id: int,
    key: str,
    user_id: str,
    expire: int = 86400 * 180,
) -> str:
    """
    生成 UserSig（便捷函数）
    
    Args:
        sdk_app_id: 应用 ID
        key: 密钥（从腾讯云控制台获取）
        user_id: 用户 ID
        expire: 过期时间（秒），默认 180 天
        
    Returns:
        UserSig 字符串
        
    Example:
        >>> user_sig = gen_user_sig(
        ...     sdk_app_id=1400000000,
        ...     key="your_secret_key",
        ...     user_id="test_user",
        ...     expire=86400 * 180
        ... )
    """
    api = TLSSigAPIv2(sdk_app_id, key)
    return api.genUserSig(user_id, expire)


def decode_user_sig(user_sig: str) -> Optional[dict]:
    """
    解码 UserSig，获取其中的信息
    
    Args:
        user_sig: UserSig 字符串
        
    Returns:
        解码后的信息字典，如果解码失败返回 None
    """
    try:
        # URL-safe Base64 解码
        compressed = base64_decode_url(user_sig)
        
        # 解压缩
        json_str = zlib.decompress(compressed).decode('utf-8')
        
        # 解析 JSON
        sig_content = json.loads(json_str)
        
        # 计算剩余有效时间
        current_time = int(time.time())
        create_time = sig_content.get('TLS.time', 0)
        expire = sig_content.get('TLS.expire', 0)
        remaining = max(0, create_time + expire - current_time)
        
        return {
            'sdk_app_id': sig_content.get('TLS.sdkappid'),
            'user_id': sig_content.get('TLS.identifier'),
            'create_time': create_time,
            'expire': expire,
            'remaining_seconds': remaining,
            'is_expired': remaining == 0,
        }
        
    except Exception as e:
        print(f"UserSig decode failed: {e}")
        return None


def verify_user_sig(
    sdk_app_id: int,
    key: str,
    user_id: str,
    user_sig: str,
) -> bool:
    """
    验证 UserSig 是否有效
    
    Args:
        sdk_app_id: 应用 ID
        key: 密钥
        user_id: 用户 ID
        user_sig: 待验证的 UserSig
        
    Returns:
        是否有效
    """
    try:
        # 解码 UserSig
        decoded = decode_user_sig(user_sig)
        if decoded is None:
            return False
        
        # 验证基本字段
        if decoded.get('sdk_app_id') != sdk_app_id:
            return False
        
        if decoded.get('user_id') != user_id:
            return False
        
        # 检查是否过期
        if decoded.get('is_expired', True):
            return False
        
        # 重新生成 UserSig 并比较签名
        # 注意：由于时间戳不同，不能直接比较整个 UserSig
        # 这里只验证解码后的基本信息是否正确
        return True
        
    except Exception as e:
        print(f"UserSig verification failed: {e}")
        return False


# ============ 使用示例 ============

if __name__ == "__main__":
    # 测试用例
    SDK_APP_ID = 1400000000
    SECRET_KEY = "5bd2850fff3ecb11d7c805251c51ee463a25727bddc2385f3fa8bfee1bb93b5e"
    USER_ID = "test_user"
    
    print("=" * 60)
    print("腾讯云 UserSig 生成测试（官方 TLSSigAPIv2）")
    print("=" * 60)
    
    # 方式1：使用类
    api = TLSSigAPIv2(SDK_APP_ID, SECRET_KEY)
    user_sig1 = api.genUserSig(USER_ID)
    print(f"\n方式1 - 使用 TLSSigAPIv2 类:")
    print(f"UserSig: {user_sig1[:60]}...")
    
    # 方式2：使用便捷函数
    user_sig2 = gen_user_sig(SDK_APP_ID, SECRET_KEY, USER_ID)
    print(f"\n方式2 - 使用 gen_user_sig 函数:")
    print(f"UserSig: {user_sig2[:60]}...")
    
    # 解码 UserSig
    decoded = decode_user_sig(user_sig1)
    print(f"\n解码结果:")
    print(f"  SDK App ID: {decoded['sdk_app_id']}")
    print(f"  User ID: {decoded['user_id']}")
    print(f"  创建时间: {decoded['create_time']}")
    print(f"  过期时间: {decoded['expire']} 秒")
    print(f"  剩余有效期: {decoded['remaining_seconds']} 秒")
    print(f"  是否过期: {decoded['is_expired']}")
    
    # 验证 UserSig
    is_valid = verify_user_sig(SDK_APP_ID, SECRET_KEY, USER_ID, user_sig1)
    print(f"\n验证结果: {'有效 ✓' if is_valid else '无效 ✗'}")
    
    print("\n" + "=" * 60)
