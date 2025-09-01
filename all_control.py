import os
import json
from datetime import datetime, timedelta
from decimal import Decimal
from flask import Flask, request, jsonify
from crypto_utils import CryptoUtils
from api_use_data import db, Return, UnifiedCallRecords, UserApiActivity, UserApiUseStation
from model_center import (
    Mid_journey_image_result, Mid_journey_video_result, veo3_result,
    get_flux_result, get_flux_kontext_kie_result, flux_kontext_pro_kie,
    check_tuzi, veo3_tuzi_zi, check_kie,
    get_banana_task,get_qwen_task
)
from api_key_services import check_api_key
from ai_model_services import user_api_key, send_balance_alert


# 导入服务层函数
from auth_service import (
    get_user_id,
    user_login,
    _get_auth_token_from_request,
    _verify_login_token
)
from api_key_services import (
    issue_api_key_prepaid,
    issue_api_key,
    recharge_with_card,
    generate_invite_code
)
from utility_services import (
    get_global_active_time_window
)

app = Flask(__name__)

# 数据库配置（可改为环境变量）
password = "3210813646Tt"
app.config["SQLALCHEMY_DATABASE_URI"] = f"mysql://root:{password}@localhost/api"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

# 初始化加密工具
crypto = CryptoUtils()
user_type = os.getenv('user_type', '')


# 1. 用户注册获取ID
@app.route("/register", methods=["POST"])
def register():
    try:
        email=request.form.get('email')
        password=request.form.get('password')
        username=request.form.get('user_name')
        phone_number=request.form.get('phone_number')
        full_name=request.form.get('full_name')
        
        if not all([email, password, username, phone_number, full_name]):
            return Return.error("缺少必要参数", data={"message": "缺少必要参数"}).to_json(), 400

        return get_user_id(email, password, username, phone_number, full_name)
        
    except Exception as e:
        return Return.error("注册请求处理异常", data={"message": "注册请求处理异常", "error": str(e)}).to_json(), 500

# 2. 用户登录获取token
@app.route("/login_our", methods=["POST"])
def login():
    type=request.headers.get('Origin')
    print(type)
    try:
        if crypto.decrypt(type)!=os.getenv("Staff_type"):
            print(crypto.decrypt(type))
            return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    except:
        return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    res = user_login()
    if isinstance(res, tuple):
        resp, code = res
        # 直接从返回的元组中获取数据
        if hasattr(resp, 'get_json'):  # 如果是Response对象
            body = resp.get_json()
        else:  # 如果是字典
            body = resp
        if body.get("success"):
            payload = body.get("data", {})
        else:
            payload = body.get("data", {})
            
        return Return(
            success=body.get("success"),
            message=body.get("message"),
            data=payload
        ).to_json(), code
    return Return.error("登录请求处理异常", data={"message": "登录请求处理异常"}).to_json(), 500

# 3. API密钥发放（独立接口）
@app.route("/issue_api_key", methods=["POST"])
def issue_api_key_route():
    """独立的API Key发放接口
    参数：
    - email: 用户邮箱（必填）
    - invite_code: 邀请码（可选）
    """
    type=request.headers.get('Origin')
    try:
        try:
            if crypto.decrypt(type)!=os.getenv("Staff_type"):
                return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
        except:
            return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    except:
        return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    res = issue_api_key()
    if isinstance(res, tuple):
        resp, code = res
        if hasattr(resp, 'get_json'):
            body = resp.get_json()
        else:
            body = resp
        return Return(
            success=body.get("success"),
            message=body.get("message"),
            data=body.get("data")
        ).to_json(), code
    return Return.error("API密钥发放请求处理异常", data={"message": "API密钥发放请求处理异常"}).to_json(), 500

# 4. 充值接口（独立接口）
@app.route("/recharge", methods=["POST"])
def recharge_route():
    """独立的充值接口
    参数：
    - card_number: 卡号（必填）
    - card_password: 卡密（必填）
    """
    type=request.headers.get('Origin')
    try:
        try:
            if crypto.decrypt(type)!=os.getenv("Staff_type"):
                return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
        except:
            return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    except:
        return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    res = issue_api_key_prepaid()
    if isinstance(res, tuple):
        resp, code = res
        if hasattr(resp, 'get_json'):
            body = resp.get_json()
        else:
            body = resp
        return Return(
            success=body.get("success"),
            message=body.get("message"),
            data=body.get("data")
        ).to_json(), code
    return Return.error("充值请求处理异常", data={"message": "充值请求处理异常"}).to_json(), 500

# 6. 用户 API 调用
@app.route("/api_call", methods=["POST"])
def api_call():
    token = _get_auth_token_from_request()
    ok, user_or_err = _verify_login_token(token)
    if not ok:
        return jsonify({
        'success': False,
        'timestamp': datetime.now().isoformat(),
        'message': "生成失败",
        'data': {'error': user_or_err}
    }), 401
    plug = request.form.get('plug')
    model = request.form.get('model')
    picture = request.form.get('picture')
    question = request.form.get('question')
    api_key = request.form.get('api_key')
    type=request.headers.get('Origin')
    res1=check_api_key(api_key)
    if not res1:
        return Return.error("调用失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 401
    try:
        if crypto.decrypt(type)!=os.getenv("Staff_type"):
            return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    except:
        return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    try:
        res = user_api_key(plug,model,picture,question,api_key)  # 调用重构后的函数
        if isinstance(res, tuple):
            resp, code = res
            # 直接从返回的元组中获取数据
            if hasattr(resp, 'get_json'):  # 如果是Response对象
                body = resp.get_json()
            else:  # 如果是字典
                body = resp
            return Return(
                success=body.get("success"),
                message=body.get("message"),
                data=body.get("data")
            ).to_json(), code
        return Return.error("API调用请求处理异常", data={"message": "API调用请求处理异常", "error": "未知错误"}).to_json(), 500
    except Exception as e:
        return Return.error("控制层异常", data={"message": "控制层异常", "error": str(e)}).to_json(), 500

# 6. flux_kontext插件 API 调用
@app.route("/flux_kontext_api_call", methods=["POST"])
def flux_kontext_api_call():
    token = _get_auth_token_from_request()
    ok, user_or_err = _verify_login_token(token)
    if not ok:
        return jsonify({
        'success': False,
        'timestamp': datetime.now().isoformat(),
        'message': "生成失败",
        'data': {'error': user_or_err}
    }), 401
    plug = request.form.get('plug')
    model = request.form.get('model')
    picture = request.form.get('picture')
    question = request.form.get('question')
    api_key = request.form.get('api_key')
    """API调用控制器 - 使用重构后的user_api_key函数"""
    type=request.headers.get('Origin')
    res1=check_api_key(api_key)
    if not res1:
        return Return.error("调用失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 401
    try:
        if crypto.decrypt(type)!=os.getenv("Staff_type"):
            return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    except:
        return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    if plug!="flux_kontext":
        return Return.error("当前功能无法调用该插件", data={"message": "当前功能无法调用该插件"}).to_json(), 500
    try:
        res = user_api_key(plug,model,picture,question,api_key)  # 调用重构后的函数
        if isinstance(res, tuple):
            resp, code = res
            # 直接从返回的元组中获取数据
            if hasattr(resp, 'get_json'):  # 如果是Response对象
                body = resp.get_json()
            else:  # 如果是字典
                body = resp
            return Return(
                success=body.get("success"),
                message=body.get("message"),
                data=body.get("data")
            ).to_json(), code
        return Return.error("API调用请求处理异常", data={"message": "API调用请求处理异常", "error": "未知错误"}).to_json(), 500
    except Exception as e:
        return Return.error("控制层异常", data={"message": "控制层异常", "error": str(e)}).to_json(), 500

# 6. Mid_journey插件 API 调用
@app.route("/Mid_journey_api_call", methods=["POST"])
def Mid_journey_api_call():
    token = _get_auth_token_from_request()
    ok, user_or_err = _verify_login_token(token)
    if not ok:
        return jsonify({
        'success': False,
        'timestamp': datetime.now().isoformat(),
        'message': "生成失败",
        'data': {'error': user_or_err}
    }), 401
    plug = request.form.get('plug')
    model = request.form.get('model')
    picture = request.form.get('picture')
    question = request.form.get('question')
    api_key = request.form.get('api_key')
    """API调用控制器 - 使用重构后的user_api_key函数"""
    type=request.headers.get('Origin')
    res1=check_api_key(api_key)
    if not res1:
        return Return.error("调用失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 401
    try:
        if crypto.decrypt(type)!=os.getenv("Staff_type"):
            return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    except:
        return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    if plug!="Mid_journey":
        return Return.error("当前功能无法调用该插件", data={"message": "当前功能无法调用该插件"}).to_json(), 500
    try:
        res = user_api_key(plug,model,picture,question,api_key)  # 调用重构后的函数
        if isinstance(res, tuple):
            resp, code = res
            # 直接从返回的元组中获取数据
            if hasattr(resp, 'get_json'):  # 如果是Response对象
                body = resp.get_json()
            else:  # 如果是字典
                body = resp
            return Return(
                success=body.get("success"),
                message=body.get("message"),
                data=body.get("data")
            ).to_json(), code
        return Return.error("API调用请求处理异常", data={"message": "API调用请求处理异常", "error": "未知错误"}).to_json(), 500
    except Exception as e:
        return Return.error("控制层异常", data={"message": "控制层异常", "error": str(e)}).to_json(), 500

# 6. voe3插件 API 调用
@app.route("/veo3_api_call", methods=["POST"])
def veo3_api_call():
    token = _get_auth_token_from_request()
    ok, user_or_err = _verify_login_token(token)
    if not ok:
        return jsonify({
        'success': False,
        'timestamp': datetime.now().isoformat(),
        'message': "生成失败",
        'data': {'error': user_or_err}
    }), 401
    plug = request.form.get('plug')
    model = request.form.get('model')
    picture = request.form.get('picture')
    question = request.form.get('question')
    api_key = request.form.get('api_key')
    type=request.headers.get('Origin')
    res1=check_api_key(api_key)
    if not res1:
        return Return.error("调用失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 401
    try:
        if crypto.decrypt(type)!=os.getenv("Staff_type"):
            return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    except:
        return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
    if plug!="veo3":
        return Return.error("当前功能无法调用该插件", data={"message": "当前功能无法调用该插件"}).to_json(), 500
    try:
        res = user_api_key(plug,model,picture,question,api_key)  
        if isinstance(res, tuple):
            resp, code = res
            # 直接从返回的元组中获取数据
            if hasattr(resp, 'get_json'):  # 如果是Response对象
                body = resp.get_json()
            else:  # 如果是字典
                body = resp
            return Return(
                success=body.get("success"),
                message=body.get("message"),
                data=body.get("data")
            ).to_json(), code
        return Return.error("API调用请求处理异常", data={"message": "API调用请求处理异常", "error": "未知错误"}).to_json(), 500
    except Exception as e:
        return Return.error("控制层异常", data={"message": "控制层异常", "error": str(e)}).to_json(), 500

# 5. 全站活跃调用时间段统计
@app.route("/global_active_time", methods=["GET"])
def global_active_time():
    token = _get_auth_token_from_request()
    ok, user_or_err = _verify_login_token(token)
    if not ok:
        return jsonify({
        'success': False,
        'timestamp': datetime.now().isoformat(),
        'message': "生成失败",
        'data': {'error': user_or_err}
    }), 401
    type=request.headers.get('Origin')
    try:
        if crypto.decrypt(type)!=os.getenv("Staff_type"):
            return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 400
    except:
        return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 400
    res = get_global_active_time_window()
    if isinstance(res, tuple):
        resp, code = res
        # 直接从返回的元组中获取数据
        if hasattr(resp, 'get_json'):  # 如果是Response对象
            body = resp.get_json()
        else:  # 如果是字典
            body = resp
        return Return(
            success=body.get("success"),
            message=body.get("message"),
            data=body.get("data")
        ).to_json(), code
    return Return.error("统计全站活跃调用时间段请求处理异常", data={"message": "统计全站活跃调用时间段请求处理异常"}).to_json(), 500

# 6. 邀请码生成
@app.route("/generate_invite_code", methods=["POST"])
def generate_invite_code_route():
    token = _get_auth_token_from_request()
    ok, user_or_err = _verify_login_token(token)
    if not ok:
        return jsonify({
        'success': False,
        'timestamp': datetime.now().isoformat(),
        'message': "生成失败",
        'data': {'error': user_or_err}
    }), 401
    type=request.headers.get('Origin')
    try:
        if crypto.decrypt(type)!=os.getenv("Staff_type"):
            return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 400
    except:
        return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 400
    res = generate_invite_code()
    if isinstance(res, tuple):
        resp, code = res
        # 直接从返回的元组中获取数据
        if hasattr(resp, 'get_json'):  # 如果是Response对象
            body = resp.get_json()
        else:  # 如果是字典
            body = resp
        data = body.get("data")
        return Return(
            success=body.get("success"),
            message=body.get("message"),
            data=data
        ).to_json(), code
    return Return.error("生成邀请码请求处理异常", data={"message": "生成邀请码请求处理异常"}).to_json(), 500

#获取flux结果
@app.route("/flux_kontext",methods=["GET"])
def get_flux_kontext_task():
    try:
        token = _get_auth_token_from_request()
        ok, user_or_err = _verify_login_token(token)
        if not ok:
            return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "生成失败",
            'data': {'error': user_or_err}
        }), 401
        type=request.headers.get('Origin')
        api_key=request.args.get("api_key")
        res1=check_api_key(api_key)
        if not res1:
            return Return.error("调用失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 401
        if crypto.decrypt(type)!=os.getenv("Staff_type"):
            return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 400
        task_id=request.args.get("task_id")
        if not task_id:
            return Return.error("任务ID不能为空", data={"message": "任务ID不能为空"}).to_json(), 400
        order=UserApiActivity.query.filter_by(task_id=task_id).first()
        check=UserApiUseStation.query.filter_by(task_id=task_id).first()
        if not order:
            return Return.error("任务ID不存在", data={"message": "任务ID不存在"}).to_json(), 404
        Platform=order.platform
        print(Platform)
        if Platform=="kie":
            res=get_flux_kontext_kie_result(task_id)
            if res and res.get("code")==200:
                check.second_data=json.dumps(res)
                db.session.commit()
                return Return.success("查询成功", {"result": res}).to_json(), 200
            else:
                # 处理kie平台可能的各种错误格式
                if "code" in res and res["code"] == 0 and "description" in res:
                    error_msg = res.get("description", "未知错误")
                elif "code" in res and res["code"] == 401 and "msg" in res:
                    error_msg = res.get("msg", "未知错误")
                else:
                    error_msg = res.get("msg") or res.get("description") or res.get("data") or "未知错误"
                return Return.error("查询失败", data={"message": error_msg}).to_json(), 400
        if Platform=="tuzi":
            res=get_flux_result(task_id)
            check.second_data=json.dumps(res)
            db.session.commit()
            if res and res.get("result", {}).get("sample"):
                return Return.success("查询成功", {"result": res}).to_json(), 200
            else:
                error_msg = res.get("message") or res.get("msg") or res.get("data") or "未知错误"
                return Return.error("查询失败", data={"message": error_msg}).to_json(), 400  
        else:
            return Return.error("查询失败", data={"message": "该任务id并不能在此查询"}).to_json(), 400
    except Exception as e:
        return Return.error("查询失败", data={"message": str(e)}).to_json(), 400

#获取veo3结果
@app.route("/veo3",methods=["GET"])
def get_veo3_kontext_task():
    try:
        token = _get_auth_token_from_request()
        ok, user_or_err = _verify_login_token(token)
        if not ok:
            return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "生成失败",
            'data': {'error': user_or_err}
    }), 401
        type=request.headers.get('Origin')
        try:
            if crypto.decrypt(type)!=os.getenv("Staff_type"):
                return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
        except:
            return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 403
        api_key = request.args.get('api_key')
        res1=check_api_key(api_key)
        if not res1:
            return Return.error("查询失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 500
        task_id=request.args.get("task_id")
        if not task_id:
            return Return.error("查询失败", data={"message": "任务ID不能为空"}).to_json(), 400
        order=UserApiActivity.query.filter_by(task_id=task_id).first()
        check=UserApiUseStation.query.filter_by(task_id=task_id).first()
        if not order:
            return Return.error("查询失败", data={"message": "任务ID不存在"}).to_json(), 400
        Platform=order.platform
        print(Platform)
        if Platform=="kie":
            res=veo3_result(task_id)
            if res and res.get("code")==200:
                if check:
                    check.second_data=json.dumps(res)
                    db.session.commit()
                return Return.success("查询成功", {"result": res.get("data")}).to_json(), 200
            elif res and res.get("success") == False:
                # 处理veo3_result返回的错误格式
                return Return.error("查询失败", data={"message": res.get("data", "未知错误")}).to_json(), 400
            else:
                # 处理其他格式的错误
                error_msg = res.get("msg") or res.get("data") or "未知错误"
                return Return.error("查询失败", data={"message": error_msg}).to_json(), 400
        else:
            return Return.error("查询失败", data={"message": "该任务id并不能在此查询"}).to_json(), 400
    except Exception as e:
        return Return.error("查询失败", data={"message": str(e)}).to_json(), 400
       
#获取mid_jouney结果
@app.route("/mid_jouney",methods=["GET"])
def get_mid_jouney_kontext_task():
    try:
        token = _get_auth_token_from_request()
        ok, user_or_err = _verify_login_token(token)
        if not ok:
            return jsonify({
            'success': False,
            'timestamp': datetime.now().isoformat(),
            'message': "生成失败",
            'data': {'error': user_or_err}
    }), 401
        type=request.headers.get('Origin')
        try:
            if crypto.decrypt(type)!=os.getenv("Staff_type"):
                return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 400
        except:
            return Return.error("权限不足", data={"message": "权限不足"}).to_json(), 400
        api_key=request.args.get("api_key")
        res1=check_api_key(api_key)
        if not res1:
            return Return.error("调用失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 500
        task_id=request.args.get("task_id")
        if not task_id:
            return Return.error("任务ID不能为空", data={"message": "任务ID不能为空"}).to_json(), 400
        order=UserApiActivity.query.filter_by(task_id=task_id).first()
        check=UserApiUseStation.query.filter_by(task_id=task_id).first()
        if not order:
            return Return.error("任务ID不存在", data={"message": "任务ID不存在"}).to_json(), 400
        Platform=order.platform
        print(Platform)
        if Platform=="kie":
            res=Mid_journey_video_result(task_id)
            if res and res.get("code")==200:
                check.second_data=json.dumps(res)
                db.session.commit()
                return Return.success("查询成功", {"result": res}).to_json(), 200
            elif res and res.get("success") == False:
                # 处理Mid_journey_video_result返回的错误格式
                return Return.error("查询失败", data={"message": res.get("data", "未知错误")}).to_json(), 400
            else:
                # 处理其他格式的错误
                error_msg = res.get("msg") or res.get("data") or "未知错误"
                return Return.error("查询失败", data={"message": error_msg}).to_json(), 400
        if Platform=="RenderPass":
            res=Mid_journey_image_result(task_id)
            if res and res.get("code")==1:
                check.second_data=json.dumps(res)
                db.session.commit()
                return Return.success("查询成功", {"result": res.get("data")}).to_json(), 200
            else:
                error_msg = res.get("message") or res.get("msg") or res.get("data") or "未知错误"
                return Return.error("查询失败", data={"message": error_msg}).to_json(), 400
        else:
            return Return.error("查询失败", data={"message": "该任务id并不能在此查询"}).to_json(), 400
    except Exception as e:
        return Return.error("查询失败", data={"message": str(e)}).to_json(), 400      

@app.route("/check_kie",methods=["GET"])
#查询kie余额
def check_kie_amount():
    res=check_kie()
    print(res)
    if res<50:
        send_balance_alert(platform_name="kie",current_balance=res)
        print("kie余额不足，已经发送邮件")
        return "kie余额不足50元，已经发送邮件"
    else:
        pass

@app.route("/check_tuzi",methods=["GET"])
#查询tuzi余额
def check_tuzi_amount():
    res=check_tuzi()
    print(res)
    if res<50:
        send_balance_alert(platform_name="tuzi",current_balance=res)
        print("tuzi余额不足，已经发送邮件")
        return "tuzi余额不足50元，已经发送邮件"
    else:
        pass 

@app.route("/check_kie_flux_kontext",methods=["POST"])
def check_kie_flux_kontext():
    question=request.form.get("question")
    picture=request.form.get("picture")
    res=flux_kontext_pro_kie(question,picture)
    if res:
        return Return.success("查询成功", {"message": "查询成功", "result": res}).to_json(), 200
    else:
        return Return.error("查询失败", data={"message": "查询失败"}).to_json(), 400



######从这里开始是开放 

# 1. flux_kontext插件 API 调用
@app.route("/open_api/flux_kontext_api_call", methods=["POST"])
def open_api_flux_kontext_api_call():
    plug = "flux_kontext"
    model = request.form.get('model')
    picture = request.form.get('picture')
    question = request.form.get('prompt')
    api_key = request.headers.get('Authorization')
    print(api_key)
    user_use_type=request.headers.get("Origin")
    if user_use_type!=user_type or not api_key:
        return Return.error("调用失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
    res=check_api_key(api_key)
    if not res:
        return Return.error("调用失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 500
    """API调用控制器 - 使用重构后的user_api_key函数"""
    try:
        res = user_api_key(plug,model,picture,question,api_key)  # 调用重构后的函数
        if isinstance(res, tuple):
            resp, code = res
            # 直接从返回的元组中获取数据
            if hasattr(resp, 'get_json'):  # 如果是Response对象
                body = resp.get_json()
            else:  # 如果是字典
                body = resp
            return Return(
                success=body.get("success"),
                message=body.get("message"),
                data=body.get("data")
            ).to_json(), code
    except Exception as e:
        return Return.error("调用失败", data={"message": "API调用请求处理异常", "error": str(e)}).to_json(), 500

# 2. Mid_journey插件 API 调用
@app.route("/open_api/Mid_journey_api_call", methods=["POST"])
def open_api_Mid_journey_api_call():
    plug = "Mid_journey"
    model = request.form.get('model')
    picture = request.form.get('picture')
    question = request.form.get('prompt')
    api_key = request.headers.get('Authorization')
    user_use_type=request.headers.get("Origin")
    if user_use_type!=user_type or not api_key:
        return Return.error("调用失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
    res=check_api_key(api_key)
    if not res:
        return Return.error("调用失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 500
    """API调用控制器 - 使用重构后的user_api_key函数"""
    try:
        res = user_api_key(plug,model,picture,question,api_key)  # 调用重构后的函数
        if isinstance(res, tuple):
            resp, code = res
            # 直接从返回的元组中获取数据
            if hasattr(resp, 'get_json'):  # 如果是Response对象
                body = resp.get_json()
            else:  # 如果是字典
                body = resp
            return Return(
                success=body.get("success"),
                message=body.get("message"),
                data=body.get("data")
            ).to_json(), code
    except Exception as e:
        return Return.error("调用失败", data={"message": "API调用请求处理异常", "error": str(e)}).to_json(), 500

# 3. voe3插件 API 调用
@app.route("/open_api/veo3_api_call", methods=["POST"])
def open_api_veo3_api_call():
    plug = "veo3"
    model = request.form.get('model')
    picture = request.form.get('picture')
    question = request.form.get('prompt')
    api_key = request.headers.get('Authorization')
    user_use_type=request.headers.get("Origin")
    if user_use_type!=user_type or not api_key:
        return Return.error("调用失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
    res=check_api_key(api_key)
    if not res:
        return Return.error("调用失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 500
    try:
        res = user_api_key(plug,model,picture,question,api_key)  
        if isinstance(res, tuple):
            resp, code = res
            # 直接从返回的元组中获取数据
            if hasattr(resp, 'get_json'):  # 如果是Response对象
                body = resp.get_json()
            else:  # 如果是字典
                body = resp
            return Return(
                success=body.get("success"),
                message=body.get("message"),
                data=body.get("data")
            ).to_json(), code
    except Exception as e:
        return Return.error("调用失败", data={"message": "API调用请求处理异常", "error": str(e)}).to_json(), 500

#调用banana
@app.route("/open_api/banana_api_call", methods=["POST"])
def open_api_banana_api_call():
    plug = "google"
    model = "nano-banana-edit"
    picture = request.form.get('picture')
    question = request.form.get('prompt')
    api_key = request.headers.get('Authorization')
    user_use_type=request.headers.get("Origin")
    if user_use_type!=user_type or not api_key:
        return Return.error("调用失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
    res=check_api_key(api_key)
    if not res:
        return Return.error("调用失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 500
    try:
        res = user_api_key(plug,model,picture,question,api_key)  
        if isinstance(res, tuple):
            resp, code = res
            # 直接从返回的元组中获取数据
            if hasattr(resp, 'get_json'):  # 如果是Response对象
                body = resp.get_json()
            else:  # 如果是字典
                body = resp
            return Return(
                success=body.get("success"),
                message=body.get("message"),
                data=body.get("data")
            ).to_json(), code
    except Exception as e:
        return Return.error("调用失败", data={"message": "API调用请求处理异常", "error": str(e)}).to_json(), 500

#调用qwen/image-edit
@app.route("/open_api/qwen_api_call", methods=["POST"])
def open_api_qwen_api_call():
    plug = "qwen"
    model = "image-edit"
    picture = request.form.get('picture')
    question = request.form.get('prompt')
    api_key = request.headers.get('Authorization')
    user_use_type=request.headers.get("Origin")
    if user_use_type!=user_type or not api_key:
        return Return.error("调用失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
    res=check_api_key(api_key)
    if not res:
        return Return.error("调用失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 500
    try:
        res = user_api_key(plug,model,picture,question,api_key)  
        if isinstance(res, tuple):
            resp, code = res
            # 直接从返回的元组中获取数据
            if hasattr(resp, 'get_json'):  # 如果是Response对象
                body = resp.get_json()
            else:  # 如果是字典
                body = resp
            return Return(
                success=body.get("success"),
                message=body.get("message"),
                data=body.get("data")
            ).to_json(), code
    except Exception as e:
        return Return.error("调用失败", data={"message": "API调用请求处理异常", "error": str(e)}).to_json(), 500

#获取qwen/image-edit任务结果
@app.route("/open_api/qwen_image_edit_result", methods=["GET"])
def get_qwen_image_edit_kontext_task():
    try:
        user_use_type=request.headers.get("Origin")
        task_id=request.args.get("task_id")
        api_key = request.headers.get('Authorization')
        if user_use_type!=user_type:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
        if not api_key:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
        res=check_api_key(api_key)
        if not res:
            return Return.error("查询失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 500
        if not task_id:
            return Return.error("查询失败", data={"message": "任务ID不能为空"}).to_json(), 400
        order=UserApiActivity.query.filter_by(task_id=task_id).first()
        check=UserApiUseStation.query.filter_by(task_id=task_id).first()
        if not order:
            return Return.error("查询失败", data={"message": "任务ID不存在"}).to_json(), 400
        Platform=order.platform
        print(Platform)
        if Platform=="kie":
            res=get_qwen_task(task_id)
            if res and res.get("code")==200:
                check.second_data=json.dumps(res)
                db.session.commit()
                return Return.success("查询成功", {"result": res}).to_json(), 200
            else:
                # 处理kie平台可能的各种错误格式
                if "code" in res and res["code"] == 0 and "description" in res:
                    error_msg = res.get("description", "未知错误")
                elif "code" in res and res["code"] == 401 and "msg" in res:
                    error_msg = res.get("msg", "未知错误")
                else:
                    error_msg = res.get("msg") or res.get("description") or res.get("data") or "未知错误"
                return Return.error("查询失败", data={"message": error_msg}).to_json(), 400
        else:
            return Return.error("查询失败", data={"message": "该任务id并不能在此查询"}).to_json(), 400
    except Exception as e:
        return Return.error("查询失败", data={"message": str(e)}).to_json(), 400

#调用获取banana结果
@app.route("/open_api/banana_result", methods=["GET"])
def get_banana_kontext_task():
    try:
        user_use_type=request.headers.get("Origin")
        task_id=request.args.get("task_id")
        api_key = request.headers.get('Authorization')
        if user_use_type!=user_type:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
        if not api_key:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
        res=check_api_key(api_key)
        if not res:
            return Return.error("查询失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 500
        if not task_id:
            return Return.error("查询失败", data={"message": "任务ID不能为空"}).to_json(), 400
        order=UserApiActivity.query.filter_by(task_id=task_id).first()
        check=UserApiUseStation.query.filter_by(task_id=task_id).first()
        if not order:
            return Return.error("查询失败", data={"message": "任务ID不存在"}).to_json(), 400
        Platform=order.platform
        print(Platform)
        if Platform=="kie":
            res=get_banana_task(task_id)
            if res and res.get("code")==200:
                check.second_data=json.dumps(res)
                db.session.commit()
                return Return.success("查询成功", {"result": res}).to_json(), 200
            else:
                # 处理kie平台可能的各种错误格式
                if "code" in res and res["code"] == 0 and "description" in res:
                    error_msg = res.get("description", "未知错误")
                elif "code" in res and res["code"] == 401 and "msg" in res:
                    error_msg = res.get("msg", "未知错误")
                else:
                    error_msg = res.get("msg") or res.get("description") or res.get("data") or "未知错误"
                return Return.error("查询失败", data={"message": error_msg}).to_json(), 400
        else:
            return Return.error("查询失败", data={"message": "该任务id并不能在此查询"}).to_json(), 400
    except Exception as e:
        return Return.error("查询失败", data={"message": str(e)}).to_json(), 400

# 4. 获取flux结果
@app.route("/open_api/flux_kontext",methods=["GET"])
def open_api_get_flux_kontext_task():
    try:
        user_use_type=request.headers.get("Origin")
        task_id=request.args.get("task_id")
        api_key = request.headers.get('Authorization')
        if user_use_type!=user_type:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
        if not api_key:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
        res=check_api_key(api_key)
        if not res:
            return Return.error("查询失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 500
        if not task_id:
            return Return.error("查询失败", data={"message": "任务ID不能为空"}).to_json(), 400
        order=UserApiActivity.query.filter_by(task_id=task_id).first()
        check=UserApiUseStation.query.filter_by(task_id=task_id).first()
        if not order:
            return Return.error("查询失败", data={"message": "任务ID不存在"}).to_json(), 400
        Platform=order.platform
        print(Platform)
        if Platform=="kie":
            res=get_flux_kontext_kie_result(task_id)
            if res and res.get("code")==200:
                check.second_data=json.dumps(res)
                db.session.commit()
                return Return.success("查询成功", {"result": res}).to_json(), 200
            else:
                # 处理kie平台可能的各种错误格式
                if "code" in res and res["code"] == 0 and "description" in res:
                    error_msg = res.get("description", "未知错误")
                elif "code" in res and res["code"] == 401 and "msg" in res:
                    error_msg = res.get("msg", "未知错误")
                else:
                    error_msg = res.get("msg") or res.get("description") or res.get("data") or "未知错误"
                return Return.error("查询失败", data={"message": error_msg}).to_json(), 400
        if Platform=="tuzi":
            res=get_flux_result(task_id)
            if res and res.get("result", {}).get("sample"):
                check.second_data=json.dumps(res)
                db.session.commit()
                return Return.success("查询成功", {"result": res}).to_json(), 200
            else:
                error_msg = res.get("message") or res.get("msg") or res.get("data") or "未知错误"
                return Return.error("查询失败", data={"message": error_msg}).to_json(), 400  
        else:
            return Return.error("查询失败", data={"message": "该任务id并不能在此查询"}).to_json(), 400
    except Exception as e:
        return Return.error("查询失败", data={"message": str(e)}).to_json(), 400

# 5. 获取veo3结果
@app.route("/open_api/veo3",methods=["GET"])
def open_api_get_veo3_task():
    try:
        user_use_type=request.headers.get("Origin")
        api_key = request.headers.get('Authorization')
        if user_use_type!=user_type:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
        if not api_key:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
        res=check_api_key(api_key)
        if not res:
            return Return.error("查询失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 500
        task_id=request.args.get("task_id")
        if not task_id:
            return Return.error("查询失败", data={"message": "任务ID不能为空"}).to_json(), 400
        order=UserApiActivity.query.filter_by(task_id=task_id).first()
        check=UserApiUseStation.query.filter_by(task_id=task_id).first()
        if not order:
            return Return.error("查询失败", data={"message": "任务ID不存在"}).to_json(), 400
        Platform=order.platform
        print(Platform)
        if Platform=="kie":
            res=veo3_result(task_id)
            if res and res.get("code")==200:
                check.second_data=json.dumps(res)
                db.session.commit()
                return Return.success("查询成功", {"result": res.get("data")}).to_json(), 200
            elif res and res.get("success") == False:
                # 处理veo3_result返回的错误格式
                return Return.error("查询失败", data={"message": res.get("data", "未知错误")}).to_json(), 400
            else:
                # 处理其他格式的错误
                error_msg = res.get("msg") or res.get("data") or "未知错误"
                return Return.error("查询失败", data={"message": error_msg}).to_json(), 400
        else:
            return Return.error("查询失败", data={"message": "该任务id并不能在此查询"}).to_json(), 400
    except Exception as e:
        return Return.error("查询失败", data={"message": str(e)}).to_json(), 400
       
       
# 6. 获取mid_jouney结果
@app.route("/open_api/mid_jouney",methods=["GET"])
def open_api_get_mid_jouney_task():
    try:
        user_use_type=request.headers.get("Origin")
        api_key = request.headers.get('Authorization')
        if user_use_type!=user_type:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
        if not api_key:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 500
        res=check_api_key(api_key)
        if not res:
            return Return.error("查询失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 500
        task_id=request.args.get("task_id")
        if not task_id:
            return Return.error("查询失败", data={"message": "任务ID不能为空"}).to_json(), 400
        order=UserApiActivity.query.filter_by(task_id=task_id).first()
        check=UserApiUseStation.query.filter_by(task_id=task_id).first()
        if not order:
            return Return.error("查询失败", data={"message": "任务ID不存在"}).to_json(), 400
        Platform=order.platform
        print(Platform)
        if Platform=="kie":
            res=Mid_journey_video_result(task_id)
            if res and res.get("code")==200:
                check.second_data=json.dumps(res)
                db.session.commit()
                return Return.success("查询成功", {"result": res}).to_json(), 200
            elif res and res.get("success") == False:
                # 处理Mid_journey_video_result返回的错误格式
                return Return.error("查询失败", data={"message": res.get("data", "未知错误")}).to_json(), 400
            else:
                # 处理其他格式的错误
                error_msg = res.get("msg") or res.get("data") or "未知错误"
                return Return.error("查询失败", data={"message": error_msg}).to_json(), 400
        if Platform=="RenderPass":
            res=Mid_journey_image_result(task_id)
            if res and res.get("code")==1:
                check.second_data=json.dumps(res)
                db.session.commit()
                return Return.success("查询成功", {"result": res.get("data")}).to_json(), 200
            else:
                error_msg = res.get("message") or res.get("msg") or res.get("data") or "未知错误"
                return Return.error("查询失败", data={"message": error_msg}).to_json(), 400
        else:
            return Return.error("查询失败", data={"message": "该任务id并不能在此查询"}).to_json(), 400
    except Exception as e:
        return Return.error("查询失败", data={"message": str(e)}).to_json(), 400

if __name__ == '__main__':
    # 开发环境启用 HTTPS（自签名证书）。生产环境请改为真实证书或由上游网关终止 TLS。
    app.run(host='0.0.0.0', port=5000, ssl_context='adhoc')