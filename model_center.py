import http.client
import json
import os
import random
import requests
from dotenv import load_dotenv
load_dotenv()

os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'
os.environ['OMP_NUM_THREADS'] = '1'
flux_kontext=os.getenv("flux_kontext_key")
mid_journey=os.getenv("mid_journey_key")
mid_journey_video=os.getenv("mid_journey_video_key")
veo3_key=os.getenv("veo3_key")
veo3_tuzi_key=os.getenv("veo3_tuzi_key")
flux_kontext_key_kie=os.getenv("flux_kontext_key_kie")
tuzi_check=os.getenv("tuzi_check")
tuzi_user_id=os.getenv("tuzi_user_id")
kie_banana_key=os.getenv("kie_banana_key")
kie_qwen_edit_key=os.getenv("kie_qwen_edit_key")


# flux-kontext-pro-tuzi
def flux_kontext_pro(
        question_str,
        picture_url,
        model_name="flux-kontext-pro", # 模型 
        aspect_ratio="21:9", # 图像比例
        steps=40,
        prompt_upsampling=False,
        seed=44,
        guidance=2.5,
        safety_tolerance=2,
        interval=2,
        output_format="jpeg" 
        ): 
        print(f"提示词为:{question_str}")
        conn = http.client.HTTPSConnection("api.tu-zi.com")
        if picture_url and picture_url!="当前用户没有传入图片，请根据用户接下来的问题生成图片":
            payload = json.dumps({
            "prompt": f"{question_str}",
            "aspect_ratio": aspect_ratio,
            "input_image": f"{picture_url}",
            "steps": steps,
            "prompt_upsampling": prompt_upsampling,
            "seed": seed,
            "guidance": guidance,
            "safety_tolerance": safety_tolerance,
            "interval": interval,
            "output_format": output_format
        })
        else:
            payload = json.dumps({
            "prompt": f"{question_str}",
            "aspect_ratio": aspect_ratio,
            "steps": steps,
            "prompt_upsampling": prompt_upsampling,
            "seed": seed,
            "guidance": guidance,
            "safety_tolerance": safety_tolerance,
            "interval": interval,
            "output_format": output_format
        })

        headers = {
            'Authorization': f'Bearer {flux_kontext}',
            'Content-Type': 'application/json'
        }
        # 构建动态URL
        url = f"/flux/v1/{model_name}"
        conn.request("POST", url, payload, headers)
        res = conn.getresponse()
        data = res.read()
        print(type(data))
        result=data.decode("utf-8")
        print(type(result))
        result=json.loads(data.decode("utf-8"))
        print(result)
        
        # 检查是否有错误
        if "error" in result:
            # 抛出异常，包含错误信息
            error_msg = result["error"].get("message", "未知错误")
            error_code = result["error"].get("code", "")
            error_type = result["error"].get("type", "")
            return {"success": False, "message": "api调用错误", "data": f"{error_msg} (代码: {error_code}, 类型: {error_type})"}
        
        # 检查是否有id字段
        if "id" not in result:
            return {"success": False, "message": "Flux-Kontext API返回格式异常", "data": "缺少任务ID"}
            
        id=result["id"]
        return id

#flux-kontext-max-tuzi
def flux_kontext_max(
        question_str,
        picture_url,    
        model_name="flux-kontext-max", # 模型 
        aspect_ratio="21:9", # 图像比例
        steps=40,
        prompt_upsampling=False,
        seed=44,
        guidance=2.5,
        safety_tolerance=2,
        interval=2,
        output_format="jpeg" # 填写个人秘钥
        ):
    conn = http.client.HTTPSConnection("api.tu-zi.com")
    if picture_url and picture_url!="当前用户没有传入图片，请根据用户接下来的问题生成图片":
        payload = json.dumps({
        "prompt": f"{question_str}",
        "aspect_ratio": aspect_ratio,
        "input_image": f"{picture_url}",
        "steps": steps,
        "prompt_upsampling": prompt_upsampling,
        "seed": seed,
        "guidance": guidance,
        "safety_tolerance": safety_tolerance,
        "interval": interval,
        "output_format": output_format
    })
    else:
        payload = json.dumps({
        "prompt": f"{question_str}",
        "aspect_ratio": aspect_ratio,
        "steps": steps,
        "prompt_upsampling": prompt_upsampling,
        "seed": seed,
        "guidance": guidance,
        "safety_tolerance": safety_tolerance,
        "interval": interval,
        "output_format": output_format
    })

    headers = {
        'Authorization': f'Bearer {flux_kontext}',
        'Content-Type': 'application/json'
    }

    # 构建动态URL
    url = f"/flux/v1/{model_name}"

    conn.request("POST", url, payload, headers)
    res = conn.getresponse()
    data = res.read()
    print(type(data.decode("utf-8")))
    result=json.loads(data.decode("utf-8"))
    
    # 检查是否有错误
    if "error" in result:
        # 抛出异常，包含错误信息
        error_msg = result["error"].get("message", "未知错误")
        error_code = result["error"].get("code", "")
        error_type = result["error"].get("type", "")
        return {"success": False, "message": "api调用错误", "data": f"{error_msg} (代码: {error_code}, 类型: {error_type})"}
    
    # 检查是否有id字段
    if "id" not in result:
        return {"success": False, "message": "Flux-Kontext API返回格式异常", "data": "缺少任务ID"}
        
    id=result["id"]
    return id 

#flux-kontext-result-tuzi
import http.client
import json
from flask import request
def get_flux_result(task_id):
    conn = http.client.HTTPSConnection("api.tu-zi.com")
    payload = ''
    headers = {
        'Authorization': f'Bearer {flux_kontext}'
    }
    # 构建动态URL
    url = f"/flux/v1/get_result?id={task_id}"
    conn.request("GET", url, payload, headers)
    res = conn.getresponse()
    data = res.read()
    # 解析 JSON
    result = json.loads(data.decode("utf-8"))
    print(result)
    # 返回完整结果
    return result

def print_result(task_id):
    result = get_flux_result(task_id)
    # 打印完整响应
    print(json.dumps(result, indent=2, ensure_ascii=False))
    # 尝试获取sample链接
    try:
        sample_url = result["result"]["sample"]
        print("图片链接(注意:该链接有效时长大概几分钟):", sample_url)
    except (KeyError, TypeError):
        print("⚠️ 未找到sample链接，可能任务还在处理中")
    return result

#Mid-journey-image
def Mid_journey_image(prompt):
    conn = http.client.HTTPSConnection("elveshub.com")
    payload = json.dumps({
       "prompt": prompt,
       "botType": "MID_JOURNEY"
    })
    headers = {
       'Authorization': f'Bearer {mid_journey}',
       'Content-Type': 'application/json'
    }
    conn.request("POST", "/mj/submit/imagine", payload, headers)
    res = conn.getresponse()
    data = res.read()
    # 解析 JSON 响应
    response_json = json.loads(data.decode("utf-8"))
    print(response_json)
    
    # 检查是否有错误 - 根据MidJourney API的错误格式
    if "code" in response_json and response_json["code"] != None and response_json["code"]!=1:
        # 抛出异常，包含错误信息
        error_desc = response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": error_desc}
    
    # 检查是否有result字段且不为空
    if "result" not in response_json or not response_json["result"]:
        return {"success": False, "message": "MidJourney API返回格式异常", "data": "缺少任务结果"}
        
    return response_json

#Mid-journey-image-result
def Mid_journey_image_result(task_id):
    url = "https://elveshub.com/mj/task/list-by-ids"
    payload = json.dumps({
        "ids": [
            task_id
        ]
    })
    headers = {
        'Authorization': f'Bearer {mid_journey}',
        'Content-Type': 'application/json'  
    }

    response = requests.request("POST", url, headers=headers, data=payload)
    print(response.text)
    # 解析 JSON 响应
    response_json = json.loads(response.text)
    print(response_json)
    return response_json

#veo3-tuzi-zi
def veo3_tuzi_zi(question,picture,model):
    try:
        conn = http.client.HTTPSConnection("api.tu-zi.com")
        if picture and picture!="当前用户没有传入图片，请根据用户接下来的问题生成图片":
            payload = json.dumps({
                "temperature": 0.7,
                "messages": [
        {
            "content": [
                {
                    "type": "text",
                    "text": question
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"{picture}"
                    }
                }
            ]
        }
    ],
                "model": f"veo3-{model}",
                "stream": False
            })
            
        else:
            payload = json.dumps({
                "temperature": 0.7,
                "messages": [
        {
            "content": [
                {
                    "type": "text",
                    "text": question
                }
            ]
        }
    ],
                "model": f"veo3-{model}",
                "stream": False
            })
        headers = {
            'Accept': 'application/json',
            'Authorization': f'Bearer {veo3_tuzi_key}',
            'Content-Type': 'application/json'
        }
        conn.request("POST", "/v1/chat/completions", payload, headers)
        res = conn.getresponse()
        data = res.read()
        content=json.loads(data.decode("utf-8"))
        print("content:",content)
        print("type:",type(content))
        if "error" in content:
            error_msg = content["error"].get("message", "未知错误")
            error_code = content["error"].get("code", "")
            error_type = content["error"].get("type", "")
            return {"success": False, "message": "api调用错误", "data": f"{error_msg} (代码: {error_code}, 类型: {error_type})"}
        print("准备访问choices字段")
        return content['choices'][0]['message']['content']
        
    except Exception as e:
        print(f"veo3_tuzi_zi调用失败: {e}")
        return {"success": False, "message": "api调用错误", "data": str(e)}


#从这里往下是kie的模型调用
#Mid-journey-video-kie
def Mid_journey_video(question,picture):
    url = "https://api.kie.ai/api/v1/mj/generate"
    if picture and picture!="当前用户没有传入图片，请根据用户接下来的问题生成图片":
        payload = {
        "taskType": "mj_video",
        "speed": "relaxed",
        "prompt": question,
        "fileUrls": [picture],
        "aspectRatio": "16:9",
        "version": "7",
        "variety": 10,
        "stylization": 1,
        "weirdness": 1,
        "waterMark": "",
        "enableTranslation": False,
        "callBackUrl": "https://api.example.com/callback",
        "ow": 500,
        "videoBatchSize": 1
    }
    else:
        payload = {
        "taskType": "mj_video",
        "speed": "relaxed",
        "prompt": question,
        "aspectRatio": "16:9",
        "version": "7",
        "variety": 10,
        "stylization": 1,
        "weirdness": 1,
        "waterMark": "",
        "enableTranslation": False,
        "callBackUrl": "https://api.example.com/callback",
        "ow": 500,
        "videoBatchSize": 1
    }
    headers = {
        "Authorization": f"Bearer {mid_journey_video}",
        "Content-Type": "application/json"
    }
    response = requests.post(url, json=payload, headers=headers)
    response_json = response.json()
    print(response_json)
    
    # 检查多种错误格式
    # 格式1: {'code': 0, 'description': '令牌无效,请检验令牌', 'result': ''}
    if "code" in response_json and response_json["code"] == 0 and "description" in response_json:
        error_desc = response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": error_desc}
    
    # 格式2: {'code': 401, 'msg': 'You do not have access permissions'}
    if "code" in response_json and response_json["code"] == 401 and "msg" in response_json:
        error_msg = response_json.get("msg", "未知错误")
        return {"success": False, "message": "api调用错误", "data": error_msg}
    
    # 检查其他可能的错误状态码
    if "code" in response_json and response_json["code"] not in [200, "success"] and response_json["code"] != 0:
        # 优先使用msg，其次使用description
        error_msg = response_json.get("msg") or response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": f"{error_msg} (状态码: {response_json['code']})"}
    
    # 检查返回的msg字段是否为success（针对正常响应格式）
    if "msg" in response_json and response_json["msg"] != "success" and "code" not in response_json:
        return {"success": False, "message": "api调用错误", "data": response_json['msg']}
    
    return response_json

#Mid-journey-video-result-kie
def Mid_journey_video_result(task_id):
    url = "https://api.kie.ai/api/v1/mj/record-info"

    headers = {"Authorization": f"Bearer {mid_journey_video}"}
    params = {
        "taskId": task_id  # 替换为实际的任务ID
    }
    response = requests.get(url, headers=headers,params=params)
    response_json=response.json()
    print(response_json)
    
    # 检查多种错误格式
    # 格式1: {'code': 0, 'description': '令牌无效,请检验令牌', 'result': ''}
    if "code" in response_json and response_json["code"] == 0 and "description" in response_json:
        error_desc = response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": error_desc}
    
    # 格式2: {'code': 401, 'msg': 'You do not have access permissions'}
    if "code" in response_json and response_json["code"] == 401 and "msg" in response_json:
        error_msg = response_json.get("msg", "未知错误")
        return {"success": False, "message": "api调用错误", "data": error_msg}
    
    # 检查其他可能的错误状态码
    if "code" in response_json and response_json["code"] not in [200, "success"] and response_json["code"] != 0:
        # 优先使用msg，其次使用description
        error_msg = response_json.get("msg") or response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": f"{error_msg} (状态码: {response_json['code']})"}
    
    return response_json

def flux_kontext_pro_kie(question,picture):
    url = "https://api.kie.ai/api/v1/flux/kontext/generate"
    if picture and picture!="当前用户没有传入图片，请根据用户接下来的问题生成图片":
        payload = {
        "prompt": f"{question}",
        "enableTranslation": True,
        "aspectRatio": "16:9",
        "outputFormat": "jpeg",
        "promptUpsampling": False,
        "inputImage":f"{picture}",
        "model": "flux-kontext-pro"
    }
    else:
        payload = {
            "prompt": f"{question}",
            "enableTranslation": True,
            "aspectRatio": "16:9",
            "outputFormat": "jpeg",
            "promptUpsampling": False,
            "model": "flux-kontext-pro"
        }
    headers = {
        "Authorization": f"Bearer {flux_kontext_key_kie}",
        "Content-Type": "application/json"
    }

    response = requests.post(url, json=payload, headers=headers)
    response_json=response.json()
    print(response_json)
    
    # 检查其他可能的错误状态码
    if "code" in response_json and response_json["code"] not in [200, "success"] and response_json["code"] != 0:
        # 优先使用msg，其次使用description
        error_msg = response_json.get("msg") or response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": f"{error_msg} (状态码: {response_json['code']})"}
    print(response_json)
    return response_json

def flux_kontext_max_kie(question,picture):
    url = "https://api.kie.ai/api/v1/flux/kontext/generate"
    if picture and picture!="当前用户没有传入图片，请根据用户接下来的问题生成图片":
        payload = {
        "prompt": f"{question}",
        "enableTranslation": True,
        "aspectRatio": "16:9",
        "outputFormat": "jpeg",
        "promptUpsampling": False,
        "inputImage":f"{picture}",
        "model": "flux-kontext-max"
    }
    else:
        payload = {
            "prompt": f"{question}",
            "enableTranslation": True,
            "aspectRatio": "16:9",
            "outputFormat": "jpeg",
            "promptUpsampling": False,
            "model": "flux-kontext-max"
        }
    headers = {
        "Authorization": f"Bearer {flux_kontext_key_kie}",
        "Content-Type": "application/json"
    }

    response = requests.post(url, json=payload, headers=headers)
    response_json=response.json()
    if "code" in response_json and response_json["code"] == 0 and "description" in response_json:
        error_desc = response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": error_desc}
    
    # 格式2: {'code': 401, 'msg': 'You do not have access permissions'}
    if "code" in response_json and response_json["code"] == 401 and "msg" in response_json:
        error_msg = response_json.get("msg", "未知错误")
        return {"success": False, "message": "api调用错误", "data": error_msg}
    
    # 检查其他可能的错误状态码
    if "code" in response_json and response_json["code"] not in [200, "success"] and response_json["code"] != 0:
        # 优先使用msg，其次使用description
        error_msg = response_json.get("msg") or response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": f"{error_msg} (状态码: {response_json['code']})"}
    
    # 检查返回的msg字段是否为success（针对正常响应格式）
    if "msg" in response_json and response_json["msg"] != "success" and "code" not in response_json:
        return {"success": False, "message": "api调用错误", "data": response_json['msg']}
    
    return response_json

#get flux_kontext_kie result
def get_flux_kontext_kie_result(task_id):
    url = "https://api.kie.ai/api/v1/flux/kontext/record-info"

    headers = {"Authorization": f"Bearer {flux_kontext_key_kie}"}
    params = {
        "taskId": task_id  # 替换为实际的任务ID
    }
    response = requests.get(url, headers=headers,params=params)
    response_json=response.json()
    print(response.json())
    return response_json


#veo3-kie
def veo3(question,picture,model):
    url = "https://api.kie.ai/api/v1/veo/generate"
    if picture and picture!="当前用户没有传入图片，请根据用户接下来的问题生成图片":
        payload = {
        "prompt": f"{question}",
        "imageUrls": f"{picture}",
        "model": f"veo3_{model}",
        "watermark": "MyBrand",
        "callBackUrl": "http://your-callback-url.com/complete",
        "aspectRatio": "16:9",
        "seeds": 12345,
        "enableFallback": False
    }
    else:
        payload = {
        "prompt": f"{question}",
        "model": f"veo3_{model}",
        "watermark": "MyBrand",
        "callBackUrl": "http://your-callback-url.com/complete",
        "aspectRatio": "16:9",
        "seeds": 12345,
        "enableFallback": False
    }
    headers = {
        "Authorization": f"Bearer {veo3_key}",
        "Content-Type": "application/json"
    }
    response = requests.post(url, json=payload, headers=headers)
    print(response.json())
    response_json=response.json()
    if "code" in response_json and response_json["code"] == 0 and "description" in response_json:
        error_desc = response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": error_desc}
    
    # 格式2: {'code': 401, 'msg': 'You do not have access permissions'}
    if "code" in response_json and response_json["code"] == 401 and "msg" in response_json:
        error_msg = response_json.get("msg", "未知错误")
        return {"success": False, "message": "api调用错误", "data": error_msg}
    
    # 检查其他可能的错误状态码
    if "code" in response_json and response_json["code"] not in [200, "success"] and response_json["code"] != 0:
        # 优先使用msg，其次使用description
        error_msg = response_json.get("msg") or response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": f"{error_msg} (状态码: {response_json['code']})"}
    
    # 检查返回的msg字段是否为success（针对正常响应格式）
    if "msg" in response_json and response_json["msg"] != "success" and "code" not in response_json:
        return {"success": False, "message": "api调用错误", "data": response_json['msg']}
    
    return response_json

#veo3-kie-result
def veo3_result(task_id):
    url = "https://api.kie.ai/api/v1/veo/record-info"
    headers = {"Authorization": f"Bearer {veo3_key}"}
    params = {
    "taskId": task_id  
}
    response = requests.get(url, headers=headers,params=params)
    response_json=response.json()
    print(response_json)
    if "code" in response_json and response_json["code"] == 0 and "description" in response_json:
        error_desc = response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": error_desc}
    
    # 格式2: {'code': 401, 'msg': 'You do not have access permissions'}
    if "code" in response_json and response_json["code"] == 401 and "msg" in response_json:
        error_msg = response_json.get("msg", "未知错误")
        return {"success": False, "message": "api调用错误", "data": error_msg}
    
    # 检查其他可能的错误状态码
    if "code" in response_json and response_json["code"] not in [200, "success"] and response_json["code"] != 0:
        # 优先使用msg，其次使用description
        error_msg = response_json.get("msg") or response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": f"{error_msg} (状态码: {response_json['code']})"}

    return response_json

def check_kie():
    url = "https://api.kie.ai/api/v1/chat/credit"

    headers = {"Authorization": f"Bearer {mid_journey_video}"}

    response = requests.get(url, headers=headers)
    response_json=response.json()
    print(response_json)
    quota=response_json["data"]
    return quota

def check_tuzi():
    conn = http.client.HTTPSConnection("api.tu-zi.com")
    payload = ''
    headers = {
    'Rix-Api-User': f"{tuzi_user_id}",
    'Authorization': f'Bearer {tuzi_check}'
    }
    conn.request("GET", "/api/user/self",payload, headers)
    res = conn.getresponse()
    data = res.read()
    response_json=json.loads(data.decode("utf-8"))
    print(response_json)
    total_quota=response_json["data"]["quota"]
    quota=total_quota/500000
    return quota

#google/nano-banana-edit
def nano_banana_edit(question,image):
    url = "https://api.kie.ai/api/v1/playground/createTask"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {kie_banana_key}"
    }
    if image and image!="当前用户没有传入图片，请根据用户接下来的问题生成图片":
        payload = {
        "model": "google/nano-banana-edit",
        "input": {
            "prompt": f"{question}",
            "image_urls": [
                f"{image}"
            ]
        }
    }
    else:
        payload = {
        "model": "google/nano-banana-edit",
        "input": {
            "prompt": f"{question}",
        }
    }
    response = requests.post(url, headers=headers, data=json.dumps(payload))
    response_json = response.json()
    print(response_json)   
    # 检查其他可能的错误状态码
    if "code" in response_json and response_json["code"] not in [200, "success"] and response_json["code"] != 0:
        # 优先使用msg，其次使用description
        error_msg = response_json.get("msg") or response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": f"{error_msg} (状态码: {response_json['code']})"}
    return response_json

def get_banana_task(task_id):
    url = "https://api.kie.ai/api/v1/playground/recordInfo"
    params = {"taskId": f"{task_id}"}
    headers = {"Authorization": f"Bearer {kie_banana_key}"}

    response = requests.get(url, headers=headers, params=params)
    response_json = response.json()
    print(response_json)
    if "code" in response_json and response_json["code"] not in [200, "success"] and response_json["code"] != 0:
        # 优先使用msg，其次使用description
        error_msg = response_json.get("data")
        return {"success": False, "message": "api调用错误", "data": f"{error_msg['failMsg']} (状态码: {response_json['code']})"}
    return response_json
    
def qwen_image_edit(question,image):
    url = "https://api.kie.ai/api/v1/playground/createTask"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {kie_qwen_edit_key}"
    }
    if image and image!="当前用户没有传入图片，请根据用户接下来的问题生成图片":
        payload = {
        "model": "qwen/image-edit",
        "input": {
            "prompt": f"{question}",
            "image_url": f"{image}",
            "acceleration": "none",
            "image_size": "landscape_4_3",
            "num_inference_steps": 25,
            "guidance_scale": 4,
            "sync_mode": False,
            "enable_safety_checker": True,
            "output_format": "png",
            "negative_prompt": "blurry, ugly"
        }
    }
    else:
        payload = {
        "model": "qwen/image-edit",
        "input": {
            "prompt": f"{question}",
            "acceleration": "none",
            "image_size": "landscape_4_3",
            "num_inference_steps": 25,
            "guidance_scale": 4,
            "sync_mode": False,
            "enable_safety_checker": True,
            "output_format": "png",
            "negative_prompt": "blurry, ugly"
        }
    }
    response = requests.post(url, headers=headers, data=json.dumps(payload))
    response_json = response.json()
    print(response_json)   
    # 检查其他可能的错误状态码
    if "code" in response_json and response_json["code"] not in [200, "success"] and response_json["code"] != 0:
        # 优先使用msg，其次使用description
        error_msg = response_json.get("msg") or response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": f"{error_msg} (状态码: {response_json['code']})"}
    return response_json

def get_qwen_task(task_id):
    url = "https://api.kie.ai/api/v1/playground/recordInfo"
    params = {"taskId": f"{task_id}"}
    headers = {"Authorization": f"Bearer {kie_qwen_edit_key}"}
    response = requests.get(url, headers=headers, params=params)
    response_json = response.json()
    print(response_json)
    if "code" in response_json and response_json["code"] not in [200, "success"] and response_json["code"] != 0:
        # 优先使用msg，其次使用description
        error_msg = response_json.get("msg") or response_json.get("description", "未知错误")
        return {"success": False, "message": "api调用错误", "data": f"{error_msg} (状态码: {response_json['code']})"}
    return response_json