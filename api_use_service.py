"""
主服务文件 - 整合所有服务层功能
"""

# 导入所有服务层
from auth_service import generate_id, generate_plg_key, generate_token, get_user_id, user_login, _get_auth_token_from_request, _verify_login_token, _extract_user_id_from_token
from api_key_services import issue_api_key_prepaid, consume_reward_quota, consume_prepaid_quota, generate_invite_code, _get_user_bound_parent_tokens, _parse_invite_code
from ai_model_services import veo3_tuzi_video, get_subscription_model, user_api_key, record_user_api_activity
from utility_services import pay_status_check, get_global_active_time_window, _extract_and_encrypt_api_key_from_text, _encrypt_api_key_output, get_video_task_by_id

# 导出所有服务函数
__all__ = [
    # 认证服务
    'generate_id',
    'generate_plg_key',
    'generate_token',
    'get_user_id',
    'user_login',
    '_get_auth_token_from_request',
    '_verify_login_token',
    '_extract_user_id_from_token',
    
    # API密钥管理服务
    'issue_api_key_prepaid',
    'consume_reward_quota',
    'consume_prepaid_quota',
    'generate_invite_code',
    '_get_user_bound_parent_tokens',
    '_parse_invite_code',
    
    # AI插件调用服务
    'veo3_tuzi_video',
    'get_subscription_model',
    'user_api_key',
    'record_user_api_activity',
    
    # 工具类服务
    'pay_status_check',
    'get_global_active_time_window',
    '_extract_and_encrypt_api_key_from_text',
    '_encrypt_api_key_output',
    'get_video_task_by_id'
]

# 服务层分类信息
SERVICE_CATEGORIES = {
    'auth_services': [
        'generate_id',
        'generate_plg_key',
        'generate_token',
        'get_user_id',
        'user_login',
        '_get_auth_token_from_request',
        '_verify_login_token',
        '_extract_user_id_from_token'
    ],
    'api_key_services': [
        'issue_api_key_prepaid',
        'consume_reward_quota',
        'consume_prepaid_quota',
        'generate_invite_code',
        '_get_user_bound_parent_tokens',
        '_parse_invite_code'
    ],
    'ai_plugin_services': [
        'veo3_tuzi_video',
        'get_subscription_model',
        'user_api_key',
        'record_user_api_activity'
    ],
    'utility_services': [
        'pay_status_check',
        'get_global_active_time_window',
        '_extract_and_encrypt_api_key_from_text',
        '_encrypt_api_key_output',
        'get_video_task_by_id'
    ]
}

def get_service_info():
    """
    获取所有服务函数的信息
    """
    return {
        'total_services': len(__all__),
        'categories': SERVICE_CATEGORIES,
        'all_services': __all__
    }

# 示例：如何使用主服务
if __name__ == "__main__":
    info = get_service_info()
    print(f"总服务函数数量: {info['total_services']}")
    for category, services in info['categories'].items():
        print(f"{category}: {len(services)} 个函数")