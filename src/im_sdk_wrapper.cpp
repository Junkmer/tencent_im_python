/**
 * @file im_sdk_wrapper.cpp
 * @brief 腾讯云 IM C++ SDK 的 Python 封装层实现
 */

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <pybind11/functional.h>

#include <iostream>
#include <mutex>
#include <string>
#include <functional>
#include <memory>
#include <vector>

namespace py = pybind11;

// 检查是否有真实的 SDK
#if __has_include("V2TIMManager.h")
#include "V2TIMManager.h"
#include "V2TIMMessage.h"
#include "V2TIMConversation.h"
#include "V2TIMListener.h"
#include "V2TIMMessageManager.h"
#include "V2TIMConversationManager.h"
#define HAS_REAL_SDK 1
#else
#define HAS_REAL_SDK 0
#endif

namespace tencent_im {

// ============================================================
// 数据结构定义
// ============================================================

struct SDKConfig {
    std::string logPath;
    std::string dataPath;
    int logLevel = 3;
    
    SDKConfig() = default;
    SDKConfig(const std::string& log, const std::string& data, int level = 3)
        : logPath(log), dataPath(data), logLevel(level) {}
};

struct MessageContent {
    std::string msgId;
    std::string sender;
    std::string text;
    int64_t timestamp = 0;
    int msgType = 0;
    bool isSelf = false;
};

struct ConversationInfo {
    std::string conversationId;
    std::string userId;
    std::string groupId;
    std::string showName;
    int unreadCount = 0;
    int type = 0;
    MessageContent lastMessage;
};

using SuccessCallback = std::function<void()>;
using ErrorCallback = std::function<void(int code, const std::string& desc)>;
using MessageCallback = std::function<void(const std::vector<MessageContent>&)>;
using ConversationCallback = std::function<void(const std::vector<ConversationInfo>&)>;
using ConnectCallback = std::function<void(int status)>;

// ============================================================
// SDK 监听器实现
// ============================================================

#if HAS_REAL_SDK

// 日志监听器 - 将 SDK 日志输出到控制台
class LogListenerImpl : public V2TIMLogListener {
public:
    void OnLog(V2TIMLogLevel logLevel, const V2TIMString &logContent) override {
        const char* levelStr = "UNKNOWN";
        switch (logLevel) {
            case V2TIM_LOG_NONE: levelStr = "NONE"; break;
            case V2TIM_LOG_DEBUG: levelStr = "DEBUG"; break;
            case V2TIM_LOG_INFO: levelStr = "INFO"; break;
            case V2TIM_LOG_WARN: levelStr = "WARN"; break;
            case V2TIM_LOG_ERROR: levelStr = "ERROR"; break;
        }
        std::cout << "[IMSDK/" << levelStr << "] " << logContent.CString() << std::endl;
    }
};

class SDKListenerImpl : public V2TIMSDKListener {
public:
    ConnectCallback connectCallback;
    
    void OnConnecting() override {
        std::cout << "[SDK] Connecting..." << std::endl;
        if (connectCallback) {
            py::gil_scoped_acquire acquire;
            connectCallback(0);
        }
    }
    
    void OnConnectSuccess() override {
        std::cout << "[SDK] Connected successfully" << std::endl;
        if (connectCallback) {
            py::gil_scoped_acquire acquire;
            connectCallback(1);
        }
    }
    
    void OnConnectFailed(int error_code, const V2TIMString& error_message) override {
        std::cout << "[SDK] Connect failed: " << error_code << std::endl;
        if (connectCallback) {
            py::gil_scoped_acquire acquire;
            connectCallback(2);
        }
    }
    
    void OnKickedOffline() override {
        std::cout << "[SDK] Kicked offline" << std::endl;
    }
    
    void OnUserSigExpired() override {
        std::cout << "[SDK] UserSig expired" << std::endl;
    }
    
    void OnSelfInfoUpdated(const V2TIMUserFullInfo& info) override {}
    void OnUserStatusChanged(const V2TIMUserStatusVector& userStatusList) override {}
    void OnUserInfoChanged(const V2TIMUserFullInfoVector& infoList) override {}
    void OnAllReceiveMessageOptChanged(const V2TIMReceiveMessageOptInfo& receiveMessageOptInfo) override {}
};

class SimpleMsgListenerImpl : public V2TIMSimpleMsgListener {
public:
    MessageCallback messageCallback;
    
    // 注意：SDK 8.x 版本使用 V2TIMUserFullInfo 和 V2TIMGroupMemberFullInfo
    void OnRecvC2CTextMessage(const V2TIMString& msgID,
                               const V2TIMUserFullInfo& sender,
                               const V2TIMString& text) override {
        std::cout << "[SDK] Received C2C text from " << sender.userID.CString() << std::endl;
        if (messageCallback) {
            py::gil_scoped_acquire acquire;
            MessageContent msg;
            msg.msgId = std::string(msgID.CString());
            msg.sender = std::string(sender.userID.CString());
            msg.text = std::string(text.CString());
            msg.msgType = 1;
            msg.isSelf = false;
            
            std::vector<MessageContent> msgs;
            msgs.push_back(msg);
            messageCallback(msgs);
        }
    }
    
    void OnRecvC2CCustomMessage(const V2TIMString& msgID,
                                 const V2TIMUserFullInfo& sender,
                                 const V2TIMBuffer& customData) override {
        std::cout << "[SDK] Received C2C custom message" << std::endl;
    }
    
    void OnRecvGroupTextMessage(const V2TIMString& msgID,
                                 const V2TIMString& groupID,
                                 const V2TIMGroupMemberFullInfo& sender,
                                 const V2TIMString& text) override {
        std::cout << "[SDK] Received group text in " << groupID.CString() << std::endl;
        if (messageCallback) {
            py::gil_scoped_acquire acquire;
            MessageContent msg;
            msg.msgId = std::string(msgID.CString());
            msg.sender = std::string(sender.userID.CString());
            msg.text = std::string(text.CString());
            msg.msgType = 1;
            msg.isSelf = false;
            
            std::vector<MessageContent> msgs;
            msgs.push_back(msg);
            messageCallback(msgs);
        }
    }
    
    void OnRecvGroupCustomMessage(const V2TIMString& msgID,
                                   const V2TIMString& groupID,
                                   const V2TIMGroupMemberFullInfo& sender,
                                   const V2TIMBuffer& customData) override {
        std::cout << "[SDK] Received group custom message" << std::endl;
    }
};

class ConversationListenerImpl : public V2TIMConversationListener {
public:
    ConversationCallback conversationCallback;
    
    void OnSyncServerStart() override {}
    void OnSyncServerFinish() override {}
    void OnSyncServerFailed() override {}
    
    void OnNewConversation(const V2TIMConversationVector& conversationList) override {
        std::cout << "[SDK] New conversation: " << conversationList.Size() << std::endl;
        notifyChange(conversationList);
    }
    
    void OnConversationChanged(const V2TIMConversationVector& conversationList) override {
        std::cout << "[SDK] Conversation changed: " << conversationList.Size() << std::endl;
        notifyChange(conversationList);
    }
    
    void OnConversationDeleted(const V2TIMStringVector& conversationIDList) override {}
    void OnTotalUnreadMessageCountChanged(uint64_t totalUnreadCount) override {}
    void OnUnreadMessageCountChangedByFilter(const V2TIMConversationListFilter& filter, uint64_t totalUnreadCount) override {}
    void OnConversationGroupCreated(const V2TIMString& groupName, const V2TIMConversationVector& conversationList) override {}
    void OnConversationGroupDeleted(const V2TIMString& groupName) override {}
    void OnConversationGroupNameChanged(const V2TIMString& oldName, const V2TIMString& newName) override {}
    void OnConversationsAddedToGroup(const V2TIMString& groupName, const V2TIMConversationVector& conversationList) override {}
    void OnConversationsDeletedFromGroup(const V2TIMString& groupName, const V2TIMConversationVector& conversationList) override {}
    
private:
    void notifyChange(const V2TIMConversationVector& conversationList) {
        if (!conversationCallback) return;
        
        py::gil_scoped_acquire acquire;
        std::vector<ConversationInfo> convs;
        for (size_t i = 0; i < conversationList.Size(); ++i) {
            const auto& conv = conversationList[i];
            ConversationInfo info;
            info.conversationId = std::string(conv.conversationID.CString());
            info.unreadCount = conv.unreadCount;
            info.type = static_cast<int>(conv.type);
            
            if (conv.type == V2TIM_C2C) {
                info.userId = std::string(conv.userID.CString());
            } else {
                info.groupId = std::string(conv.groupID.CString());
            }
            info.showName = std::string(conv.showName.CString());
            convs.push_back(info);
        }
        conversationCallback(convs);
    }
};

#endif // HAS_REAL_SDK

// ============================================================
// IMSDKWrapper 实现
// ============================================================

class IMSDKWrapper {
public:
    IMSDKWrapper() : initialized_(false), sdkAppId_(0) {
        std::cout << "[Wrapper] Created" << std::endl;
    }
    
    ~IMSDKWrapper() {
        uninit();
    }
    
    bool init(int64_t sdkAppId, const SDKConfig& config) {
        std::cout << "[Wrapper] Init SDK, appId=" << sdkAppId << std::endl;
        
        if (initialized_) {
            std::cout << "[Wrapper] Already initialized" << std::endl;
            return true;
        }
        
        sdkAppId_ = sdkAppId;
        
#if HAS_REAL_SDK
        V2TIMSDKConfig sdkConfig;
        sdkConfig.initPath = V2TIMString(config.dataPath.c_str());
        sdkConfig.logPath = V2TIMString(config.logPath.c_str());
        
        // 设置日志监听器，将 SDK 日志输出到控制台
        sdkConfig.logListener = &logListener_;
        
        switch (config.logLevel) {
            case 0: sdkConfig.logLevel = V2TIM_LOG_NONE; break;
            case 1: case 2: sdkConfig.logLevel = V2TIM_LOG_ERROR; break;
            case 3: sdkConfig.logLevel = V2TIM_LOG_INFO; break;
            default: sdkConfig.logLevel = V2TIM_LOG_DEBUG; break;
        }
        
        std::cout << "[Wrapper] Log level set to: " << config.logLevel << std::endl;
        
        // 禁止在主线程触发回调（解决 Python 没有 Windows 消息循环的问题）
        // 必须在 InitSDK 之前调用
        bool disable_callback_on_main_thread = true;
        V2TIMManager::GetInstance()->CallExperimentalAPI(
            V2TIMString("disableCallbackOnMainThread"),
            &disable_callback_on_main_thread,
            nullptr
        );
        std::cout << "[Wrapper] Disabled callback on main thread" << std::endl;
        
        V2TIMManager::GetInstance()->AddSDKListener(&sdkListener_);
        V2TIMManager::GetInstance()->AddSimpleMsgListener(&msgListener_);
        V2TIMManager::GetInstance()->GetConversationManager()->AddConversationListener(&convListener_);
        
        bool result = V2TIMManager::GetInstance()->InitSDK(static_cast<uint32_t>(sdkAppId), sdkConfig);
        initialized_ = result;
        
        if (result) {
            V2TIMString ver = V2TIMManager::GetInstance()->GetVersion();
            std::cout << "[Wrapper] SDK version: " << ver.CString() << std::endl;
        }
        return result;
#else
        std::cout << "[Wrapper] SDK initialized (stub mode)" << std::endl;
        initialized_ = true;
        return true;
#endif
    }
    
    void uninit() {
        if (!initialized_) return;
        
#if HAS_REAL_SDK
        V2TIMManager::GetInstance()->RemoveSDKListener(&sdkListener_);
        V2TIMManager::GetInstance()->RemoveSimpleMsgListener(&msgListener_);
        V2TIMManager::GetInstance()->GetConversationManager()->RemoveConversationListener(&convListener_);
        V2TIMManager::GetInstance()->UnInitSDK();
#endif
        initialized_ = false;
        currentUserId_.clear();
        std::cout << "[Wrapper] SDK uninitialized" << std::endl;
    }
    
    void login(const std::string& userId, const std::string& userSig,
               SuccessCallback onSuccess, ErrorCallback onError) {
        std::cout << "[Wrapper] Login: " << userId << std::endl;
        std::cout << "[Wrapper] UserSig length: " << userSig.length() << std::endl;
        std::cout << "[Wrapper] onSuccess callback: " << (onSuccess ? "set" : "null") << std::endl;
        std::cout << "[Wrapper] onError callback: " << (onError ? "set" : "null") << std::endl;
        
        if (!initialized_) {
            std::cout << "[Wrapper] ERROR: SDK not initialized!" << std::endl;
            if (onError) onError(-1, "SDK not initialized");
            return;
        }
        
#if HAS_REAL_SDK
        class Callback : public V2TIMCallback {
        public:
            SuccessCallback success;
            ErrorCallback error;
            std::string* currentUserId;
            std::string userId;
            
            void OnSuccess() override {
                std::cout << "[Wrapper] Login OnSuccess called! userId=" << userId << std::endl;
                std::cout.flush();
                *currentUserId = userId;
                if (success) {
                    std::cout << "[Wrapper] Calling Python success callback..." << std::endl;
                    std::cout.flush();
                    // 获取 GIL 以安全调用 Python 回调
                    py::gil_scoped_acquire acquire;
                    success();
                    std::cout << "[Wrapper] Python success callback done" << std::endl;
                    std::cout.flush();
                } else {
                    std::cout << "[Wrapper] No success callback set" << std::endl;
                }
                delete this;
            }
            
            void OnError(int code, const V2TIMString& msg) override {
                std::cout << "[Wrapper] Login OnError called! code=" << code << ", msg=" << msg.CString() << std::endl;
                std::cout.flush();
                if (error) {
                    std::cout << "[Wrapper] Calling Python error callback..." << std::endl;
                    std::cout.flush();
                    // 获取 GIL 以安全调用 Python 回调
                    py::gil_scoped_acquire acquire;
                    error(code, std::string(msg.CString()));
                    std::cout << "[Wrapper] Python error callback done" << std::endl;
                    std::cout.flush();
                } else {
                    std::cout << "[Wrapper] No error callback set" << std::endl;
                }
                delete this;
            }
        };
        
        auto* cb = new Callback();
        cb->success = onSuccess;
        cb->error = onError;
        cb->currentUserId = &currentUserId_;
        cb->userId = userId;
        
        std::cout << "[Wrapper] Calling V2TIMManager::Login..." << std::endl;
        std::cout.flush();
        V2TIMManager::GetInstance()->Login(V2TIMString(userId.c_str()), V2TIMString(userSig.c_str()), cb);
        std::cout << "[Wrapper] V2TIMManager::Login called, waiting for callback..." << std::endl;
        std::cout.flush();
#else
        currentUserId_ = userId;
        if (onSuccess) onSuccess();
#endif
    }
    
    void logout(SuccessCallback onSuccess, ErrorCallback onError) {
#if HAS_REAL_SDK
        class Callback : public V2TIMCallback {
        public:
            SuccessCallback success;
            ErrorCallback error;
            std::string* currentUserId;
            
            void OnSuccess() override {
                currentUserId->clear();
                if (success) {
                    py::gil_scoped_acquire acquire;
                    success();
                }
                delete this;
            }
            
            void OnError(int code, const V2TIMString& msg) override {
                if (error) {
                    py::gil_scoped_acquire acquire;
                    error(code, std::string(msg.CString()));
                }
                delete this;
            }
        };
        
        auto* cb = new Callback();
        cb->success = onSuccess;
        cb->error = onError;
        cb->currentUserId = &currentUserId_;
        
        V2TIMManager::GetInstance()->Logout(cb);
#else
        currentUserId_.clear();
        if (onSuccess) onSuccess();
#endif
    }
    
    void sendTextMessage(const std::string& toUserId, const std::string& text,
                         SuccessCallback onSuccess, ErrorCallback onError) {
        std::cout << "[Wrapper] Send to " << toUserId << ": " << text << std::endl;
        
#if HAS_REAL_SDK
        class Callback : public V2TIMSendCallback {
        public:
            SuccessCallback success;
            ErrorCallback error;
            
            void OnSuccess(const V2TIMMessage& msg) override {
                if (success) {
                    py::gil_scoped_acquire acquire;
                    success();
                }
                delete this;
            }
            
            void OnError(int code, const V2TIMString& msg) override {
                if (error) {
                    py::gil_scoped_acquire acquire;
                    error(code, std::string(msg.CString()));
                }
                delete this;
            }
            
            void OnProgress(uint32_t progress) override {}
        };
        
        V2TIMMessage msg = V2TIMManager::GetInstance()->GetMessageManager()->CreateTextMessage(V2TIMString(text.c_str()));
        
        auto* cb = new Callback();
        cb->success = onSuccess;
        cb->error = onError;
        
        V2TIMManager::GetInstance()->GetMessageManager()->SendMessage(
            msg, V2TIMString(toUserId.c_str()), V2TIMString(),
            V2TIM_PRIORITY_DEFAULT, false, V2TIMOfflinePushInfo(), cb
        );
#else
        if (onSuccess) onSuccess();
#endif
    }
    
    void sendGroupTextMessage(const std::string& groupId, const std::string& text,
                               SuccessCallback onSuccess, ErrorCallback onError) {
#if HAS_REAL_SDK
        class Callback : public V2TIMSendCallback {
        public:
            SuccessCallback success;
            ErrorCallback error;
            
            void OnSuccess(const V2TIMMessage& msg) override {
                if (success) {
                    py::gil_scoped_acquire acquire;
                    success();
                }
                delete this;
            }
            
            void OnError(int code, const V2TIMString& msg) override {
                if (error) {
                    py::gil_scoped_acquire acquire;
                    error(code, std::string(msg.CString()));
                }
                delete this;
            }
            
            void OnProgress(uint32_t progress) override {}
        };
        
        V2TIMMessage msg = V2TIMManager::GetInstance()->GetMessageManager()->CreateTextMessage(V2TIMString(text.c_str()));
        
        auto* cb = new Callback();
        cb->success = onSuccess;
        cb->error = onError;
        
        V2TIMManager::GetInstance()->GetMessageManager()->SendMessage(
            msg, V2TIMString(), V2TIMString(groupId.c_str()),
            V2TIM_PRIORITY_DEFAULT, false, V2TIMOfflinePushInfo(), cb
        );
#else
        if (onSuccess) onSuccess();
#endif
    }
    
    void getConversationList(uint64_t nextSeq, int count,
                              ConversationCallback callback, ErrorCallback onError) {
#if HAS_REAL_SDK
        class Callback : public V2TIMValueCallback<V2TIMConversationResult> {
        public:
            ConversationCallback convCallback;
            ErrorCallback error;
            
            void OnSuccess(const V2TIMConversationResult& result) override {
                if (convCallback) {
                    py::gil_scoped_acquire acquire;
                    std::vector<ConversationInfo> convs;
                    for (size_t i = 0; i < result.conversationList.Size(); ++i) {
                        const auto& conv = result.conversationList[i];
                        ConversationInfo info;
                        info.conversationId = std::string(conv.conversationID.CString());
                        info.unreadCount = conv.unreadCount;
                        info.type = static_cast<int>(conv.type);
                        if (conv.type == V2TIM_C2C) {
                            info.userId = std::string(conv.userID.CString());
                        } else {
                            info.groupId = std::string(conv.groupID.CString());
                        }
                        info.showName = std::string(conv.showName.CString());
                        convs.push_back(info);
                    }
                    convCallback(convs);
                }
                delete this;
            }
            
            void OnError(int code, const V2TIMString& msg) override {
                if (error) {
                    py::gil_scoped_acquire acquire;
                    error(code, std::string(msg.CString()));
                }
                delete this;
            }
        };
        
        auto* cb = new Callback();
        cb->convCallback = callback;
        cb->error = onError;
        
        V2TIMManager::GetInstance()->GetConversationManager()->GetConversationList(nextSeq, count, cb);
#else
        if (callback) callback(std::vector<ConversationInfo>());
#endif
    }
    
    void getHistoryMessageList(const std::string& conversationId, int count,
                                const std::string& lastMsgId,
                                MessageCallback callback, ErrorCallback onError) {
        if (callback) callback(std::vector<MessageContent>());
    }
    
    void setMessageListener(MessageCallback callback) {
        onMessage_ = callback;
#if HAS_REAL_SDK
        msgListener_.messageCallback = callback;
#endif
    }
    
    void setConnectListener(ConnectCallback callback) {
        onConnect_ = callback;
#if HAS_REAL_SDK
        sdkListener_.connectCallback = callback;
#endif
    }
    
    void setConversationListener(ConversationCallback callback) {
        onConversation_ = callback;
#if HAS_REAL_SDK
        convListener_.conversationCallback = callback;
#endif
    }
    
    int getLoginStatus() const {
#if HAS_REAL_SDK
        return static_cast<int>(V2TIMManager::GetInstance()->GetLoginStatus());
#else
        return currentUserId_.empty() ? 3 : 1;
#endif
    }
    
    std::string getLoginUserId() const {
#if HAS_REAL_SDK
        return std::string(V2TIMManager::GetInstance()->GetLoginUser().CString());
#else
        return currentUserId_;
#endif
    }
    
    static std::string getVersion() {
#if HAS_REAL_SDK
        return std::string(V2TIMManager::GetInstance()->GetVersion().CString());
#else
        return "0.0.0-stub";
#endif
    }

private:
    bool initialized_;
    int64_t sdkAppId_;
    std::string currentUserId_;
    
    MessageCallback onMessage_;
    ConnectCallback onConnect_;
    ConversationCallback onConversation_;
    
#if HAS_REAL_SDK
    LogListenerImpl logListener_;
    SDKListenerImpl sdkListener_;
    SimpleMsgListenerImpl msgListener_;
    ConversationListenerImpl convListener_;
#endif
};

} // namespace tencent_im

// ============================================================
// pybind11 模块
// ============================================================

PYBIND11_MODULE(tencent_im, m) {
    m.doc() = "腾讯云 IM C++ SDK Python 绑定";
    
#if HAS_REAL_SDK
    m.attr("__version__") = "1.0.0-real";
    m.attr("__sdk_mode__") = "real";
#else
    m.attr("__version__") = "1.0.0-stub";
    m.attr("__sdk_mode__") = "stub";
#endif
    
    using namespace tencent_im;
    
    py::class_<SDKConfig>(m, "SDKConfig")
        .def(py::init<>())
        .def(py::init<const std::string&, const std::string&, int>(),
             py::arg("log_path"), py::arg("data_path"), py::arg("log_level") = 3)
        .def_readwrite("log_path", &SDKConfig::logPath)
        .def_readwrite("data_path", &SDKConfig::dataPath)
        .def_readwrite("log_level", &SDKConfig::logLevel);
    
    py::class_<MessageContent>(m, "MessageContent")
        .def(py::init<>())
        .def_readwrite("msg_id", &MessageContent::msgId)
        .def_readwrite("sender", &MessageContent::sender)
        .def_readwrite("text", &MessageContent::text)
        .def_readwrite("timestamp", &MessageContent::timestamp)
        .def_readwrite("msg_type", &MessageContent::msgType)
        .def_readwrite("is_self", &MessageContent::isSelf);
    
    py::class_<ConversationInfo>(m, "ConversationInfo")
        .def(py::init<>())
        .def_readwrite("conversation_id", &ConversationInfo::conversationId)
        .def_readwrite("user_id", &ConversationInfo::userId)
        .def_readwrite("group_id", &ConversationInfo::groupId)
        .def_readwrite("show_name", &ConversationInfo::showName)
        .def_readwrite("unread_count", &ConversationInfo::unreadCount)
        .def_readwrite("type", &ConversationInfo::type);
    
    py::class_<IMSDKWrapper>(m, "IMSDKWrapper")
        .def(py::init<>())
        .def("init", &IMSDKWrapper::init)
        .def("uninit", &IMSDKWrapper::uninit)
        .def("login", &IMSDKWrapper::login,
             py::arg("user_id"), py::arg("user_sig"),
             py::arg("on_success") = nullptr, py::arg("on_error") = nullptr)
        .def("logout", &IMSDKWrapper::logout,
             py::arg("on_success") = nullptr, py::arg("on_error") = nullptr)
        .def("send_text_message", &IMSDKWrapper::sendTextMessage,
             py::arg("to_user_id"), py::arg("text"),
             py::arg("on_success") = nullptr, py::arg("on_error") = nullptr)
        .def("send_group_text_message", &IMSDKWrapper::sendGroupTextMessage,
             py::arg("group_id"), py::arg("text"),
             py::arg("on_success") = nullptr, py::arg("on_error") = nullptr)
        .def("get_conversation_list", &IMSDKWrapper::getConversationList,
             py::arg("next_seq") = 0, py::arg("count") = 20,
             py::arg("callback") = nullptr, py::arg("on_error") = nullptr)
        .def("get_history_message_list", &IMSDKWrapper::getHistoryMessageList,
             py::arg("conversation_id"), py::arg("count") = 20, py::arg("last_msg_id") = "",
             py::arg("callback") = nullptr, py::arg("on_error") = nullptr)
        .def("set_message_listener", &IMSDKWrapper::setMessageListener)
        .def("set_connect_listener", &IMSDKWrapper::setConnectListener)
        .def("set_conversation_listener", &IMSDKWrapper::setConversationListener)
        .def("get_login_status", &IMSDKWrapper::getLoginStatus)
        .def("get_login_user_id", &IMSDKWrapper::getLoginUserId)
        .def_static("get_version", &IMSDKWrapper::getVersion);
    
    m.def("get_sdk_version", &IMSDKWrapper::getVersion);
}
