# 头盔检测

基于 YOLO 的本地头盔检测 Web 项目，支持电脑摄像头实时检测、图片上传识别、视频上传识别，并自动保存识别结果和检测记录。

当前模型类别：

```text
0: helmet
1: no_helmet
```

识别逻辑：

- `helmet`：已佩戴头盔
- `no_helmet`：未佩戴头盔，标红并记录

## 功能

- 浏览器打开电脑摄像头进行实时检测
- 实时显示 `helmet / no_helmet` 检测框
- 上传图片并生成带检测框的结果图
- 上传视频并生成带检测框的结果视频
- 保存图片、视频识别记录
- 保存检测日志和结果文件
- 支持 YOLO `.pt` 模型
- 支持本地运行，不依赖云服务

## 页面

Web 页面包含四个功能区：

- 实时检测
- 图片识别
- 视频识别
- 识别记录

未打开摄像头、未上传图片、未上传视频、暂无记录时，页面会显示完整的空状态提示。

## 项目结构

```text
helmet-detection/
  configs/
    app.yaml
  data/
    uploads/
    results/
    captures/
    logs/
  docs/
  models/
    raw/
      helmet.pt
  scripts/
    run_web.py
    run_camera_demo.py
  src/
    ppe_detection/
    web_app/
      main.py
      services/
      static/
  tests/
  requirements.txt
```

## 环境准备

建议使用独立 Conda 环境：

```powershell
conda create -n ppe-yolo python=3.9 -y
conda activate ppe-yolo
```

安装依赖：

```powershell
python -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn
```

## 模型准备

将头盔检测模型放到：

```text
models/raw/helmet.pt
```

确认模型标签：

```powershell
python -c "from ultralytics import YOLO; m=YOLO('models/raw/helmet.pt'); print(m.names)"
```

期望输出：

```text
{0: 'helmet', 1: 'no_helmet'}
```

如果模型文件名不同，修改 [configs/app.yaml](configs/app.yaml)：

```yaml
model:
  path: models/raw/helmet.pt
```

## 启动 Web 项目

```powershell
python scripts/run_web.py
```

浏览器访问：

```text
http://127.0.0.1:8000
```

## 使用方式

### 实时检测

1. 打开 Web 页面。
2. 点击“打开摄像头”。
3. 允许浏览器访问摄像头。
4. 页面会实时显示检测框。
5. 检测到 `no_helmet` 时会显示红色告警。

### 图片识别

1. 切换到“图片识别”。
2. 选择本地图片。
3. 点击“开始识别”。
4. 页面展示识别结果图。
5. 结果图片保存到：

```text
data/results/images/
```

### 视频识别

1. 切换到“视频识别”。
2. 选择本地视频。
3. 点击“开始识别”。
4. 等待处理完成。
5. 页面展示结果视频。
6. 结果视频保存到：

```text
data/results/videos/
```

### 识别记录

图片和视频识别完成后，会写入：

```text
data/results/records.jsonl
```

前端“识别记录”页面会读取最近记录。

## 配置说明

主要配置文件：

```text
configs/app.yaml
```

当前核心配置：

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
```

如果识别过于敏感，可以适当提高：

```yaml
confidence: 0.5
```

## 命令行 Demo

除了 Web 页面，也保留了摄像头命令行 Demo：

```powershell
python scripts/run_camera_demo.py --model models/raw/helmet.pt
```

如果默认摄像头打不开：

```powershell
python scripts/run_camera_demo.py --model models/raw/helmet.pt --source 1
```

调试模型原始输出：

```powershell
python scripts/run_camera_demo.py --model models/raw/helmet.pt --debug
```

## 测试

```powershell
python -m unittest discover -s tests
python -m compileall src scripts tests
```

## 注意事项

- `models/raw/*.pt` 默认不会提交到 GitHub，避免上传大模型文件。
- `data/uploads/` 和 `data/results/` 默认不会提交到 GitHub，避免上传用户数据和识别结果。
- 浏览器摄像头需要在 `http://127.0.0.1:8000` 或可信环境下使用。
- 如果电脑摄像头识别效果和无人机部署效果不同，通常是视角、距离、光照和数据分布差异导致，需要补充电脑摄像头场景样本再训练。

## 推荐仓库名

```text
helmet-detection
```

或者：

```text
yolo-helmet-detection
```
