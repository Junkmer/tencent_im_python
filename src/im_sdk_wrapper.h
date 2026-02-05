/**
 * @file im_sdk_wrapper.h
 * @brief 腾讯云 IM C++ SDK 的 Python 封装层头文件
 */

#ifndef IM_SDK_WRAPPER_H
#define IM_SDK_WRAPPER_H

#include <string>
#include <functional>
#include <memory>
#include <vector>
#include <map>

// 前向声明，避免直接包含 SDK 头文件导致的编译问题
// 实际编译时需要包含 V2TIMManager.h 等头文件

namespace tencent_im {

/**
 * @brief SDK 配置
 */
struct SDKConfig {
    std::string logPath;      // 日志路径
    std::string dataPath;     // 数据存储路径
    int logLevel = 3;         // 日志级别: 0-None, 1-Error, 2-Warning, 3-Info, 4-Debug
    
    SDKConfig() = default;
    SDKConfig(const std::string& log, const std::string& data, int level = 3)
        : logPath(log), dataPath(data), logLevel(level) {}
};

/**
 * @brief 消息内容
 */
struct MessageContent {
    std::string msgId;        // 消息 ID
    std::string sender;       // 发送者
    std::string text;         // 文本内容
    int64_t timestamp;        // 时间戳
    int msgType;              // 消息类型
    bool isSelf;              // 是否是自己发送的
    
    MessageContent() : timestamp(0), msgType(0), isSelf(false) {}
};

/**
 * @brief 会话信息
 */
struct ConversationInfo {
    std::string conversationId;   // 会话 ID
    std::string userId;           // 用户 ID（单聊）
    std::string groupId;          // 群组 ID（群聊）
    std::string showName;         // 显示名称
    int unreadCount;              // 未读数
    int type;                     // 类型：1-单聊，2-群聊
    MessageContent lastMessage;   // 最后一条消息
    
    ConversationInfo() : unreadCount(0), type(0) {}
};

/**
 * @brief 回调函数类型定义
 */
using SuccessCallback = std::function<void()>;
using ErrorCallback = std::function<void(int code, const std::string& desc)>;
using MessageCallback = std::function<void(const std::vector<MessageContent>&)>;
using ConversationCallback = std::function<void(const std::vector<ConversationInfo>&)>;
using ConnectCallback = std::function<void(int status)>;  // 0-连接中，1-成功，2-失败

/**
 * @brief IM SDK 封装类
 */
class IMSDKWrapper {
public:
    IMSDKWrapper();
    ~IMSDKWrapper();
    
    // 禁止拷贝
    IMSDKWrapper(const IMSDKWrapper&) = delete;
    IMSDKWrapper& operator=(const IMSDKWrapper&) = delete;
    
    /**
     * @brief 初始化 SDK
     * @param sdkAppId 应用 ID
     * @param config SDK 配置
     * @return 是否成功
     */
    bool init(int64_t sdkAppId, const SDKConfig& config);
    
    /**
     * @brief 反初始化 SDK
     */
    void uninit();
    
    /**
     * @brief 登录
     * @param userId 用户 ID
     * @param userSig 用户签名
     * @param onSuccess 成功回调
     * @param onError 错误回调
     */
    void login(const std::string& userId, 
               const std::string& userSig,
               SuccessCallback onSuccess,
               ErrorCallback onError);
    
    /**
     * @brief 登出
     * @param onSuccess 成功回调
     * @param onError 错误回调
     */
    void logout(SuccessCallback onSuccess, ErrorCallback onError);
    
    /**
     * @brief 发送文本消息（单聊）
     * @param toUserId 接收者用户 ID
     * @param text 文本内容
     * @param onSuccess 成功回调
     * @param onError 错误回调
     */
    void sendTextMessage(const std::string& toUserId,
                         const std::string& text,
                         SuccessCallback onSuccess,
                         ErrorCallback onError);
    
    /**
     * @brief 发送群聊文本消息
     * @param groupId 群组 ID
     * @param text 文本内容
     * @param onSuccess 成功回调
     * @param onError 错误回调
     */
    void sendGroupTextMessage(const std::string& groupId,
                              const std::string& text,
                              SuccessCallback onSuccess,
                              ErrorCallback onError);
    
    /**
     * @brief 获取会话列表
     * @param nextSeq 分页标识
     * @param count 数量
     * @param callback 回调
     */
    void getConversationList(uint64_t nextSeq, 
                             int count,
                             ConversationCallback callback,
                             ErrorCallback onError);
    
    /**
     * @brief 获取历史消息
     * @param conversationId 会话 ID
     * @param count 数量
     * @param lastMsgId 最后一条消息 ID（分页用）
     * @param callback 回调
     */
    void getHistoryMessageList(const std::string& conversationId,
                               int count,
                               const std::string& lastMsgId,
                               MessageCallback callback,
                               ErrorCallback onError);
    
    /**
     * @brief 设置消息监听器
     * @param callback 消息回调
     */
    void setMessageListener(MessageCallback callback);
    
    /**
     * @brief 设置连接状态监听器
     * @param callback 连接状态回调
     */
    void setConnectListener(ConnectCallback callback);
    
    /**
     * @brief 设置会话变更监听器
     * @param callback 会话回调
     */
    void setConversationListener(ConversationCallback callback);
    
    /**
     * @brief 获取登录状态
     * @return 登录状态：0-未登录，1-已登录，2-登录中
     */
    int getLoginStatus() const;
    
    /**
     * @brief 获取当前登录用户 ID
     * @return 用户 ID
     */
    std::string getLoginUserId() const;
    
    /**
     * @brief 获取 SDK 版本
     * @return 版本号
     */
    static std::string getVersion();

private:
    class Impl;
    std::unique_ptr<Impl> pImpl;
};

} // namespace tencent_im

#endif // IM_SDK_WRAPPER_H
