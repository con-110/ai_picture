import os
from flask import Flask, request
from api_use_data import db, Return,UserApiActivity,UserApiUseStation
from crypto_utils import CryptoUtils
from model_center import Mid_journey_image_result,Mid_journey_video_result, veo3_result,get_flux_result, get_flux_kontext_kie_result
import json
from api_key_services import check_api_key

from ai_model_services import user_api_key


app = Flask(__name__)

password = "3210813646Tt"
app.config["SQLALCHEMY_DATABASE_URI"] = f"mysql://root:{password}@localhost/api"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# 使用api_use_data中的db实例
db.init_app(app)

https_crypto = CryptoUtils()

user_type=os.getenv('user_type')

# 1. flux_kontext插件 API 调用
@app.route("/open_api/flux_kontext_api_call", methods=["POST"])
def flux_kontext_api_call():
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
def Mid_journey_api_call():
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
def veo3_api_call():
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

# 4. 获取flux结果
@app.route("/open_api/flux_kontext",methods=["GET"])
def get_flux_kontext_task():
    try:
        user_use_type=request.headers.get("Origin")
        task_id=request.args.get("task_id")
        api_key = request.headers.get('Authorization')
        if user_use_type!=user_type:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 401
        if not api_key:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 401
        res=check_api_key(api_key)
        if not res:
            return Return.error("查询失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 401
        if not task_id:
            return Return.error("查询失败", data={"message": "任务ID不能为空"}).to_json(), 400
        order=UserApiActivity.query.filter_by(task_id=task_id).first()
        check=UserApiUseStation.query.filter_by(task_id=task_id).first()
        if not order:
            return Return.error("查询失败", data={"message": "任务ID不存在"}).to_json(), 404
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
def get_veo3_task():
    try:
        user_use_type=request.headers.get("Origin")
        api_key = request.headers.get('Authorization')
        if user_use_type!=user_type:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 401
        if not api_key:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 401
        res=check_api_key(api_key)
        if not res:
            return Return.error("查询失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 401
        task_id=request.args.get("task_id")
        if not task_id:
            return Return.error("查询失败", data={"message": "任务ID不能为空"}).to_json(), 400
        order=UserApiActivity.query.filter_by(task_id=task_id).first()
        check=UserApiUseStation.query.filter_by(task_id=task_id).first()
        if not order:
            return Return.error("查询失败", data={"message": "任务ID不存在"}).to_json(), 404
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
def get_mid_jouney_task():
    try:
        user_use_type=request.headers.get("Origin")
        api_key = request.headers.get('Authorization')
        if user_use_type!=user_type:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 401
        if not api_key:
            return Return.error("查询失败", data={"message": "当前用户缺少必要验证参数"}).to_json(), 401
        res=check_api_key(api_key)
        if not res:
            return Return.error("查询失败", data={"message": "当前用户传入的api_key不存在或状态不可用"}).to_json(), 401
        task_id=request.args.get("task_id")
        if not task_id:
            return Return.error("查询失败", data={"message": "任务ID不能为空"}).to_json(), 400
        order=UserApiActivity.query.filter_by(task_id=task_id).first()
        check=UserApiUseStation.query.filter_by(task_id=task_id).first()
        if not order:
            return Return.error("查询失败", data={"message": "任务ID不存在"}).to_json(), 404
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