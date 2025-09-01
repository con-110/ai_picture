from api_use_data import Users, db, ApiKeys,UserApiActivity,UserApiUseStation
from flask import request, jsonify
import redis
import re
from api_key_services import consume_reward_quota, consume_prepaid_quota
import random
from auth_service import _get_auth_token_from_request, _verify_login_token
from model_center import flux_kontext_pro, flux_kontext_max, Mid_journey_image, Mid_journey_video, veo3, veo3_tuzi_zi, flux_kontext_pro_kie, flux_kontext_max_kie,check_kie,check_tuzi,nano_banana_edit,qwen_image_edit
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from decimal import Decimal
import json
from crypto_utils import CryptoUtils


user_pay=os.getenv('Plug_list')
tuzi_cost=os.getenv('tuzi_cost_list')
kie_cost=os.getenv('kie_cost_list')

SMTP_SERVER = os.getenv('SMTP_SERVER','smtp.qq.com')  # 根据您的邮箱提供商修改
SMTP_PORT = 465
SMTP_USERNAME = os.getenv('SMTP_USERNAME')  # 发送方邮箱
SMTP_PASSWORD = os.getenv('SMTP_PASSWORD')  # 邮箱应用密码
ALERT_EMAIL = os.getenv('ALERT_EMAIL')  # 接收提醒的邮箱



# Redis连接配置
redis_client = redis.Redis(
    host=os.getenv('REDIS_HOST', 'localhost'),
    port=int(os.getenv('REDIS_PORT', 6379)),
    db=int(os.getenv('REDIS_DB', 0)),
    decode_responses=True
)

# 加密工具实例
crypto = CryptoUtils()

# 1. 随机生成id
def generate_id(prefix):
    # 使用微秒级时间戳提高精度
    timestamp = int(datetime.now().timestamp() * 1000000)  # 微秒级
    random_num = random.randint(10000, 99999)  # 扩大随机数范围
    return f"{prefix}{timestamp}{random_num}"

# veo3-fast结果获取
def veo3_tuzi_video(question,picture,model):
    try:
        if not question:
            raise ValueError("提示词不能为空")

        content = veo3_tuzi_zi(question, picture,model)
        if isinstance(content,dict) and content["success"]==False:
            raise Exception(content["data"])
        # 尝试提取视频链接 - 支持多种格式
        online_match = re.search(r'\[▶️ 在线观看\]\((https?://[^)]+)\)', content)
        download_match = re.search(r'\[⏬ 下载视频\]\((https?://[^)]+)\)', content)
        
        if online_match and download_match:
            return {
                "online": online_match.group(1),
                "download": download_match.group(1)
            }
        else:
            # 尝试提取直接的视频链接
            video_urls = re.findall(r'https?://[^\s]+\.mp4', content)
            if video_urls:
                # 如果找到视频链接，使用第一个作为在线观看和下载链接
                video_url = video_urls[0]
                return {
                    "online": video_url,
                    "download": video_url
                }
            else:
                # 如果没有找到mp4链接，尝试查找任何视频相关的链接
                general_urls = re.findall(r'https?://[^\s]+', content)
                if general_urls:
                    video_url = general_urls[0]
                    return {
                        "online": video_url,
                        "download": video_url
                    }
                else:
                    raise ValueError(f"获取veo3视频结果失败，返回内容：{content}")
            
    except Exception as e:
        # 不在这里插入数据库记录，让上层处理
        return {"success": False, "message": "veo3 Fast调用失败", "data": str(e)}


# 根据插件类型选择对应的表模型
def get_subscription_model(plugin_name):
    plugin_models = {
        'Mid_journey': ['Mid_journey'],
        'flux_kontext': ['flux_kontext'],
        'veo3': ['veo3', 'veo3 Fast']
    }
    
    if plugin_name not in plugin_models:
        return {"success": False, "message": "插件不存在", "data": {"message": "不支持的插件", "result": plugin_name}}
    
    return {"success": True, "message": "查询成功", "data": {"message": "支持的模型列表", "result": plugin_models[plugin_name]}}

def validate_request_params(plug,model,picture,question,api_key):
    """验证和提取请求参数"""
    
    if not picture:
        picture = "当前用户没有传入图片，请根据用户接下来的问题生成图片"
    
    if not all([plug, model, question]):
        return None, {"success": False, "message": "调用失败", "data": {"message": "缺少必要参数", "result": "plug, model, question"}}, 400
    
    if not api_key:
        return None, {"success": False, "message": "调用失败", "data": {"message": "缺少API Key", "result": "api_key"}}, 400
    
    return {
        'plug': plug,
        'model': model, 
        'picture': picture,
        'question': question,
        'api_key': api_key
    }, None, None

def validate_plugin_and_model(plug, model):
    """验证插件和模型的有效性"""
    try:
        Plug_list = json.loads(user_pay)
        tuzi_cost_list = json.loads(tuzi_cost)
        kie_cost_list = json.loads(kie_cost)
        
        if plug not in Plug_list:
            return None, None, None, {"success": False, "message": "调用失败", "data": {"message": "插件不存在", "result": plug}}, 400
        
        model_name = Plug_list[plug]
        if model not in model_name:
            return None, None, None, {"success": False, "message": "调用失败", "data": {"message": "模型不存在", "result": f"插件'{plug}'不支持模型'{model}'"}}, 404
        
        # 获取价格
        price = model_name[model]
        
        # 返回价格和两个平台的成本价格
        tuzi_cost_price = tuzi_cost_list.get(plug, {}).get(model, 0)
        kie_cost_price = kie_cost_list.get(plug, {}).get(model, 0)
        
        return price, tuzi_cost_price, kie_cost_price, None, None
    except Exception as e:
        return None, None, None, {"success": False, "message": "调用失败", "data": {"message": "配置解析错误", "result": str(e)}}, 500


def validate_api_key_and_user(api_key, call_id, model):
    """验证API密钥和用户状态"""
    # 验证API Key存在性
    api_key_record = ApiKeys.query.filter_by(api_key_encrypted=api_key).first()
    if not api_key_record:
        fail_record = UserApiUseStation(
            call_id=call_id,
            user_unique_id="UNKNOWN",
            created_at=datetime.now(),
            plug="unknown",
            model=model,
            platform="unknown",
            task_id=None,
            status='failed',
            first_data=json.dumps({
                'error': 'API Key不存在',
                'call_time': datetime.now().isoformat()
            })
        )
        db.session.add(fail_record)
        db.session.commit()
        return None, None, {"success": False, "message": "调用失败", "data": {"message": "API Key不存在", "result": None}}, 404
    
    user_unique_id = api_key_record.user_unique_id
    
    # 验证用户状态
    user = Users.query.filter_by(user_unique_id=user_unique_id).first()
    if not user:
        fail_record = UserApiUseStation(
            call_id=call_id,
            user_unique_id=user_unique_id,
            created_at=datetime.now(),
            plug="unknown",
            model=model,
            platform="unknown",
            task_id=None,
            status='failed',
            first_data=json.dumps({
                'error': 'user not found',
                'call_time': datetime.now().isoformat()
            })
        )
        db.session.add(fail_record)
        db.session.commit()
        return None, None, {"success": False, "message": "调用失败", "data": {"message": "用户不存在", "result": user_unique_id}}, 404
    
    if user.user_status != 'active':
        fail_record = UserApiUseStation(
            call_id=call_id,
            user_unique_id=user_unique_id,
            created_at=datetime.now(),
            plug="unknown",
            model=model,
            platform="unknown",
            task_id=None,
            status='failed',
            first_data=json.dumps({
                'error': f'user status is {user.user_status}',
                'call_time': datetime.now().isoformat()
            })
        )
        db.session.add(fail_record)
        db.session.commit()
        return None, None, {"success": False, "message": "调用失败", "data": {"message": "用户状态异常", "result": user.user_status}}, 403
    
    # 检查 API Key 状态
    if api_key_record.status != "usable":
        fail_record = UserApiUseStation(
            call_id=call_id,
            user_unique_id=user_unique_id,
            created_at=datetime.now(),
            plug="unknown",
            model=model,
            platform="unknown",
            task_id=None,
            status='failed',
            first_data=json.dumps({
                'error': f'API Key状态为 {api_key_record.status}',
                'call_time': datetime.now().isoformat()
            })
        )
        db.session.add(fail_record)
        db.session.commit()
        return None, None, {"success": False, "message": "调用失败", "data": {"message": "API_Key状态为", "result": api_key_record.status}}, 403
    
    # 检查过期时间
    if api_key_record.expires_at and api_key_record.expires_at <= datetime.now():
        fail_record = UserApiUseStation(
            call_id=call_id,
            user_unique_id=user_unique_id,
            created_at=datetime.now(),
            plug="unknown",
            model=model,
            platform="unknown",
            task_id=None,
            status='failed',
            first_data=json.dumps({
                'error': 'API_Key已过期',
                'call_time': datetime.now().isoformat()
            })
        )
        db.session.add(fail_record)
        db.session.commit()
        return None, None, {"success": False, "message": "调用失败", "data": {"message": "API_Key已过期", "result": None}}, 401
    
    return api_key_record, user, None, None

def call_flux_kontext_plugin_service(plug, model, question, picture):
    """调用具体的插件服务"""
    task_id = None
    result = None
    platform = None  # 新增平台标识
    
    try:
        if plug == "flux_kontext":
            if model == "pro":
                try:
                    # 优先调用kie模型
                    response = flux_kontext_pro_kie(question, picture)
                    print(response)
                    print(type(response))
                    if "success" in response and response["success"]==False:
                        raise Exception(response["data"])
                    task_id = response["data"]["taskId"]
                    result = "仍在生成中，后续加入"
                    platform = "kie"
                    print(f"flux_kontext pro调用成功 - 平台: kie")
                except Exception as kie_error:
                    print(f"kie模型调用失败，回退到tuzi模型: {str(kie_error)}") 
                    try:
                        # 回退到tuzi模型
                        task_id = flux_kontext_pro(question, picture)
                        result = "仍在生成中，后续加入"
                        platform = "tuzi"
                        print(task_id)
                        if "success" in task_id and task_id["success"]==False:
                            raise Exception(task_id["data"])
                        print(f"flux_kontext pro调用成功 - 平台: tuzi")
                    except Exception as tuzi_error:
                        # tuzi也失败了，但tuzi会扣费，需要特殊处理
                        print(f"tuzi模型也调用失败: {str(tuzi_error)}")
                        return None, None, "tuzi", {"success": False, "message": "调用失败", "data": {"message": "调用失败", "result": str(tuzi_error)}}, 500
            elif model == "max":
                try:
                    # 优先调用kie模型
                    response = flux_kontext_max_kie(question, picture)
                    if "success" in response and response["success"]==False:
                        raise Exception(response["data"])
                    task_id = response["data"]["taskId"]
                    result = "仍在生成中，后续加入"
                    platform = "kie"
                    print(f"flux_kontext max调用成功 - 平台: kie")
                except Exception as kie_error:
                    print(f"kie模型调用失败，回退到tuzi模型: {str(kie_error)}")
                    try:
                        # 回退到tuzi模型
                        task_id = flux_kontext_max(question, picture)
                        if "success" in response and response["success"]==False:
                            raise Exception(task_id["data"])
                        result = "仍在生成中，后续加入"
                        platform = "tuzi"
                        print(f"flux_kontext max调用成功 - 平台: tuzi")
                    except Exception as tuzi_error:
                        # tuzi也失败了，但tuzi会扣费，需要特殊处理
                        print(f"tuzi模型也调用失败: {str(tuzi_error)}")
                        return None, None, "tuzi", {"success": False, "message": "调用失败", "data": {"message": "调用失败", "result": str(tuzi_error)}}, 500
        return task_id, result, platform, None, None
    except Exception as e:
        # 解析异常信息，处理MidJourney Video API错误格式
        error_str = str(e)
        return None, None, None, {"success": False, "message": "调用失败", "data": {"message": "系统异常", "result": error_str}}, 500

def call_veo3_plugin_service(plug, model, question, picture):
    """调用具体的插件服务"""
    task_id = None
    result = None
    platform = None  # 新增平台标识
    try:
        if plug == "veo3":
            if model=="fast":
                try:
                    # 优先调用kie模型
                    response = veo3(question, picture,model)
                    print(response)
                    if "success" in response and response["success"]==False:
                        raise Exception(response["data"])
                    task_id = response["data"]["taskId"]
                    result = "仍在生成中，后续加入"
                    platform = "kie"
                    print(f"veo3 Fast调用成功 - 平台: kie")
                except Exception as kie_error:
                    print(f"kie模型调用失败，回退到tuzi模型: {str(kie_error)}")
                    try:
                        # 回退到tuzi模型
                        task_id = veo3_tuzi_video(question, picture,model)
                        print("veo3_tuzi_video:",task_id)
                        if "success" in response and response["success"]==False:
                            raise Exception(task_id["data"])
                        result = "仍在生成中，后续加入"
                        platform = "tuzi"
                        print(f"veo3 Fast调用成功 - 平台: tuzi")
                    except Exception as tuzi_error:
                        # tuzi也失败了，但tuzi会扣费，需要特殊处理
                        print(f"tuzi模型也调用失败: {str(tuzi_error)}")
                        return None, None, "tuzi", {"success": False, "message": "调用失败", "data": {"message": "调用失败", "result": str(tuzi_error)}}, 500
    
        return task_id, result, platform, None, None
    except Exception as e:
        # 解析异常信息，处理MidJourney Video API错误格式
        error_str = str(e)
        return None, None, None, {"success": False, "message": "调用失败", "data": {"message": "系统异常", "result": error_str}}, 500

def call_mid_journey_plugin_service(plug, model, question, picture):
    """调用具体的插件服务"""
    try:
        if plug == "Mid_journey":
            if model == "image":
                prompt=f"{picture} {question}"
                response = Mid_journey_image(prompt)
                if "success" in response and response["success"]==False:
                    raise Exception(response["data"])
                task_id = response["result"]
                result = "仍在生成中，后续加入"
                platform = "RenderPass"  # Mid_journey只有一个平台
                print(f"Mid_journey image调用成功 - 平台: RenderPass")
            elif model == "video":
                if not picture:
                    return None, None, None, {"success": False, "message": "调用失败", "data": {"message": "图片不能为空", "result": None}}, 400
                response = Mid_journey_video(question, picture)
                if "success" in response and response["success"]==False:
                    raise Exception(response["data"])
                if response["msg"] == "success":
                    task_id = response["data"]["taskId"]
                    result = "仍在生成中，后续加入"
                    platform = "kie"
                    print(f"Mid_journey video调用成功 - 平台: kie")
                    # 解析异常信息，处理MidJourney Video API错误格式
        return task_id, result, platform, None, None
    except Exception as e:
        # 解析异常信息，处理MidJourney Video API错误格式
        error_str = str(e)
        return None, None, None, {"success": False, "message": "调用失败", "data": {"message": "系统异常", "result": error_str}}, 500

def call_banana_plugin_service(question, picture):
    """调用具体的插件服务"""
    task_id = None
    result = None
    platform = None  # 新增平台标识
    try:
        response = nano_banana_edit(question, picture)
        print(response)
        if "success" in response and response["success"]==False:
            raise Exception(response["data"])
        if response["code"] == 200:
            task_id = response["data"]["taskId"]
            result = "仍在生成中，后续加入"
            platform = "kie"  
            print(f"nano-banana-edit调用成功 - 平台: kie")
        return task_id, result, platform, None, None
    except Exception as e:
        error_str = str(e)
        return None, None, None, {"success": False, "message": "调用失败", "data": {"message": "api调用失败", "result": error_str}}, 500

def call_qwen_image_edit_plugin_service(question, picture):
    """调用具体的插件服务"""
    task_id = None
    result = None
    platform = None  # 新增平台标识
    try:
        response = qwen_image_edit(question, picture)
        print(response)
        if "success" in response and response["success"]==False:
            raise Exception(response["data"])
        if response["code"] == 200:
            task_id = response["data"]["taskId"]
            result = "仍在生成中，后续加入"
            platform = "kie"  
            print(f"qwen-image-edit调用成功 - 平台: kie") 
        return task_id, result, platform, None, None
    except Exception as e:
        error_str = str(e)
        return None, None, None, {"success": False, "message": "调用失败", "data": {"message": "api调用失败", "result": error_str}}, 500

def process_payment_and_record(user, api_key_record, price, cost_price, call_id, user_unique_id, api_key, model, picture, question, result, task_id, plug, platform):
    """处理付费和记录逻辑"""
    # 优先使用奖励额度
    if consume_reward_quota(api_key_record):
        return create_success_record(
            call_id, user_unique_id, api_key, model, picture, question, result, task_id, plug,
            user, api_key_record, pay_price=0, cost=cost_price, platform=platform
        )
    
    # 使用预付费余额
    elif consume_prepaid_quota(user, price):
        return create_success_record(
            call_id, user_unique_id, api_key, model, picture, question, result, task_id, plug,
            user, api_key_record, pay_price=price, cost=cost_price, platform=platform
        )
    
    # 余额不足
    else:
        # 记录失败到UserApiUseStation表
        use_station_record = UserApiUseStation(
            call_id=call_id,
            user_unique_id=user_unique_id,
            created_at=datetime.now(),
            plug=plug,
            model=model,
            platform=platform,
            task_id=task_id,
            status='failed',
            first_data=json.dumps({
                'question': question,
                'picture': picture,
                'error': '用户余额不足',
                'call_time': datetime.now().isoformat()
            })
        )
        
        db.session.add(use_station_record)
        db.session.commit()
        return {"success": False, "message": "调用失败", "data": {"message": "用户余额不足", "result": None}}, 403

def create_success_record(call_id, user_unique_id, api_key, model, picture, question, result, task_id, plug, user, api_key_record, pay_price, cost, platform=None):
    """创建成功记录"""
    
    # 更新用户统计
    if user.total_use_num is None:
        user.total_use_num = 0
    user.total_use_num += 1
    
    # 如果是付费调用，扣除余额
    if pay_price > 0:
        if user.amount is None:
            user.amount = Decimal('0.00')
        price_num = Decimal(str(pay_price))
        user.amount -= price_num
    
    api_key_record.last_used_at = datetime.now()
    
    try:
        # 记录所有成功的API调用活动（包括免费和付费）
        record_user_api_activity(user_unique_id, plug, model, call_id, pay_price, cost, task_id, platform)
        
        print(f"成功记录API活动：call_id={call_id}, plug={plug}, model={model}")
        
        try:
            if platform == "kie":
                kie_balance = check_kie()
                print(f"检查kie平台余额: {kie_balance}")
                if kie_balance < 50:
                    send_balance_alert(platform_name="kie", current_balance=kie_balance)
                    print(f"kie平台余额不足({kie_balance})，已发送邮件提醒")
            elif platform == "tuzi":
                tuzi_balance = check_tuzi()
                print(f"检查tuzi平台余额: {tuzi_balance}")
                if tuzi_balance < 50:
                    send_balance_alert(platform_name="tuzi", current_balance=tuzi_balance)
                    print(f"tuzi平台余额不足({tuzi_balance})，已发送邮件提醒")
        except Exception as balance_check_error:
            print(f"余额检查失败: {str(balance_check_error)}")
        
    except Exception as e:
        print(f"记录失败，回滚事务：{str(e)}")
        db.session.rollback()
        raise e 
    
    return generate_success_response(plug, model, task_id, result)

def generate_success_response(plug, model, task_id, result):
    """生成成功响应"""
    base_response = {
        'success': True,
        'timestamp': datetime.now().isoformat(),
        'message': "调用成功"
    }
    
    if plug == "Mid_journey":
        if model in ["image", "video"]:
            base_response['data'] = {'message': "正在生成中，请稍后输入任务id查看结果",'result':task_id}
    elif plug == "flux_kontext":
        if model in ["pro", "max"]:
            base_response['data'] = {'message': "正在生成中，请稍后输入任务id查看结果",'result':task_id}
    elif plug == "veo3":
        if model == "fast":
            # 检查task_id是否为字典格式（kie模型返回）
            if isinstance(task_id, dict) and (task_id.get("download") or task_id.get("online")):
                base_response['data'] = {"message":"生成成功",'result': task_id}
            else:
                # task_id为字符串或包含完整结果（tuzi模型返回）
                base_response['data'] = {'message': "正在生成中，请稍后输入任务id查看结果",'result':task_id}
        if model == "quality":
            base_response['data'] = {'result': result}
            # 检查task_id是否为字典格式（kie模型返回）
            if isinstance(task_id, dict) and (not task_id.get("download") or not task_id.get("online")):
                base_response['data'] = {'message': " 正在生成中，请稍后输入任务id查看结果",'result':task_id}
            else:
                # task_id为字符串或包含完整结果（tuzi模型返回）
                base_response['data'] = {"message":"生成成功",'result': task_id}
    elif plug=="google":
        if model=="nano-banana-edit":
            base_response['data'] = {'message': "正在生成中，请稍后输入任务id查看结果",'result':task_id}
    elif plug=="qwen":
        if model=="image-edit":
            base_response['data'] = {'message': "正在生成中，请稍后输入任务id查看结果",'result':task_id}
    else:
        base_response['data'] = {'message': "正在生成中，请稍后输入任务id查看结果",'result':task_id}

    return base_response, 200

def user_api_key(plug,model,picture,question,api_key):
    """重构后的主函数"""
    try:
        call_id = generate_id("call")
        # 1. 验证请求参数
        params, error_response, status_code = validate_request_params(plug,model,picture,question,api_key)
        if error_response:
            return jsonify(error_response), status_code
        
        plug = params['plug']
        model = params['model']
        picture = params['picture']
        question = params['question']
        api_key = params['api_key']
        
        # 2. 验证插件和模型，获取价格和成本
        price, tuzi_cost_price, kie_cost_price, error_response, status_code = validate_plugin_and_model(plug, model)
        if error_response:
            fail_subscription = get_subscription_model(plug)(
                call_id=call_id,
                user_unique_id="UNKNOWN",
                api_key_encrypted=api_key,
                call_result="failed",
                model=model,
                fail_reason=error_response["message"],
                call_time=datetime.now(),
                order_time=datetime.now()
            )
            db.session.add(fail_subscription)
            db.session.commit()
            return jsonify(error_response), status_code
        
        # 3. 验证API密钥和用户
        api_key_record, user, error_response, status_code = validate_api_key_and_user(api_key, call_id, model)
        if error_response:
            return jsonify(error_response), status_code
        print("2")
        user_unique_id = user.user_unique_id
        print("3")
        # 4. 调用插件服务
        if plug == "Mid_journey":
            if model=="video":
                kie_balance = check_kie()
                print(f"检查kie平台余额: {kie_balance}")
                if kie_balance < 50:
                    send_balance_alert(platform_name="kie", current_balance=kie_balance)
                    print(f"kie平台余额不足({kie_balance})，已发送邮件提醒")
            task_id, result, platform, error_response, status_code = call_mid_journey_plugin_service(plug, model, question, picture)
        if plug=="veo3":
            try:
                kie_balance = check_kie()
                print(f"检查kie平台余额: {kie_balance}")
                if kie_balance < 50:
                    send_balance_alert(platform_name="kie", current_balance=kie_balance)
                    print(f"kie平台余额不足({kie_balance})，已发送邮件提醒")
                tuzi_balance = check_tuzi()
                print(f"检查tuzi平台余额: {tuzi_balance}")
                if tuzi_balance < 50:
                    send_balance_alert(platform_name="tuzi", current_balance=tuzi_balance)
                    print(f"tuzi平台余额不足({tuzi_balance})，已发送邮件提醒")
            except Exception as balance_check_error:
                print(f"余额检查失败: {str(balance_check_error)}")
            task_id, result, platform, error_response, status_code = call_veo3_plugin_service(plug, model, question, picture)
        if plug=="flux_kontext":
            try:
                kie_balance = check_kie()
                print(f"检查kie平台余额: {kie_balance}")
                if kie_balance < 50:
                    send_balance_alert(platform_name="kie", current_balance=kie_balance)
                    print(f"kie平台余额不足({kie_balance})，已发送邮件提醒")
                tuzi_balance = check_tuzi()
                print(f"检查tuzi平台余额: {tuzi_balance}")
                if tuzi_balance < 50:
                    send_balance_alert(platform_name="tuzi", current_balance=tuzi_balance)
                    print(f"tuzi平台余额不足({tuzi_balance})，已发送邮件提醒")
            except Exception as balance_check_error:
                print(f"余额检查失败: {str(balance_check_error)}")
            task_id, result, platform, error_response, status_code = call_flux_kontext_plugin_service(plug, model, question, picture)
        if plug=="google":
            if model=="nano-banana-edit":
                task_id, result, platform, error_response, status_code = call_banana_plugin_service(question, picture)
        if plug=="qwen":
            if model=="image-edit":
                task_id, result, platform, error_response, status_code = call_qwen_image_edit_plugin_service(question, picture)
        if error_response:
            # 记录失败调用到UserApiUseStation表
            use_station_record = UserApiUseStation(
                call_id=call_id,
                user_unique_id=user_unique_id,
                created_at=datetime.now(),
                plug=plug,
                model=model,
                platform=platform if 'platform' in locals() else 'unknown',
                task_id=task_id if 'task_id' in locals() else None,
                status='failed',
                first_data=json.dumps({
                    'question': question,
                    'picture': picture,
                    'error': error_response["message"],
                    'call_time': datetime.now().isoformat()
                })
            )
            db.session.add(use_station_record)
            
            # 特殊处理：如果是tuzi平台失败，需要扣费并记录到UserApiActivity表
            if platform == 'tuzi':
                # 根据平台选择成本价格
                cost_price = tuzi_cost_price
                
                # tuzi平台失败也要扣费，优先使用奖励额度
                if consume_reward_quota(api_key_record):
                    pay_price = 0
                elif consume_prepaid_quota(user, price):
                    pay_price = price
                else:
                    # 余额不足，记录失败（已在UserApiUseStation中记录）
                    db.session.commit()
                    return jsonify({"success": False, "message": "调用失败", "data": {"message": "用户余额不足", "result": None}}), 403
                
                # 记录tuzi平台失败但扣费的情况到UserApiActivity表
                current_time = datetime.now()
                activity = UserApiActivity(
                    call_id=call_id,
                    user_unique_id=user_unique_id,
                    plug=plug,
                    model=model,
                    last_api_call_time=current_time,
                    pay_price=pay_price,
                    cost=cost_price,
                    task_id=None,
                    platform=platform,
                    record_type='Tuzi_Charged'
                )
                db.session.add(activity)
            db.session.commit()
            return jsonify(error_response), status_code

        # 6. 根据平台选择成本价格
        cost_price = tuzi_cost_price if platform == 'tuzi' else kie_cost_price
        
        # 7. 记录到UserApiUseStation表（所有调用记录）
        use_station_record = UserApiUseStation(
            call_id=call_id,
            user_unique_id=user_unique_id,
            created_at=datetime.now(),
            plug=plug,
            model=model,
            platform=platform,
            task_id=task_id,
            status='success',
            first_data=json.dumps({
                'question': question,
                'picture': picture,
                'result': result,
                'call_time': datetime.now().isoformat()
            })
        )
        db.session.add(use_station_record)
        
        # 8. 处理付费和记录
        response, status_code = process_payment_and_record(
            user, api_key_record, price, cost_price, call_id, user_unique_id, 
            api_key, model, picture, question, result, task_id, plug, platform
        )
        
        return jsonify(response), status_code
        
    except Exception as e:
        return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "调用失败",
            'data': {'message': '系统异常', 'result': str(e)}
        }), 500

def record_user_api_activity(user_unique_id, plug, model, call_id, pay_price, cost,task_id,platform=None) -> None:
    """
    记录用户每次成功的API调用：每次成功调用插入一条新记录
    """
    try:
        # 跳过无效的用户ID
        if not user_unique_id or user_unique_id == "UNKNOWN":
            return
        current_time = datetime.now()
        # 每次成功调用都插入一条新记录
        activity = UserApiActivity(
            call_id=call_id,
            user_unique_id=user_unique_id,
            plug=plug,
            model=model,
            last_api_call_time=current_time,
            pay_price=pay_price,
            cost=cost,
            platform=platform,
            task_id=task_id,  # 添加平台信息
            record_type='API_Call'  # 添加记录类型
        )
        db.session.add(activity)
        db.session.commit()

    except Exception:
        # 活跃度记录失败不影响主流程，静默处理
        db.session.rollback()
        return

def send_balance_alert(platform_name, current_balance, threshold=50):
    """发送余额不足邮件提醒"""
    # 检查配置
    if not all([SMTP_USERNAME, SMTP_PASSWORD, ALERT_EMAIL]):
        print("❌ 邮件配置不完整")
        return False
    try:
        # 创建邮件内容
        subject = f"⚠️ {platform_name}平台余额不足警告"
        body = f"""尊敬的管理员，
        
        您的{platform_name}平台余额已低于预警阈值！

        当前余额: {current_balance}
        预警阈值: {threshold}
        检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

        请及时充值以确保服务正常运行。

        此邮件由系统自动发送，请勿回复。"""
        
        # 创建邮件对象
        msg = MIMEMultipart()
        msg['From'] = SMTP_USERNAME
        msg['To'] = ALERT_EMAIL
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        # ✅ 正确的QQ邮箱连接方式
        server = smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, timeout=30)
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.sendmail(SMTP_USERNAME, ALERT_EMAIL, msg.as_string())
        server.quit()
        
        print(f"✅ {platform_name}余额警告邮件发送成功")
        return True
        
    except Exception as e:
        print(f"❌ 发送失败: {e}")
        return False

#查询kie余额
def check_kie_amount():
    res=check_kie()
    print(res)
    return res

#检查tuzi余额
def check_tuzi_amount():
    res=check_tuzi()
    return res

def update_use_station_second_data(task_id, result_data):
    """更新UserApiUseStation表的second_data字段"""
    try:
        # 根据task_id查找记录
        use_station_record = UserApiUseStation.query.filter_by(task_id=task_id).first()
        
        if use_station_record:
            # 更新second_data字段
            use_station_record.second_data = json.dumps({
                'result': result_data,
                'query_time': datetime.now().isoformat()
            })
            
            db.session.commit()
            print(f"成功更新UserApiUseStation记录的second_data: task_id={task_id}")
            return True
        else:
            print(f"未找到对应的UserApiUseStation记录: task_id={task_id}")
            return False
            
    except Exception as e:
        print(f"更新UserApiUseStation记录失败: {str(e)}")
        db.session.rollback()
        return False
