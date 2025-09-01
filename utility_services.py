from api_use_data import Users, db, ApiKeys, Order, UserApiActivity, InviteRewards, UnifiedCallRecords
from flask import request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
import redis
import random
from model_center import flux_kontext_pro, flux_kontext_max, Mid_journey_image, Mid_journey_video, veo3, veo3_tuzi_zi
import os
from datetime import datetime, timedelta
from decimal import Decimal
import json
from crypto_utils import CryptoUtils
# 添加缺少的导入
from auth_service import _get_auth_token_from_request, _verify_login_token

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
    timestamp = int(datetime.now().timestamp())
    random_num = random.randint(1000, 9999)
    return f"{prefix}{timestamp}{random_num}"

#模拟支付结果
def pay_status_check(status):
    if status == "success":
        return jsonify({
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'message': "支付成功",
            'data': {'status': 'success'}
        }), 200
    if status == "failed":
        return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "支付失败",
            'data': {'status': 'failed'}
        }), 400
    return jsonify({
        'success': False,
        'timestamp': datetime.now().isoformat(),
        'message': "参数错误",
        'data': {'error': 'invalid status'}
    }), 400

#获取全站活跃调用时间段统计
def get_global_active_time_window():
    try:
        token = _get_auth_token_from_request()
        ok, user_or_err = _verify_login_token(token)
        if not ok:
            return jsonify({'success': False, 'timestamp': datetime.now().isoformat(),'message': "获取失败", 'data': {'error':user_or_err}}), 401

        # 仅接受 GET
        range_param = request.args.get("range", "week").lower()
        window_minutes = request.args.get("window_minutes", default=30, type=int)

        # 合法化窗口大小
        if not isinstance(window_minutes, int):
            window_minutes = 30
        window_minutes = max(5, min(180, window_minutes))

        # 时间范围映射
        now = datetime.now()
        if range_param == "month":
            days = 30
            range_label = "近一个月"
        elif range_param == "quarter":
            days = 90
            range_label = "近一个季度"
        else:
            days = 7
            range_label = "近一星期"
        start_time = now - timedelta(days=days)

        activities = UserApiActivity.query.filter(
            UserApiActivity.created_at >= start_time,
            UserApiActivity.created_at <= now
        ).all()

        if not activities:
            return jsonify({
                'success': True,
                'timestamp': datetime.now().isoformat(),
                'message': "查询失败",
                'data': {'error':f"{range_label}内暂无调用记录"}
            }), 200

        minutes_in_day = []
        for a in activities:
            t = a.last_api_call_time or a.created_at
            if not t:
                continue
            minutes_in_day.append(t.hour * 60 + t.minute)

        if not minutes_in_day:
            return jsonify({'success': True, 'timestamp': datetime.now().isoformat(), 
            'message':"查询失败", 'data': {"error":f"{range_label}内暂无有效的调用时间"}}), 200
        minutes_in_day.sort()
        extended = minutes_in_day + [m + 1440 for m in minutes_in_day]

        best_count = -1
        best_start = 0
        i = 0
        for j in range(len(extended)):
            while extended[j] - extended[i] >= window_minutes:
                i += 1
            count = j - i + 1
            if count > best_count:
                best_count = count
                best_start = extended[i]

        start_minute = best_start % 1440
        end_minute = (start_minute + window_minutes) % 1440

        def fmt(minute_value: int) -> str:
            h = minute_value // 60
            mm = minute_value % 60
            return f"{h:02d}时{mm:02d}分"

        message = f"当前全站调用时间多集中在{fmt(start_minute)}-{fmt(end_minute)}之间"
        data = {
            "range": range_param,
            "range_label": range_label,
            "window_minutes": window_minutes,
            "start_time": fmt(start_minute),
            "end_time": fmt(end_minute),
            "sample_size": len(minutes_in_day)
        }
        return jsonify({'success': True, 'timestamp': datetime.now().isoformat(), 'message':"统计成功", 'data': {"active_time":data}}), 200

    except Exception as e:
        return jsonify({'success': False, 'timestamp': datetime.now().isoformat(), 'message': "统计失败", 'data': {"error":str(e)}}), 500

#工具类
def _extract_and_encrypt_api_key_from_text(data_text: str):
    """
    从类似 '您本次的API Key为:XXXX' 或 '您本次的API Key为XXXX' 的文本中提取明文 Key，并加密返回。
    若无法可靠解析，则直接加密整段文本。
    返回一个 dict，包含：
      - api_key_encrypted: 如果成功提取 Key，则为仅加密 Key；否则为空
      - encrypted_response: 当无法提取时，加密整段文本
      - note: 说明信息
    """
    marker = "API Key为"
    if marker in data_text:
        # 兼容两种格式：有冒号或无冒号
        try:
            tail = data_text.split(marker, 1)[1].lstrip(":").strip()
            if tail:
                return {
                    "api_key_encrypted": crypto.encrypt(tail),
                    "encrypted_response": None,
                    "note": "已抽取并加密API_Key"
                }
        except Exception:
            pass

    # 走到这里：要么未找到 marker，要么抽取失败；加密整段 data
    return {
        "api_key_encrypted": None,
        "encrypted_response": crypto.encrypt(data_text),
        "note": "未能抽取 Key，本次加密了完整响应文本"
    }

def _encrypt_api_key_output(data):
    """
    通用加密包装：
    - 若 data 是 dict：扫描包含 api_key 的字段并加密值
    - 若 data 是字符串：尝试从文案中抽取 Key，否则加密整段字符串
    - 其他类型：原样返回
    """
    # dict 类型：扫描 key 名
    if isinstance(data, dict):
        result = {}
        for k, v in data.items():
            if isinstance(k, str) and "api_key" in k.lower() and isinstance(v, str):
                # 仅加密 key 值，保留字段名，并附加一个标记
                result[k] = crypto.encrypt(v)
                result[f"{k}_encrypted"] = True
            else:
                result[k] = v
        return {
            "encrypted_response": result,
            "encryption_note": "API_Key字段已进行对称加密（AES-256-GCM）"
        }

    # 字符串类型：尝试抽取 Key
    if isinstance(data, str):
        parsed = _extract_and_encrypt_api_key_from_text(data)
        payload = {}
        if parsed["api_key_encrypted"]:
            payload["api_key_encrypted"] = parsed["api_key_encrypted"]
            payload["api_key_encrypted_only"] = True
        if parsed["encrypted_response"]:
            payload["encrypted_response"] = parsed["encrypted_response"]
        payload["encryption_note"] = f"{parsed['note']}（AES-256-GCM）"
        return payload

    # 其他类型：原样返回
    return {
        "encrypted_response": data,
        "encryption_note": "非敏感数据未加密"
    }

def get_video_task_by_id():
    """
    根据video_task_id查询任务状态和内容
    如果任务未过期，返回任务的所有存储内容
    如果任务已过期，更新状态并返回过期信息
    """
    try:
        # 查询任务记录
        video_task_id=request.form.get('video_task_id')
        if not video_task_id:
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "生成视频失败",
                'data': {'error': "请输入任务ID"}
            }), 404
        video_task = MidJourneyVideo.query.filter_by(video_task_id=video_task_id).first()
        
        if not video_task:
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "生成视频失败",
                'data': {'error': f"未找到任务ID: {video_task_id}"}
            }), 404
        
        # 检查任务是否过期
        if video_task.expires_at < datetime.now():
            # 更新任务状态为过期
            if video_task.task_status != 'expired':
                video_task.task_status = 'expired'
                db.session.commit()
            
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "生成视频失败",
                'data': {'error': f"任务ID: {video_task_id}已过期"}
            }), 404  # 资源已过期
        
        # 任务未过期，返回完整内容
        
        return jsonify({
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'message': "生成视频成功",
            'data': {'result': video_task.generation_content}
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "生成视频失败",
            'data': {'error': str(e)}
        }), 500