# API 接口文档

## 基础信息

- **基础URL**: `https://your-domain.com`
- **协议**: HTTPS
- **认证方式**: API Key
- **请求格式**: form-data 或 JSON
- **响应格式**: JSON

## 通用响应格式

所有接口都遵循统一的响应格式：

```json
{
    "success": true/false,
    "message": "响应消息",
    "data": {
        // 具体数据内容
    }
}
```

## 接口列表

### 4. Flux Kontext 图像生成

**接口地址**: `POST /flux_kontext_api_call`

**描述**: 调用Flux Kontext插件生成图像

**请求参数**:
- `plug` (string, required): 插件名称，固定值 "flux_kontext"
- `model` (string, required): 模型名称 ("pro" 或 "max")
- `api_key` (string, required): 有效的API密钥
- `question` (string, required): 图像生成提示词
- `picture` (string, optional): 参考图片URL

**请求示例**:
```python
import requests

url = "https://your-domain.com/flux_kontext_api_call"
data = {
    "plug": "flux_kontext",
    "model": "pro",
    "api_key": "your_api_key",
    "question": "一只可爱的小猫在花园里玩耍",
    "picture": "https://example.com/reference.jpg"
}

response = requests.post(url, data=data)
print(response.json())
```

**响应示例**:
```json
{
    "success": true,
    "message": "调用成功",
    "data": {
        "message": "正在生成中，请稍后输入任务id查看结果，任务ID：",
        "result": "task_id_12345"
    }
}
```

---

### 5. Mid Journey 图像/视频生成

**接口地址**: `POST /Mid_journey_api_call`

**描述**: 调用Mid Journey插件生成图像或视频

**请求参数**:
- `plug` (string, required): 插件名称，固定值 "Mid_journey"
- `model` (string, required): 模型名称 ("image" 或 "video")
- `api_key` (string, required): 有效的API密钥
- `question` (string, required): 生成提示词
- `picture` (string, optional): 参考图片URL

**请求示例**:
```python
import requests

url = "https://your-domain.com/Mid_journey_api_call"
data = {
    "plug": "Mid_journey",
    "model": "image",
    "api_key": "your_api_key",
    "question": "一个未来科技城市的概念图"
}

response = requests.post(url, data=data)
print(response.json())
```

**响应示例**:
```json
{
    "success": true,
    "message": "调用成功",
    "data": {
        "message": "正在生成中，请稍后输入任务id查看结果，任务ID：",
        "result": "task_id_67890"
    }
}
```

---

### 6. Veo3 视频生成

**接口地址**: `POST /veo3_api_call`

**描述**: 调用Veo3插件生成视频

**请求参数**:
- `plug` (string, required): 插件名称，固定值 "veo3"
- `model` (string, required): 模型名称，固定值 "Fast"
- `api_key` (string, required): 有效的API密钥
- `question` (string, required): 视频生成提示词
- `picture` (string, optional): 参考图片URL

**请求示例**:
```python
import requests

url = "https://your-domain.com/veo3_api_call"
data = {
    "plug": "veo3",
    "model": "Fast",
    "api_key": "your_api_key",
    "question": "一只小鸟在天空中自由飞翔的视频"
}

response = requests.post(url, data=data)
print(response.json())
```

**响应示例**:
```json
{
    "success": true,
    "message": "调用成功",
    "data": {
        "message": "正在生成中，请稍后输入任务id查看结果，任务ID：",
        "result": "task_id_11111"
    }
}
```

---

### 7. 获取Flux Kontext任务结果

**接口地址**: `GET /flux_kontext`

**描述**: 根据任务ID获取Flux Kontext生成结果

**请求参数**:
- `task_id` (string, required): 任务ID

**请求示例**:
```python
import requests

url = "https://your-domain.com/flux_kontext"
params = {"task_id": "task_id_12345"}

response = requests.get(url, params=params)
print(response.json())
```

**响应示例**:
```json
{
    "success": true,
    "message": "查询成功",
    "data": {
        "result": {
            "code": 200,
            "data": {
                "image_url": "https://example.com/generated_image.jpg",
                "status": "completed"
            }
        }
    }
}
```

---

### 8. 获取Veo3任务结果

**接口地址**: `GET /veo3_kontext`

**描述**: 根据任务ID获取Veo3视频生成结果

**请求参数**:
- `task_id` (string, required): 任务ID

**请求示例**:
```python
import requests

url = "https://your-domain.com/veo3_kontext"
params = {"task_id": "task_id_11111"}

response = requests.get(url, params=params)
print(response.json())
```

**响应示例**:
```json
{
    "success": true,
    "message": "查询成功",
    "data": {
        "result": {
            "video_url": "https://example.com/generated_video.mp4",
            "status": "completed",
            "duration": 30
        }
    }
}
```

---

### 9. 获取Mid Journey任务结果

**接口地址**: `GET /mid_jouney_kontext`

**描述**: 根据任务ID获取Mid Journey生成结果

**请求参数**:
- `task_id` (string, required): 任务ID

**请求示例**:
```python
import requests

url = "https://your-domain.com/mid_jouney_kontext"
params = {"task_id": "task_id_67890"}

response = requests.get(url, params=params)
print(response.json())
```

**响应示例**:
```json
{
    "success": true,
    "message": "查询成功",
    "data": {
        "result": {
            "code": 200,
            "data": {
                "image_url": "https://example.com/midjourney_image.jpg",
                "status": "completed"
            }
        }
    }
}
```

---


## API密钥验证说明

所有需要API密钥的接口都会进行以下验证：

1. **密钥存在性验证**: 检查API密钥是否在 `api_keys` 表中存在
2. **密钥有效性验证**: 检查API密钥是否处于激活状态
3. **余额验证**: 检查以下两种余额来源：
   - **奖励余额**: `api_keys` 表中的奖励额度
   - **预付费余额**: `users` 表中的用户余额
4. **使用优先级**: 优先使用奖励余额，奖励余额不足时使用预付费余额

## 错误码说明

| 错误码 | 说明 |
|--------|------|
| 400 | 请求参数错误 |
| 401 | API密钥无效或未提供 |
| 403 | 余额不足或权限不足 |
| 404 | 资源不存在 |
| 415 | 不支持的媒体类型 |
| 500 | 服务器内部错误 |

## 使用注意事项

1. **API密钥安全**: 请妥善保管您的API密钥，不要在客户端代码中暴露
2. **请求频率**: 建议控制请求频率，避免过于频繁的调用
3. **任务查询**: 异步任务需要通过对应的结果查询接口获取结果
4. **余额管理**: 请及时关注账户余额，确保服务正常使用
5. **HTTPS**: 所有请求必须使用HTTPS协议

## 联系支持

如有问题，请联系技术支持团队。