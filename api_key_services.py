from api_use_data import Users, db, ApiKeys, Order, UserApiActivity, InviteRewards,CardInfo,UnifiedCallRecords,UnifiedCallRecords
from flask import request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from auth_service import _get_auth_token_from_request, _verify_login_token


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

# 独立的API Key发放接口（支持邮箱验证和邀请码）
def issue_api_key():
    """
    用户通过邮箱验证和邀请码创建API Key
    参数：
    - email: 用户邮箱（必填）
    - invite_code: 邀请码（可选）
    """
    try:
        data = request.form
        token = _get_auth_token_from_request()
        invite_code = data.get("invite_code")
        expires_in_days = int(data.get("expires_in_days"))  # 用户自定义有效期，默认30天
        # 验证必填参数

        ok, user_or_err = _verify_login_token(token)
        if not ok:
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "发放失败",
                'data': {'error': user_or_err}
            }), 401
        user_id = user_or_err

        user = Users.query.filter_by(user_unique_id=user_id).first()
        if not user:
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "发放失败",
                'data': {'error': '用户不存在'}
            }), 404

        existing_key_count = ApiKeys.query.filter_by(user_unique_id=user_id).count()

        # 默认值：一级令牌
        child_key_level = 1
        bound_parent_token = None
        is_first_binding = False
        bound_parent_api = None

        # 处理邀请码逻辑
        if invite_code:
            # 检查是否为首次绑定
            if existing_key_count > 0:
                return jsonify({
                    'success': False,
                    'timestamp': datetime.now().isoformat(),
                    'message': "发放失败",
                    'data': {'error': '仅首次创建API Key时可绑定邀请码'}
                }), 400

            # 解析邀请码
            inviter_user_id, inviter_api_num = _parse_invite_code(invite_code)
            if not inviter_user_id or not inviter_api_num:
                return jsonify({
                    'success': False,
                    'timestamp': datetime.now().isoformat(),
                    'message': "发放失败",
                    'data': {'error': '邀请码非法或解析失败'}
                }), 400

            # 验证邀请码是否存在于api_keys表中
            parent_api = ApiKeys.query.filter_by(user_unique_id=inviter_user_id, api_num=inviter_api_num).first()
            if not parent_api:
                return jsonify({
                    'success': False,
                    'timestamp': datetime.now().isoformat(),
                    'message': "发放失败",
                    'data': {'error': '邀请码失效，本次生成失败'}
                }), 400

            # 检查父级用户状态是否违规
            if parent_api.status != "usable":
                return jsonify({
                    'success': False,
                    'timestamp': datetime.now().isoformat(),
                    'message': "发放失败",
                    'data': {'error': '父级用户状态异常，无法绑定'}
                }), 400

            # 检查父级API Key是否过期
            if parent_api.expires_at and parent_api.expires_at < datetime.now():
                return jsonify({
                    'success': False,
                    'timestamp': datetime.now().isoformat(),
                    'message': "发放失败",
                    'data': {'error': '父级API Key已过期，无法绑定'}
                }), 400

            # 构造父链，生成二级令牌
            bound_parent_api = parent_api
            try:
                p_raw = parent_api.parent_token_encrypted
                p_chain = []
                if p_raw:
                    try:
                        obj = json.loads(p_raw)
                        if isinstance(obj, list):
                            p_chain = obj
                        elif isinstance(obj, str) and obj:
                            p_chain = [obj]
                    except Exception:
                        if isinstance(p_raw, str) and p_raw:
                            p_chain = [p_raw]
                # 将父级API Key加入链中，包含父级用户ID信息
                child_chain = p_chain + [parent_api.api_key_encrypted]
                bound_parent_token = json.dumps(child_chain, ensure_ascii=False)
            except Exception:
                bound_parent_token = json.dumps([parent_api.api_key_encrypted], ensure_ascii=False)

            # 生成二级令牌（父级等级+1，最大3级）
            child_key_level = min((parent_api.key_level or 1) + 1, 3)
            is_first_binding = True

        # 生成并保存API Key（最多重试3次避免唯一冲突）
        for _ in range(3):
            plain_api_key = generate_plg_key(user_id)
            encrypted_api_key = crypto.encrypt(plain_api_key)

            rec = ApiKeys(
                api_num=generate_id("API"),
                user_unique_id=user_id,
                api_key_encrypted=encrypted_api_key,
                key_level=child_key_level,
                created_at=datetime.now(),
                status="usable",
                expires_at=datetime.now() + timedelta(days=expires_in_days),
                parent_token_encrypted=bound_parent_token
            )

            try:
                db.session.add(rec)
                db.session.commit()

                # 绑定成功后为父级用户和子级用户进行奖励发放
                if is_first_binding and bound_parent_api:
                    _process_invite_rewards(user_id, encrypted_api_key, bound_parent_token, rec)

                return jsonify({
                    'success': True,
                    'timestamp': datetime.now().isoformat(),
                    'message': "API Key发放成功",
                    'data': {
                        'api_key_encrypted': encrypted_api_key,
                        'key_level': child_key_level,
                        'expires_at': rec.expires_at.isoformat()
                    }
                }), 200
            except IntegrityError:
                db.session.rollback()
                continue
            except Exception as e:
                db.session.rollback()
                return jsonify({
                    'success': False,
                    'timestamp': datetime.now().isoformat(),
                    'message': "发放失败",
                    'data': {'error': str(e)}
                }), 500

        return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "发放失败",
            'data': {'error': '生成唯一密钥失败，请重试'}
        }), 500
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "发放失败",
            'data': {'error': str(e)}
        }), 500


def issue_api_key_prepaid():
    """充值接口 - 仅处理余额充值，不涉及邀请码"""
    try:
        data = request.form
        token = _get_auth_token_from_request()
        card_number = data.get("card_number")
        card_password = data.get("card_password")
        if not all([card_number, card_password]):
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "参数不完整",
                'data': {'missing_field': 'card_number或card_password'}
            }), 400

        ok, user_or_err = _verify_login_token(token)
        if not ok:
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "充值失败",
                'data': {'error': user_or_err}
            }), 401
            
        user_id = user_or_err
        user = Users.query.filter_by(user_unique_id=user_id).first()
        if not user:
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "充值失败",
                'data': {'error': '用户不存在'}
            }), 404

        # 验证卡号和卡密
        card = CardInfo.query.filter_by(
            card_number=card_number,
            card_password=card_password).first()
        
        if not card:
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "充值失败",
                'data': {'error': '卡号或密码错误'}
            }), 400
        if card.status!="unsold":
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "充值失败",
                'data': {'error': '卡号已被使用'}
            }), 400

        # 更新卡片状态
        card.status = 'sold'
        card.sold_at = datetime.now()
        card.sold_to = user_id
        
        # 根据卡号对应的积分数为用户增加积分
        points_to_add = card.points  # 使用卡号对应的积分数，默认30积分
        if user.amount is None:
            user.amount = Decimal('0.00')
        user.amount += Decimal(str(points_to_add))
        
        # 更新用户交易统计
        user.transaction_count = (user.transaction_count or 0) + 1
        if user.total_amount is None:
            user.total_amount = Decimal('0.00')
        user.total_amount += Decimal(str(points_to_add))
        
        # 检查用户是否有绑定的上级用户，并处理前三次充值奖励
        try:
            # 获取用户的充值次数（通过UserApiActivity表中的Recharge记录）
            recharge_count = UserApiActivity.query.filter_by(
                user_unique_id=user_id,
                record_type='Recharge'
            ).count()
            
            # 如果是前三次充值，且用户有绑定上级
            if recharge_count < 4:
                # 查找用户是否有绑定上级的API Key
                bound_api = ApiKeys.query.filter(
                    ApiKeys.user_unique_id == user_id,
                    ApiKeys.parent_token_encrypted.isnot(None)
                ).first()
                
                if bound_api and bound_api.parent_token_encrypted:
                    # 解析父级链
                    parent_tokens = []
                    try:
                        obj = json.loads(bound_api.parent_token_encrypted)
                        if isinstance(obj, list):
                            parent_tokens = obj
                        elif isinstance(obj, str) and obj:
                            parent_tokens = [obj]
                    except Exception:
                        if isinstance(bound_api.parent_token_encrypted, str) and bound_api.parent_token_encrypted:
                            parent_tokens = [bound_api.parent_token_encrypted]
                    
                    # 为所有父级用户增加3次奖励调用次数
                    REWARD_TIMES_RECHARGE = 3
                    REWARD_DAYS = 30
                    now_dt = datetime.now()
                    
                    for parent_token in parent_tokens:
                        parent_api = ApiKeys.query.filter_by(api_key_encrypted=parent_token).first()
                        if not parent_api:
                            continue
                        
                        # 检查父级API是否过期
                        parent_exp_dt = parent_api.expires_at
                        if isinstance(parent_exp_dt, str):
                            try:
                                parent_exp_dt = datetime.fromisoformat(parent_exp_dt)
                            except:
                                parent_exp_dt = None
                        
                        parent_deadline = now_dt + timedelta(days=REWARD_DAYS)
                        parent_reward_exp = min(parent_deadline, parent_exp_dt) if parent_exp_dt else parent_deadline
                        
                        if parent_reward_exp > now_dt:
                            # 增加父级用户的奖励次数
                            parent_api.reward_quota = (parent_api.reward_quota or 0) + REWARD_TIMES_RECHARGE
                            if not parent_api.reward_expires_at or parent_reward_exp > parent_api.reward_expires_at:
                                parent_api.reward_expires_at = parent_reward_exp
                            
                            # 记录奖励到InviteRewards表
                            reward_record = InviteRewards(
                                reward_number=generate_id("RW"),
                                reward_user_id=parent_api.user_unique_id,
                                reward_api_key_encrypted=parent_api.api_key_encrypted,
                                reward_quota=REWARD_TIMES_RECHARGE,
                                reward_created_at=now_dt,
                                reward_expires_at=parent_reward_exp,
                                reward_reason="下级用户充值奖励",
                                invited_user_id=user_id,
                                invited_api_key_encrypted=bound_api.api_key_encrypted,
                                status="active"
                            )
                            db.session.add(reward_record)
        except Exception as e:
            print(f"充值奖励处理失败，但不影响主流程：{str(e)}")
            # 奖励处理失败不影响充值主流程
            pass
        
        # 记录充值活动到UserApiActivity表
        try:
            recharge_record = UserApiActivity(
                call_id=generate_id("RC"),
                user_unique_id=user_id,
                last_api_call_time=None,
                plug=None,
                model=None,
                pay_price=float(points_to_add),
                cost=0,
                record_type='Recharge'
            )
            db.session.add(recharge_record)
        except Exception as e:
            print(f"充值记录失败，但不影响主流程：{str(e)}")
            pass
        
        # 提交所有更改
        db.session.commit()
        
        return jsonify({
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'message': "充值成功",
            'data': {
                'amount_added': points_to_add,
                'current_balance': float(user.amount)
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "充值失败",
            'data': {'error': str(e)}
        }), 500

#扣减奖励额度
def _process_invite_rewards(user_id, encrypted_api_key, bound_parent_token, rec):
    """
    处理邀请奖励逻辑
    """
    try:
        REWARD_TIMES_INITIAL = 10
        REWARD_DAYS = 30
        now_dt = datetime.now()
        upstream_tokens = []
        
        try:
            obj = json.loads(bound_parent_token) if bound_parent_token else []
            if isinstance(obj, list):
                upstream_tokens = obj
            elif isinstance(obj, str) and obj:
                upstream_tokens = [obj]
        except Exception:
            if isinstance(bound_parent_token, str) and bound_parent_token:
                upstream_tokens = [bound_parent_token]

        def _to_dt(v):
            if isinstance(v, datetime):
                return v
            if isinstance(v, (int, float)):
                return datetime.fromtimestamp(v)
            if isinstance(v, str):
                try:
                    return datetime.fromisoformat(v)
                except Exception:
                    return None
            return None

        for u_token in upstream_tokens:
            up_api = ApiKeys.query.filter_by(api_key_encrypted=u_token).first()
            if not up_api:
                continue
            up_exp_dt = _to_dt(up_api.expires_at)
            up_deadline = now_dt + timedelta(days=REWARD_DAYS)
            up_reward_exp = min(up_deadline, up_exp_dt) if up_exp_dt else up_deadline
            
            if up_reward_exp <= now_dt:
                rw_invalid = InviteRewards(
                    reward_number=generate_id("RW"),
                    reward_user_id=up_api.user_unique_id,
                    reward_api_key_encrypted=up_api.api_key_encrypted,
                    reward_quota=0,
                    reward_created_at=now_dt,
                    reward_expires_at=up_reward_exp,
                    reward_reason="邀请新人",
                    invited_user_id=user_id,
                    invited_api_key_encrypted=encrypted_api_key,
                    status="invalid"
                )
                db.session.add(rw_invalid)
            else:
                up_api.reward_quota = (up_api.reward_quota or 0) + REWARD_TIMES_INITIAL
                if not up_api.reward_expires_at or up_reward_exp > up_api.reward_expires_at:
                    up_api.reward_expires_at = up_reward_exp
                rw_up = InviteRewards(
                    reward_number=generate_id("RW"),
                    reward_user_id=up_api.user_unique_id,
                    reward_api_key_encrypted=up_api.api_key_encrypted,
                    reward_quota=REWARD_TIMES_INITIAL,
                    reward_created_at=now_dt,
                    reward_expires_at=up_reward_exp,
                    invited_user_id=user_id,
                    reward_reason="邀请新人",
                    invited_api_key_encrypted=encrypted_api_key,
                    status="active"
                )
                db.session.add(rw_up)

        # 子级奖励
        child_exp_dt = _to_dt(rec.expires_at)
        child_deadline = now_dt + timedelta(days=REWARD_DAYS)
        child_reward_exp = min(child_deadline, child_exp_dt) if child_exp_dt else child_deadline

        if child_reward_exp <= now_dt:
            rw_child_invalid = InviteRewards(
                reward_number=generate_id("RW"),
                reward_user_id=user_id,
                reward_api_key_encrypted=encrypted_api_key,
                reward_quota=0,
                reward_created_at=now_dt,
                reward_expires_at=child_reward_exp,
                invited_user_id=user_id,
                reward_reason="邀请新人",
                invited_api_key_encrypted=encrypted_api_key,
                status="invalid"
            )
            db.session.add(rw_child_invalid)
        else:
            rec.reward_quota = (rec.reward_quota or 0) + REWARD_TIMES_INITIAL
            if not rec.reward_expires_at or child_reward_exp > rec.reward_expires_at:
                rec.reward_expires_at = child_reward_exp
            rw_child = InviteRewards(
                reward_number=generate_id("RW"),
                reward_user_id=user_id,
                reward_api_key_encrypted=encrypted_api_key,
                reward_quota=REWARD_TIMES_INITIAL,
                reward_created_at=now_dt,
                reward_expires_at=child_reward_exp,
                invited_user_id=user_id,
                reward_reason="邀请新人",
                invited_api_key_encrypted=encrypted_api_key,
                status="active"
            )
            db.session.add(rw_child)

        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"invite reward error: {e}")
        raise e

def consume_reward_quota(key_record):
    if not (key_record.reward_quota is not None and key_record.reward_quota > 0):
        return False
    key_record.reward_quota -= 1
    return True

# 扣减普通预付费额度
def consume_prepaid_quota(key_record,price):
    key_record.amount=Decimal(str(key_record.amount))
    price=Decimal(str(price))
    if not (key_record.amount is not None and key_record.amount-price > 0):
        return False
    key_record.amount -= price
    return True

#邀请码
# 独立的充值接口
def recharge_with_card():
    """
    通过卡号和密码验证进行充值
    参数：
    - card_number: 卡号
    - card_password: 卡密
    """
    try:
        data = request.form
        token = _get_auth_token_from_request()
        card_number = data.get("card_number")
        card_password = data.get("card_password")
        
        # 验证必填参数
        if not all([card_number, card_password]):
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "充值失败",
                'data': {'error': '卡号和卡密不能为空'}
            }), 400

        ok, user_or_err = _verify_login_token(token)
        if not ok:
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "充值失败",
                'data': {'error': user_or_err}
            }), 401
        user_id = user_or_err

        user = Users.query.filter_by(user_unique_id=user_id).first()
        if not user:
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "充值失败",
                'data': {'error': '用户不存在'}
            }), 404

        # 验证卡号和卡密是否与card_info表中存储的内容一致
        from api_use_data import CardInfo
        card = CardInfo.query.filter_by(card_number=card_number, card_password=card_password).first()
        if not card:
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "充值失败",
                'data': {'error': '卡号或卡密错误'}
            }), 400

        # 检查卡片是否已被使用
        if card.sold_at:
            return jsonify({
                'success': False,
                'timestamp': datetime.now().isoformat(),
                'message': "充值失败",
                'data': {'error': '该充值卡已被使用'}
            }), 400

        # 更新card_info表：设置绑定时间和用户ID
        card.sold_at = datetime.now()
        card.sold_to = user_id
        if hasattr(card, 'status'):
            card.status = "used"

        # 在user表中为绑定用户发放30个积分
        recharge_amount = Decimal('30.00')
        if user.amount is None:
            user.amount = Decimal('0.00')
        user.amount += recharge_amount
        user.transaction_count = (user.transaction_count or 0) + 1
        
        # 记录充值活动到user_api_activity表
        recharge_record = UserApiActivity(
            call_id=generate_id("RC"),
            user_unique_id=user_id,
            last_api_call_time=None,
            plug=None,
            model=None,
            pay_price=float(recharge_amount),
            cost=0,
            record_type='Recharge'
        )
        
        db.session.add(recharge_record)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'message': "充值成功",
            'data': {
                'amount_added': '30.00',
                'current_balance': str(user.amount),
                'card_number': card_number
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "充值失败",
            'data': {'error': str(e)}
        }), 500

def generate_invite_code():
    try:
        data = request.form
        token = _get_auth_token_from_request()
        api_num = data.get("api_num") 

        if not api_num:
            return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "参数不完整",
            'data': {'missing_field': 'api_num'}
        }), 400

        ok, user_or_err = _verify_login_token(token)
        if not ok:
            return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "生成失败",
            'data': {'error': user_or_err}
        }), 401
        user_id = user_or_err

        user = Users.query.filter_by(user_unique_id=user_id).first()
        if not user:
            return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "生成失败",
            'data': {'error': '用户不存在'}
        }), 404

        existed = ApiKeys.query.filter(
            ApiKeys.api_num == api_num,
            ApiKeys.invite_code_encrypted.isnot(None),
            ApiKeys.invite_code_encrypted != ''
        ).first()
        if existed:
            return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "生成失败",
            'data': {'error': '该api已生成邀请码'}
        }), 400

        # 校验 api_num 确为该用户所有
        target_key = ApiKeys.query.filter_by(user_unique_id=user_id, api_num=api_num).first()
        if not target_key:
            return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "生成失败",
            'data': {'error': '未找到该用户的指定API（api_num）'}
        }), 400

        # 明文邀请码：INV-{user_id}-{api_num}-{timestamp}-{random6}
        timestamp = int(datetime.now().timestamp())
        random_suffix = ''.join([str(random.randint(0, 9)) for _ in range(6)])
        plain_invite_code = f"INV-{user_id}-{api_num}-{timestamp}-{random_suffix}"

        encrypted_invite_code = crypto.encrypt(plain_invite_code)
        target_key.invite_code_encrypted = encrypted_invite_code

        db.session.commit()
        return jsonify({
        'success': True,
        'timestamp': datetime.now().isoformat(),
        'message': "邀请码生成成功",
        'data': {'invite_code_encrypted': encrypted_invite_code}
    }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({
        'success': False,
        'timestamp': datetime.now().isoformat(),
        'message': "生成失败",
        'data': {'error': str(e)}
    }), 500

#获取用户绑定的父链token
def _get_user_bound_parent_tokens(user_unique_id: str):
    """
    返回该用户历史上最近一次"已绑定"的父链 token 列表（如 [L1_token, L2_token]），若未绑定则返回空列表。
    """
    try:
        bound_key = ApiKeys.query \
            .filter(ApiKeys.user_unique_id == user_unique_id, ApiKeys.parent_token_encrypted.isnot(None)) \
            .order_by(ApiKeys.created_at.desc()).first()
        if not bound_key or not bound_key.parent_token_encrypted:
            return []

        arr = json.loads(bound_key.parent_token_encrypted)
        if isinstance(arr, str):
            return [arr]
        if isinstance(arr, list):
            return [t for t in arr if t]
        return []
    except Exception:
        return []

#解析邀请码
def _parse_invite_code(encrypted_invite_code: str):
    try:
        plain = crypto.decrypt(encrypted_invite_code)
        parts = str(plain).split('-')
        if len(parts) < 5 or parts[0] != 'INV':
            return None, None
        inviter_user_id = parts[1]
        inviter_api_num = parts[2]
        return inviter_user_id, inviter_api_num
    except Exception:
        return None, None

def check_api_key(api_key: str):
    try:
        api_key = ApiKeys.query.filter_by(api_key_encrypted=api_key).first()
        if not api_key:
            return False
        if api_key.status!="usable":
            return False
        return True
    except Exception:
        return False