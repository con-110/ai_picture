from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.dialects.mysql import TINYINT
from crypto_utils import CryptoUtils
import json

db = SQLAlchemy()

# 加密api令牌函数
def encrypt_api_key(raw_key: str) -> str:
    """将明文 API Key 转换为加密格式"""
    crypto = CryptoUtils()
    return crypto.encrypt(raw_key)

class Return:
    def __init__(self,success: bool,message: str,data: Optional[Dict[str, Any]] = None):
        self.success = success
        self.timestamp = datetime.now().isoformat()
        self.message = message
        self.data = data
    def to_dict(self) -> Dict[str, Any]:
        return {"success": self.success,"timestamp": self.timestamp,"message": self.message,"data": self.data or None}
    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
    @classmethod
    def success(cls,message: str = "操作成功",data: Optional[Dict[str, Any]] = None):
        return cls(success=True,message=message,data=data)
    @classmethod
    def error(cls,message: str = "操作失败",data: Optional[Dict[str, Any]] = None):
        return cls(success=False,message=message,data=data)


class Users(db.Model):
    """
    用户个人信息表
    """
    __tablename__ = "users"

    user_unique_id = db.Column(db.String(100), primary_key=True, comment="用户唯一id（主键）")
    nickname = db.Column(db.String(50), nullable=False, comment="用户昵称")
    email = db.Column(db.String(100), unique=True, nullable=False, comment="邮箱")
    password_hash = db.Column(db.String(255), nullable=False, comment="密码哈希")
    phone_number = db.Column(db.String(20), comment="手机号")
    real_name = db.Column(db.String(100), comment="真名")
    registered_at = db.Column(db.DateTime, server_default=db.func.now(), comment="注册时间")
    last_login_at = db.Column(db.DateTime, comment="最后登录时间")
    transaction_count = db.Column(db.Integer, default=0, comment="总消费次数")
    total_amount = db.Column(db.Numeric(12, 2), default=0, comment="总交易金额")
    user_status = db.Column(
        db.Enum('active', 'deactivating', 'banned', name='user_status_enum'),
        nullable=False,
        default='active',
        server_default='active',
        comment="用户状态（active=正常, deactivating=注销中, banned=被封禁）"
    )
    total_use_num = db.Column(db.Integer, default=0, comment="调用次数")
    amount = db.Column(db.Numeric(12, 2), default=0, comment="用户当前余额")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_unique_id": self.user_unique_id,
            "nickname": self.nickname,
            "email": self.email,
            "phone_number": self.phone_number,
            "real_name": self.real_name,
            "registered_at": self.registered_at.strftime("%Y-%m-%d %H:%M:%S") if self.registered_at else None,
            "last_login_at": self.last_login_at.strftime("%Y-%m-%d %H:%M:%S") if self.last_login_at else None,
            "transaction_count": self.transaction_count,
            "total_amount": float(self.total_amount) if self.total_amount is not None else None,
            "user_status": self.user_status,
            "total_use_num": self.total_use_num,
            "amount": float(self.amount) if self.amount is not None else None,

        }

class Order(db.Model):
    """
    用户订单表
    """
    __tablename__ = "order"

    prepaid_order_id = db.Column(db.String(50), primary_key=True, comment="先付方式的订单号")
    user_unique_id = db.Column(
        db.String(60),
        db.ForeignKey("users.user_unique_id", ondelete="CASCADE"),
        nullable=False,
        comment="用户唯一id"
    )
    api_key_encrypted = db.Column(db.String(252), nullable=False, index=True, comment="apikey令牌加密后版本")
    key_level = db.Column(db.Integer, nullable=False, comment="api令牌级别")
    created_at = db.Column(db.DateTime, server_default=db.func.now(), comment="订单创建时间")
    user_payment_account = db.Column(db.String(60), nullable=True, comment="用户支付账号")
    coupon_discount = db.Column(db.Numeric(10, 2), comment="优惠券折扣")
    pay_price = db.Column(db.Numeric(18, 2), comment="支付金额")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "prepaid_order_id": self.prepaid_order_id,
            "user_unique_id": self.user_unique_id,
            "api_key_encrypted": self.api_key_encrypted,
            "key_level": self.key_level,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "user_payment_account": self.user_payment_account,
            "coupon_discount": float(self.coupon_discount) if self.coupon_discount is not None else None,
            "pay_price": float(self.pay_price) if self.pay_price is not None else None
        }

class ApiKeys(db.Model):
    """
    加密版 api 密钥存储表
    """
    __tablename__ = "api_keys"

    api_num = db.Column(db.String(60), primary_key=True, comment="主键")
    user_unique_id = db.Column(
        db.String(70),
        db.ForeignKey("users.user_unique_id", ondelete="CASCADE"),
        nullable=False,
        comment="用户唯一id"
    )
    api_key_encrypted = db.Column(db.String(252), nullable=False, unique=True, index=True, comment="apikey令牌加密后版本（唯一）")
    key_level = db.Column(db.Integer, nullable=False, comment="api令牌级别")
    created_at = db.Column(db.DateTime, server_default=db.func.now(), comment="令牌创建时间")
    expires_at = db.Column(db.DateTime, nullable=True, comment="令牌到期时间")
    last_used_at = db.Column(db.DateTime, nullable=True, comment="最后一次调用时间")
    parent_token_encrypted = db.Column(db.String(512), nullable=True, comment="上一级父令牌（加密）")
    status = db.Column(
        db.Enum('usable', 'exhausted', 'expired', 'revoked', name="api_key_status_enum"),
        nullable=False,
        default="usable",
        comment="令牌状态（可用、用完、过期、撤销）",
    )
    reward_quota = db.Column(db.Integer, nullable=True, comment="奖励免费调用次数")
    reward_expires_at = db.Column(db.DateTime, nullable=True, comment="奖励到期时间")
    invite_code_encrypted = db.Column(db.String(200), nullable=True, comment="邀请码（加密）")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "api_num": self.api_num,
            "user_unique_id": self.user_unique_id,
            "api_key_encrypted": self.api_key_encrypted,
            "key_level": self.key_level,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "expires_at": self.expires_at.strftime("%Y-%m-%d %H:%M:%S") if self.expires_at else None,
            "last_used_at": self.last_used_at.strftime("%Y-%m-%d %H:%M:%S") if self.last_used_at else None,
            "parent_token_encrypted": self.parent_token_encrypted,
            "status": self.status,
            "reward_quota": self.reward_quota,
            "reward_expires_at": self.reward_expires_at.strftime("%Y-%m-%d %H:%M:%S") if self.reward_expires_at else None,
            "invite_code_encrypted": self.invite_code_encrypted
        }

class UserApiActivity(db.Model):
    """
    用户API活跃度（每次成功调用一条记录）
    """
    __tablename__ = "user_api_activity"

    call_id = db.Column(db.String(100), primary_key=True, comment="主键")
    user_unique_id = db.Column(
        db.String(100),
        db.ForeignKey("users.user_unique_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="用户唯一id（外键到 users.user_unique_id）"
    )
    last_api_call_time = db.Column(db.DateTime, comment="最后一次API调用时间")
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False, comment="创建时间")
    updated_at = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now(), nullable=False, comment="最后更新时间")
    plug = db.Column(db.String(20), comment="插件名称")
    model = db.Column(db.String(20), comment="模型名称")
    pay_price = db.Column(db.Numeric(10, 2), comment="支付金额")
    cost = db.Column(db.Numeric(10, 2), comment="调用成本")
    record_type = db.Column(
        db.Enum('API_Call', 'Recharge', 'Tuzi_Charged', name='record_type_enum'),
        nullable=False,
        comment="记录类型（API Call=API调用, Recharge=用户充值）"
    )
    platform = db.Column(db.String(10), comment="调用平台（tuzi/kie）")
    task_id = db.Column(db.String(100), comment="任务id")
    status = db.Column(
        db.Enum('success', 'failed', name="api_call_status_enum"),
        nullable=False,
        default="success",
        comment="调用状态（成功、失败）",
    )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "call_id": self.call_id,
            "user_unique_id": self.user_unique_id,
            "last_api_call_time": self.last_api_call_time.strftime("%Y-%m-%d %H:%M:%S") if self.last_api_call_time else None,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M:%S") if self.updated_at else None,
            "plug": self.plug,
            "model": self.model,
            "pay_price": float(self.pay_price) if self.pay_price is not None else None,
            "cost": float(self.cost) if self.cost is not None else None,
            "record_type": self.record_type,
            "platform": self.platform,
            "task_id": self.task_id,
            "status": self.status
        }

# 重复的导入和db定义已移除

class CardInfo(db.Model):
    """
    卡密信息管理表
    """
    __tablename__ = "card_info"

    # 主键：卡号
    card_number = db.Column(db.String(50), primary_key=True, nullable=False, comment='卡号')
    # 基本卡信息
    card_password = db.Column(db.String(100), nullable=False, comment='卡密')
    category = db.Column(db.String(30), nullable=False, comment='分类')
    product_name = db.Column(db.String(100), nullable=False, comment='商品名称')
    
    # 状态管理
    status = db.Column(
        db.Enum('unsold', 'sold', name='card_status_enum'),
        nullable=False,
        default='unsold',
        comment='状态（unsold=未售出, sold=已售出）'
    )
    is_priority = db.Column(db.Boolean, nullable=False, default=False, comment='是否优先售出')
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now, comment='创建时间')
    sold_at = db.Column(db.DateTime, nullable=True, comment='售出时间')
    sold_to = db.Column(db.String(100), nullable=True, comment='售出对象')
    points = db.Column(db.Integer, nullable=False, default=0, comment='积分')
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "card_number": self.card_number,
            "card_password": self.card_password,
            "category": self.category,
            "product_name": self.product_name,
            "status": self.status,
            "is_priority": self.is_priority,
            "Points": self.points,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "sold_at": self.sold_at.strftime("%Y-%m-%d %H:%M:%S") if self.sold_at else None,
            "sold_to": self.sold_to
        }

class UserApiUseStation(db.Model):
    """
    用户API调用记录表
    """
    __tablename__ = "user_api_use_station"
    call_id = db.Column(db.String(100), primary_key=True, comment="调用单号")
    user_unique_id = db.Column(
        db.String(100),
        db.ForeignKey("users.user_unique_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="用户唯一id（外键到 users.user_unique_id）"
    )
    created_at = db.Column(
        db.DateTime, 
        server_default=db.func.now(), 
        nullable=False, 
        comment="创建时间"
    )
    plug = db.Column(db.String(20), comment="调用的插件名")
    model = db.Column(db.String(25), comment="调用的插件模型名称")
    platform = db.Column(db.String(30), comment="调用平台")
    task_id = db.Column(db.String(255), comment="生成的任务id")
    status = db.Column(db.String(255), comment="本次调用状态")
    first_data = db.Column(db.Text, comment="调用模型返回内容")
    second_data = db.Column(db.Text, comment="查询结果返回内容")
    
    def to_dict(self) -> Dict[str, Any]:
        """
        将模型转换为字典格式
        """
        return {
            "call_id": self.call_id,
            "user_unique_id": self.user_unique_id,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "plug": self.plug,
            "model": self.model,
            "platform": self.platform,
            "task_id": self.task_id,
            "status": self.status,
            "first_data": self.first_data,
            "second_data": self.second_data
        }
  
class InviteRewards(db.Model):
    """
    邀请奖励记录表
    """
    __tablename__ = "invite_rewards"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment="主键")
    
    # 奖励基本信息
    reward_number = db.Column(db.String(100), nullable=False, unique=True, index=True, comment="奖励单号（唯一）")
    reward_user_id = db.Column(
        db.String(100),
        db.ForeignKey("users.user_unique_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="获得奖励的用户唯一id",
    )
    reward_api_key_encrypted = db.Column(
        db.String(512),
        db.ForeignKey("api_keys.api_key_encrypted", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="获得奖励的API Key（加密）",
    )
    
    # 奖励内容
    reward_quota = db.Column(db.Integer, nullable=False, comment="奖励的调用次数")
    reward_created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False, comment="奖励创建时间")
    reward_expires_at = db.Column(db.DateTime, nullable=False, comment="奖励到期时间")
    
    # 被邀请用户信息
    invited_user_id = db.Column(
        db.String(100),
        db.ForeignKey("users.user_unique_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="被邀请的用户唯一id",
    )
    invited_api_key_encrypted = db.Column(
        db.String(512),
        db.ForeignKey("api_keys.api_key_encrypted", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="被邀请用户生成的API Key（加密）",
    )
    
    # 奖励状态
    status = db.Column(
        db.Enum('active', 'expired', 'exhausted', name="reward_status_enum"),
        nullable=False,
        default="active",
        comment="奖励状态（active=有效, expired=过期, exhausted=用完）",
    )
    invite_code_encrypted = db.Column(db.Text, nullable=True, comment='邀请码（加密）。可存储JSON数组，支持多枚邀请码')
    reward_reason = db.Column(db.String(20), nullable=True, comment="奖励原因")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "reward_number": self.reward_number,
            "reward_user_id": self.reward_user_id,
            "reward_api_key_encrypted": self.reward_api_key_encrypted,
            "reward_quota": self.reward_quota,
            "reward_created_at": self.reward_created_at.strftime("%Y-%m-%d %H:%M:%S") if self.reward_created_at else None,
            "reward_expires_at": self.reward_expires_at.strftime("%Y-%m-%d %H:%M:%S") if self.reward_expires_at else None,
            "invited_user_id": self.invited_user_id,
            "invited_api_key_encrypted": self.invited_api_key_encrypted,
            "status": self.status,
            "invite_code_encrypted": self.invite_code_encrypted,
            "reward_reason": self.reward_reason
        }

class UnifiedCallRecords(db.Model):
    """
    统一的插件调用记录表，替代各个独立的插件订阅表
    """
    __tablename__ = "unified_call_records"

    call_id = db.Column(db.String(100), primary_key=True, unique=True, index=True, nullable=False, comment="调用id号")
    user_unique_id = db.Column(
        db.String(100),
        db.ForeignKey("users.user_unique_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="使用者唯一id",
    )
    api_key_encrypted = db.Column(
        db.String(512),
        db.ForeignKey("api_keys.api_key_encrypted", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="apikey加密后版本",
    )
    plug_name = db.Column(db.String(50), nullable=False, index=True, comment="插件名称")
    model_name = db.Column(db.String(50), comment="模型名称")
    call_status = db.Column(
        db.Enum('success', 'failed', 'processing', name='call_status_enum'),
        nullable=False,
        default='processing',
        comment="调用状态（success=成功, failed=失败, processing=处理中）"
    )
    call_result = db.Column(db.Text, comment="本次调用情况")
    fail_reason = db.Column(db.String(300), comment="失败原因")
    call_time = db.Column(db.DateTime, nullable=False, server_default=db.func.now(), comment="调用时间")
    order_time = db.Column(db.DateTime, comment="订单创建时间")
    picture = db.Column(db.String(500), comment="图像URL路径")
    question = db.Column(db.Text, comment="问题文本内容")
    result = db.Column(db.Text, comment="调用结果")
    task_id = db.Column(db.String(100), nullable=True, index=True, comment="生成的任务ID")
    pay_price = db.Column(db.Numeric(10, 2), comment="支付金额")
    cost_price = db.Column(db.Numeric(10, 2), comment="成本价格")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "call_id": self.call_id,
            "user_unique_id": self.user_unique_id,
            "api_key_encrypted": self.api_key_encrypted,
            "plug_name": self.plug_name,
            "model_name": self.model_name,
            "call_status": self.call_status,
            "call_result": self.call_result,
            "fail_reason": self.fail_reason,
            "call_time": self.call_time.strftime("%Y-%m-%d %H:%M:%S") if self.call_time else None,
            "order_time": self.order_time.strftime("%Y-%m-%d %H:%M:%S") if self.order_time else None,
            "picture": self.picture,
            "question": self.question,
            "result": self.result,
            "task_id": self.task_id,
            "pay_price": float(self.pay_price) if self.pay_price is not None else None,
            "cost_price": float(self.cost_price) if self.cost_price is not None else None
        }
