# API平台模块数据表状态字段说明

本文档整理了api_use_data.py文件中各数据表涉及的枚举值和状态字段的含义。

## 1. Users表（用户个人信息表）

### user_status（用户状态）
- "active"：正常
- "deactivating"：注销中
- "banned"：被封禁

## 2. Order表（用户订单表）

### key_level（api令牌级别）
- 整数值：表示API令牌的级别（具体级别含义需参考业务逻辑）

## 3. ApiKeys表（加密版api密钥存储表）

### key_level（api令牌级别）
- 整数值：表示API令牌的级别（具体级别含义需参考业务逻辑）

### status（令牌状态）
- "usable"：可用
- "exhausted"：用完
- "expired"：过期
- "revoked"：撤销

## 4. UserApiActivity表（用户API活跃度）

### record_type（记录类型）
- "API_Call"：API调用
- "Recharge"：用户充值
- "Tuzi_Charged"：兔子充值

### status（调用状态）
- "success"：成功
- "failed"：失败

## 5. CardInfo表（卡密信息管理表）

### status（状态）
- "unsold"：未售出
- "sold"：已售出

### is_priority（是否优先售出）
- 0：否
- 1：是

### points（积分）
- 整数值：表示积分数量，默认为0

## 6. UserApiUseStation表（用户API调用记录表）

### status（本次调用状态）
- 字符串类型：存储调用状态信息（具体状态值需参考业务逻辑）

## 7. InviteRewards表（邀请奖励记录表）

### status（奖励状态）
- "active"：有效
- "expired"：过期
- "exhausted"：用完

### reward_quota（奖励的调用次数）
- 整数值：表示奖励的免费调用次数

## 8. UnifiedCallRecords表（统一的插件调用记录表）

### call_status（调用状态）
- "success"：成功
- "failed"：失败
- "processing"：处理中

### pay_price（支付金额）
- 数值类型：表示支付的金额

### cost_price（成本价格）
- 数值类型：表示调用的成本价格

## 9. Return类（返回结果类）

### success（操作是否成功）
- true：操作成功
- false：操作失败

---

**注意事项：**
1. 所有枚举值都区分大小写
2. 整数类型的状态字段具体含义需要结合业务逻辑确定
3. 布尔类型字段：0表示false，1表示true
4. 时间字段统一使用DateTime类型存储
5. 加密字段存储的是加密后的数据，需要解密后使用