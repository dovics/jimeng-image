# 即梦 API 文档

## 服务标识

- req_key: `jimeng_t2i_v40`

## 提交任务

### 请求参数

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| req_key | string | 是 | 取固定值: `jimeng_t2i_v40` |
| prompt | string | 是 | 图片描述，最长 800 字符 |
| width | int | 否 | 生成图片宽度，需同时传 height |
| height | int | 否 | 生成图片高度，需同时传 width |
| force_single | bool | 否 | 是否强制生成单图，默认 true |
| scale | float | 否 | 文本影响程度，0-1，默认 0.5 |

### 可选尺寸

- 1024x1024 (1:1)
- 2048x2048 (1:1)
- 2304x1728 (4:3)
- 2496x1664 (3:2)
- 2560x1440 (16:9)
- 4096x4096 (1:1)

## 查询任务

### 返回状态

- `in_queue`: 任务已提交
- `generating`: 处理中
- `done`: 处理完成
- `not_found`: 任务未找到
- `expired`: 任务已过期

## 错误码

| code | 消息 | 说明 |
|------|------|------|
| 10000 | Success | 成功 |
| 50411 | Pre Img Risk Not Pass | 输入图片审核未通过 |
| 50412 | Text Risk Not Pass | 输入文本审核未通过 |
| 50512 | Post Text Risk Not Pass | 输出文本审核未通过 |
| 50429 | Request Has Reached API Limit | QPS 超限 |
| 50500 | Internal Error | 内部错误 |
