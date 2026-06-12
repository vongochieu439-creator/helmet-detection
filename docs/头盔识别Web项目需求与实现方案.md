# 头盔检测 Web 项目需求与实现方案

## 1. 项目目标

将当前的头盔识别脚本升级为一个完整的 Web 项目。

项目支持三种识别方式：

1. 实时摄像头识别：在网页中打开电脑摄像头，实时检测画面中人员是否佩戴头盔。
2. 图片上传识别：上传本地图片，识别后保存带检测框的结果图片。
3. 视频上传识别：上传本地视频，逐帧识别后保存带检测框的结果视频和检测日志。

当前模型类别为：

```yaml
names:
  0: helmet
  1: no_helmet
```

业务规则：

- 识别到 `helmet`：表示已佩戴头盔。
- 识别到 `no_helmet`：表示未佩戴头盔，需要告警或记录。
- 实时摄像头模式重点是实时提示。
- 图片和视频上传模式重点是保存识别结果。

## 2. 项目定位

这是一个本地运行的安全帽识别系统原型。

第一版不做复杂权限、账号、数据库后台和云端部署，优先实现完整可用链路：

- 前端页面。
- 摄像头实时检测。
- 图片上传检测。
- 视频上传检测。
- 结果文件保存。
- 检测记录保存。
- 后端 API 服务。

后续可扩展为工地安全生产 AI 识别平台。

## 3. 功能需求

### 3.1 首页 / 主页面

页面包含三个主要功能区：

- 实时检测。
- 图片识别。
- 视频识别。

推荐使用顶部 Tab 切换：

```text
[实时检测] [图片识别] [视频识别] [识别记录]
```

### 3.2 实时摄像头识别

用户操作流程：

1. 打开网页。
2. 点击“打开摄像头”。
3. 浏览器请求摄像头权限。
4. 页面显示摄像头画面。
5. 前端按固定频率抽帧发送给后端。
6. 后端使用 YOLO 模型识别。
7. 前端显示带检测框的结果画面。
8. 如果识别到 `no_helmet`，页面显示未戴头盔告警。

实时模式要求：

- 支持启动和停止摄像头。
- 支持实时显示 FPS 或检测耗时。
- 支持显示当前检测状态。
- 支持显示最近一次检测结果。
- 支持未戴头盔红色告警。
- 不强制保存每一帧结果，避免磁盘快速膨胀。
- 可选保存违规截图。

实时模式推荐策略：

- 前端摄像头保持流畅显示。
- 每隔 300ms 到 800ms 抽一帧发送给后端识别。
- 后端返回检测框和告警状态。
- 前端在 canvas 上叠加检测框。

这样比后端直接推视频流更简单，也更适合本地项目。

### 3.3 图片上传识别

用户操作流程：

1. 选择一张本地图片。
2. 点击“开始识别”。
3. 后端保存原图。
4. 后端进行 YOLO 推理。
5. 后端生成带检测框的结果图片。
6. 前端展示识别后的图片。
7. 保存本次识别记录。

图片模式输出：

- 原始图片。
- 结果图片。
- 检测 JSON。
- 是否存在未戴头盔。

### 3.4 视频上传识别

用户操作流程：

1. 选择一个本地视频。
2. 点击“开始识别”。
3. 后端保存原视频。
4. 后端逐帧检测。
5. 后端生成带检测框的结果视频。
6. 后端生成检测日志。
7. 前端展示处理进度。
8. 处理完成后前端提供结果视频播放或下载。

视频模式输出：

- 原始视频。
- 结果视频。
- 检测日志 JSONL。
- 违规截图，可选。
- 汇总信息。

视频汇总信息示例：

```json
{
  "total_frames": 1200,
  "processed_frames": 1200,
  "helmet_count": 340,
  "no_helmet_count": 57,
  "has_violation": true,
  "result_video": "data/results/videos/xxx_result.mp4"
}
```

### 3.5 识别记录

第一版可以用文件记录，不一定上数据库。

记录内容：

- 任务 ID。
- 任务类型：实时截图 / 图片 / 视频。
- 上传文件路径。
- 结果文件路径。
- 检测时间。
- 是否存在未戴头盔。
- 检测数量。
- 处理耗时。

建议保存为：

```text
data/results/records.jsonl
```

后续如果要做完整后台，再迁移到 SQLite。

## 4. 技术方案

### 4.1 推荐技术栈

| 模块 | 技术 |
| --- | --- |
| 后端服务 | FastAPI |
| 前端页面 | HTML + CSS + JavaScript |
| 摄像头调用 | Browser MediaDevices API |
| 画面叠框 | Canvas |
| 模型推理 | Ultralytics YOLO |
| 图像处理 | OpenCV |
| 配置文件 | YAML |
| 结果存储 | 本地文件 |
| 任务记录 | JSONL |

第一版不引入 React / Vue，使用原生前端即可，减少环境复杂度。

### 4.2 总体架构

```text
浏览器前端
  |
  |-- 摄像头画面 getUserMedia
  |-- 图片上传
  |-- 视频上传
  |
  v
FastAPI 后端
  |
  |-- /api/realtime/detect
  |-- /api/images/detect
  |-- /api/videos/detect
  |-- /api/records
  |
  v
YOLO 推理模块
  |
  |-- helmet
  |-- no_helmet
  |
  v
结果保存
  |
  |-- data/uploads/
  |-- data/results/images/
  |-- data/results/videos/
  |-- data/results/logs/
  |-- data/results/records.jsonl
```

## 5. 推荐项目目录

在当前项目基础上扩展：

```text
drone-yolo-deployment/
  README.md
  requirements.txt
  configs/
    app.yaml
  docs/
    头盔识别Web项目需求与实现方案.md
  models/
    raw/
      helmet.pt
  data/
    uploads/
      images/
      videos/
    results/
      images/
      videos/
      logs/
      captures/
      records.jsonl
  src/
    ppe_detection/
      config.py
      detector.py
      rules.py
      visualization.py
      events.py
    web_app/
      main.py
      schemas.py
      storage.py
      services/
        image_service.py
        video_service.py
        realtime_service.py
      static/
        index.html
        styles.css
        app.js
  scripts/
    run_camera_demo.py
    run_web.py
  tests/
```

## 6. 后端 API 设计

### 6.1 健康检查

```http
GET /api/health
```

返回：

```json
{
  "status": "ok",
  "model_loaded": true,
  "model_path": "models/raw/helmet.pt"
}
```

### 6.2 实时单帧检测

```http
POST /api/realtime/detect
Content-Type: multipart/form-data
```

请求：

- `frame`: 图片帧，前端从 canvas 导出。

返回：

```json
{
  "detections": [
    {
      "class_id": 1,
      "class_name": "no_helmet",
      "confidence": 0.86,
      "bbox": [120, 80, 260, 310]
    }
  ],
  "has_no_helmet": true,
  "latency_ms": 42
}
```

说明：

- 实时接口只返回检测数据。
- 前端自己在 canvas 上画框。
- 默认不保存图片。
- 如果后续需要违规截图，可增加 `save_violation=true` 参数。

### 6.3 图片上传识别

```http
POST /api/images/detect
Content-Type: multipart/form-data
```

请求：

- `file`: 图片文件。

返回：

```json
{
  "task_id": "img_20260612_150000_001",
  "has_no_helmet": true,
  "detections": [],
  "original_path": "data/uploads/images/xxx.jpg",
  "result_path": "data/results/images/xxx_result.jpg",
  "result_url": "/results/images/xxx_result.jpg"
}
```

### 6.4 视频上传识别

```http
POST /api/videos/detect
Content-Type: multipart/form-data
```

请求：

- `file`: 视频文件。

返回：

```json
{
  "task_id": "vid_20260612_150500_001",
  "status": "finished",
  "has_no_helmet": true,
  "total_frames": 1200,
  "processed_frames": 1200,
  "result_path": "data/results/videos/xxx_result.mp4",
  "result_url": "/results/videos/xxx_result.mp4",
  "log_path": "data/results/logs/xxx.jsonl"
}
```

第一版可以使用同步处理。视频较大时页面等待会比较久，但实现简单。

第二版再改成异步任务：

```http
POST /api/videos/tasks
GET /api/videos/tasks/{task_id}
```

### 6.5 识别记录

```http
GET /api/records
```

返回最近识别记录：

```json
{
  "records": [
    {
      "task_id": "img_20260612_150000_001",
      "task_type": "image",
      "has_no_helmet": true,
      "created_at": "2026-06-12T15:00:00+08:00",
      "result_url": "/results/images/xxx_result.jpg"
    }
  ]
}
```

## 7. 前端页面设计

### 7.1 实时检测页面

页面元素：

- 打开摄像头按钮。
- 停止摄像头按钮。
- 摄像头原始画面。
- Canvas 检测叠加层。
- 当前状态标签。
- 最近检测结果。
- 未戴头盔告警区域。

交互：

- 点击打开摄像头后调用 `navigator.mediaDevices.getUserMedia`。
- 使用 `video` 元素播放摄像头。
- 定时将 video 当前帧绘制到隐藏 canvas。
- 将 canvas 图片发送到 `/api/realtime/detect`。
- 根据返回的 bbox 在显示 canvas 上画框。

颜色规范：

- `helmet`：绿色框。
- `no_helmet`：红色框。
- 普通文字：深灰。
- 告警状态：红色。

### 7.2 图片识别页面

页面元素：

- 图片上传控件。
- 原图预览。
- 开始识别按钮。
- 结果图片展示。
- 检测结果列表。

交互：

- 上传图片后先本地预览。
- 点击识别后调用 `/api/images/detect`。
- 后端返回结果图片 URL。
- 页面显示结果图片和检测明细。

### 7.3 视频识别页面

页面元素：

- 视频上传控件。
- 原视频预览。
- 开始识别按钮。
- 处理状态。
- 结果视频播放。
- 下载结果按钮。

交互：

- 上传视频后显示文件名和大小。
- 点击识别后调用 `/api/videos/detect`。
- 后端处理完成后返回结果视频 URL。
- 页面播放结果视频。

### 7.4 识别记录页面

页面元素：

- 记录列表。
- 任务类型。
- 时间。
- 是否有未戴头盔。
- 查看结果按钮。

第一版只展示最近若干条记录即可。

## 8. 结果保存规范

### 8.1 上传文件

```text
data/uploads/images/
data/uploads/videos/
```

文件命名：

```text
image_YYYYMMDD_HHMMSS_xxxxxx.jpg
video_YYYYMMDD_HHMMSS_xxxxxx.mp4
```

### 8.2 结果文件

```text
data/results/images/
data/results/videos/
```

文件命名：

```text
image_YYYYMMDD_HHMMSS_xxxxxx_result.jpg
video_YYYYMMDD_HHMMSS_xxxxxx_result.mp4
```

### 8.3 检测日志

```text
data/results/logs/
```

图片检测日志：

```json
{
  "task_id": "img_20260612_150000_001",
  "task_type": "image",
  "detections": []
}
```

视频检测日志采用 JSONL，每一行表示一帧或一个事件：

```json
{"frame_index": 25, "timestamp_ms": 833, "detections": [{"class_name": "no_helmet", "confidence": 0.86, "bbox": [120, 80, 260, 310]}]}
```

## 9. 模型和配置

当前默认模型建议：

```text
models/raw/helmet.pt
```

配置文件：

```yaml
model:
  path: models/raw/helmet.pt
  confidence: 0.35
  iou: 0.45
  imgsz: 640

rules:
  enable_person_checks: false
  require_helmet: true
  require_vest: false
  helmet_classes:
    - helmet
  no_helmet_classes:
    - no_helmet
  vest_classes: []
  no_vest_classes: []
```

如果出现“没戴头盔却识别为 helmet”，优先检查：

- 摄像头视角是否和训练数据差异太大。
- 光照是否过暗或过曝。
- 置信度阈值是否过低。
- 模型是否在近距离人脸/头部场景上训练不足。
- 是否需要收集电脑摄像头样本进行补充训练。

## 10. 第一版实现边界

第一版要做：

- FastAPI 后端服务。
- 单页面前端。
- 实时摄像头检测。
- 图片上传检测并保存结果。
- 视频上传检测并保存结果。
- 识别记录 JSONL。
- 使用当前 `helmet.pt` 模型。

第一版不做：

- 用户登录。
- 权限管理。
- 数据库。
- 多模型在线切换。
- GPU / TensorRT 优化。
- 复杂异步任务队列。
- 云端部署。

## 11. 开发步骤

### M1：后端基础服务

- 增加 FastAPI。
- 加载配置和 YOLO 模型。
- 提供 `/api/health`。
- 提供静态文件服务。

验收：

- 浏览器可以打开首页。
- 健康检查能返回模型状态。

### M2：图片上传识别

- 实现图片上传。
- 保存原图。
- 推理并绘制检测框。
- 保存结果图。
- 返回结果 URL。

验收：

- 上传图片后页面能显示检测结果。
- 本地 `data/results/images/` 有结果图片。

### M3：实时摄像头识别

- 前端打开摄像头。
- 前端定时抽帧。
- 后端单帧检测。
- 前端 Canvas 叠框。
- 未戴头盔实时告警。

验收：

- 页面能打开摄像头。
- 能实时显示 `helmet` / `no_helmet` 框。
- 检测到 `no_helmet` 时页面有明显提示。

### M4：视频上传识别

- 实现视频上传。
- OpenCV 逐帧读取。
- YOLO 推理。
- 绘制结果帧。
- 写出结果视频。
- 保存检测日志。

验收：

- 上传视频后生成结果视频。
- 页面可播放结果视频。
- 本地有结果日志。

### M5：识别记录

- 每次图片/视频识别写入 `records.jsonl`。
- 前端展示最近记录。

验收：

- 页面能看到最近识别任务。
- 点击记录可查看结果文件。

## 12. 运行方式规划

安装依赖：

```powershell
pip install -r requirements.txt
```

启动 Web 服务：

```powershell
python scripts/run_web.py
```

浏览器访问：

```text
http://127.0.0.1:8000
```

## 13. 后续优化方向

- 摄像头实时识别改成 WebSocket，减少请求开销。
- 视频识别改成后台异步任务，支持进度条。
- 增加模型选择功能。
- 增加置信度阈值页面配置。
- 增加违规截图保存策略。
- 增加 SQLite 数据库。
- 增加统计图表。
- 增加 ONNX / TensorRT 推理加速。
- 用电脑摄像头采集误检样本，补充训练数据。
