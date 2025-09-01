from api_use_data import Users, db, ApiKeys, Order, UserApiActivity, InviteRewards,UnifiedCallRecords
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

# 2. 生成PLG格式API密钥
def generate_plg_key(user_id):
    timestamp = int(datetime.now().timestamp())
    random_suffix = ''.join([str(random.randint(0, 9)) for _ in range(6)])
    return f"PLG-{user_id}-{timestamp}-{random_suffix}"

# 3. 生成中转平台token
def generate_token(user_id):
    timestamp = int(datetime.now().timestamp())
    random_suffix = ''.join([str(random.randint(0, 9)) for _ in range(6)])
    return f"TRN-{user_id}-{timestamp}-{random_suffix}"

# 4. 用户注册获取id
def get_user_id(email,password,username,phone_number,full_name):
    try:
        # 检查用户是否已存在
        existing_user = Users.query.filter_by(email=email).first()
        if existing_user:
            return jsonify({
                "success": False, 
                "message": "该邮箱已注册", 
                "data": {"user_unique_id": existing_user.user_unique_id}
            }), 409
        existing_user = Users.query.filter_by(phone_number=phone_number).first()
        if existing_user:
            return jsonify({
                "success": False, 
                "message": "该手机号已注册", 
                "data": {"user_unique_id": existing_user.user_unique_id}
            }), 409
        
        # 创建新用户
        new_user_id = generate_id("user")
        password_hash = generate_password_hash(password)  # 对密码进行哈希处理
        new_user = Users(
            user_unique_id=new_user_id, 
            email=email, 
            password_hash=password_hash, 
            nickname=username,
            phone_number=phone_number,
            real_name=full_name
        )
        db.session.add(new_user)
        db.session.commit()
        
        return jsonify({
            "success": True, 
            "message": "注册成功", 
            "data": {"user_unique_id": new_user_id}
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False, 
            "message": "注册失败", 
            "data": {"error": str(e)}
        }), 500

# 2. 用户登录函数
def user_login():
    try:
        data = request.form
        email = data.get("email")
        password = data.get("password")
        
        if not all([email, password]):
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "登录失败",
                'data': {'error': '请提供邮箱和密码'}
            }), 400

        # 通过邮箱查找用户
        user = Users.query.filter_by(email=email).first()
        if not user:
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "登录失败",
                'data': {'error': '用户账号不存在'}
            }), 404

        if not check_password_hash(user.password_hash, password):
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "登录失败",
                'data': {'error': '密码错误'}
            }), 401

        # 用用户唯一ID作为token绑定的主体，避免换绑邮箱造成歧义
        cache_key = f"user:{user.user_unique_id}"
        if redis_client.exists(cache_key):
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "获取token失败",
                'data': {'error': '当前用户账号已有一个有效token'}
            }), 409

        access_token = generate_token(user.user_unique_id)
        encrypted_token = crypto.encrypt(access_token)
        redis_client.setex(cache_key, timedelta(hours=72), encrypted_token)
        user.last_login_at = datetime.now()
        db.session.commit()  # 提交数据库更改
        return jsonify({
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'message': "登录成功",
            'data': {
                'token': encrypted_token,
                'expires_in': 72 * 3600
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "登录过程出现异常",
            'data': {'error': str(e)}
        }), 500

#校验登陆token与辅助方法
def _get_auth_token_from_request():
    auth = request.headers.get("Authorization")
    if not auth:
        return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "缺少登录token",
            'data': {'error': '请提供登录token'}
        }), 401
    return auth

#校验登陆token
def _verify_login_token(provided_token: str):
    if not provided_token:
        return False, "缺少登录token"
    user_id = _extract_user_id_from_token(provided_token)
    if not user_id:
        return False, "无法从token解析用户信息"
    cache_key = f"user:{user_id}"
    enc_token = redis_client.get(cache_key)
    if not enc_token:
        return False, "无效或已过期的登录token"
    if enc_token != provided_token:
        return False, "登录token不匹配"
    return True, user_id

#从token中解析user_id
def _extract_user_id_from_token(crypto_token: str):
    try:
        provided_token = crypto.decrypt(crypto_token)
        parts = provided_token.split("-")
        # 格式：TRN-{user_unique_id}-{timestamp}-{suffix}
        if len(parts) >= 4 and parts[0] == "TRN":
            return parts[1]
        return None
    except Exception:
        return None