const state = {
  stream: null,
  detectTimer: null,
  detecting: false,
};

const tabs = document.querySelectorAll(".tab");
const views = document.querySelectorAll(".view");

const modelStatus = document.querySelector("#modelStatus");
const cameraStage = document.querySelector("#cameraStage");
const cameraVideo = document.querySelector("#cameraVideo");
const overlayCanvas = document.querySelector("#overlayCanvas");
const captureCanvas = document.querySelector("#captureCanvas");
const realtimeStatus = document.querySelector("#realtimeStatus");
const helmetSignal = document.querySelector("#helmetSignal");
const latencyValue = document.querySelector("#latencyValue");
const detectionCount = document.querySelector("#detectionCount");
const lastClasses = document.querySelector("#lastClasses");

const imageInput = document.querySelector("#imageInput");
const imagePreviewCard = document.querySelector("#imagePreviewCard");
const imageResultCard = document.querySelector("#imageResultCard");
const imagePreview = document.querySelector("#imagePreview");
const imageResult = document.querySelector("#imageResult");
const imageStatus = document.querySelector("#imageStatus");
const imageSummary = document.querySelector("#imageSummary");

const videoInput = document.querySelector("#videoInput");
const videoPreviewCard = document.querySelector("#videoPreviewCard");
const videoResultCard = document.querySelector("#videoResultCard");
const videoPreview = document.querySelector("#videoPreview");
const videoResult = document.querySelector("#videoResult");
const videoStatus = document.querySelector("#videoStatus");
const videoSummary = document.querySelector("#videoSummary");
const recordsList = document.querySelector("#recordsList");
const recordsStatus = document.querySelector("#recordsStatus");

tabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    tabs.forEach((item) => item.classList.remove("active"));
    views.forEach((item) => item.classList.remove("active"));
    tab.classList.add("active");
    document.querySelector(`#view-${tab.dataset.view}`).classList.add("active");
    if (tab.dataset.view === "records") {
      loadRecords();
    }
  });
});

document.querySelector("#startCameraBtn").addEventListener("click", startCamera);
document.querySelector("#stopCameraBtn").addEventListener("click", stopCamera);
document.querySelector("#detectImageBtn").addEventListener("click", detectImage);
document.querySelector("#detectVideoBtn").addEventListener("click", detectVideo);
document.querySelector("#refreshRecordsBtn").addEventListener("click", loadRecords);

imageInput.addEventListener("change", () => {
  const file = imageInput.files[0];
  imagePreview.src = file ? URL.createObjectURL(file) : "";
  imagePreviewCard.classList.toggle("has-media", Boolean(file));
  imageResultCard.classList.remove("has-media");
  imageResult.src = "";
  imageSummary.innerHTML = file ? '<span class="pill">图片已选择</span><span class="pill">点击开始识别生成结果</span>' : defaultImageSummary();
  imageStatus.textContent = file ? file.name : "等待上传图片";
});

videoInput.addEventListener("change", () => {
  const file = videoInput.files[0];
  videoPreview.src = file ? URL.createObjectURL(file) : "";
  videoPreviewCard.classList.toggle("has-media", Boolean(file));
  videoResultCard.classList.remove("has-media");
  videoResult.src = "";
  videoSummary.innerHTML = file ? '<span class="pill">视频已选择</span><span class="pill">处理时间取决于视频长度</span>' : defaultVideoSummary();
  videoStatus.textContent = file ? file.name : "等待上传视频";
});

async function loadHealth() {
  try {
    const health = await fetchJson("/api/health");
    modelStatus.textContent = health.model_loaded ? `模型已加载：${health.model_path}` : "模型加载失败";
    if (!health.model_loaded && health.model_error) {
      modelStatus.title = health.model_error;
    }
  } catch (error) {
    modelStatus.textContent = "服务不可用";
  }
}

async function startCamera() {
  stopCamera();
  try {
    state.stream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 1280 }, height: { ideal: 720 } },
      audio: false,
    });
    cameraVideo.srcObject = state.stream;
    await cameraVideo.play();
    cameraStage.classList.add("has-stream");
    resizeCanvases();
    realtimeStatus.textContent = "摄像头运行中";
    state.detectTimer = window.setInterval(detectCurrentFrame, 550);
  } catch (error) {
    realtimeStatus.textContent = `摄像头打开失败：${error.message}`;
  }
}

function stopCamera() {
  if (state.detectTimer) {
    window.clearInterval(state.detectTimer);
    state.detectTimer = null;
  }
  if (state.stream) {
    state.stream.getTracks().forEach((track) => track.stop());
    state.stream = null;
  }
  cameraVideo.srcObject = null;
  cameraStage.classList.remove("has-stream");
  clearOverlay();
  setRealtimeIdle();
  realtimeStatus.textContent = "摄像头未启动";
}

function resizeCanvases() {
  const width = cameraVideo.videoWidth || 1280;
  const height = cameraVideo.videoHeight || 720;
  overlayCanvas.width = width;
  overlayCanvas.height = height;
  captureCanvas.width = width;
  captureCanvas.height = height;
}

async function detectCurrentFrame() {
  if (!state.stream || state.detecting || !cameraVideo.videoWidth) {
    return;
  }
  state.detecting = true;
  resizeCanvases();
  const context = captureCanvas.getContext("2d");
  context.drawImage(cameraVideo, 0, 0, captureCanvas.width, captureCanvas.height);
  try {
    const blob = await canvasToBlob(captureCanvas);
    const form = new FormData();
    form.append("frame", blob, "frame.jpg");
    const result = await postForm("/api/realtime/detect", form);
    drawDetections(result.detections || []);
    updateRealtimeState(result.detections || [], result.has_no_helmet, `${result.latency_ms} ms`);
    realtimeStatus.textContent = "实时检测中";
  } catch (error) {
    realtimeStatus.textContent = `检测失败：${error.message}`;
  } finally {
    state.detecting = false;
  }
}

async function detectImage() {
  const file = imageInput.files[0];
  if (!file) {
    imageStatus.textContent = "请选择图片";
    return;
  }
  imageStatus.textContent = "图片识别中";
  imageSummary.innerHTML = "";
  const form = new FormData();
  form.append("file", file);
  try {
    const result = await postForm("/api/images/detect", form);
    imageResult.src = withCacheBust(result.result_url);
    imageResultCard.classList.add("has-media");
    imageStatus.textContent = "图片识别完成";
    imageSummary.innerHTML = summaryPills(result);
    loadRecords();
  } catch (error) {
    imageStatus.textContent = `图片识别失败：${error.message}`;
  }
}

async function detectVideo() {
  const file = videoInput.files[0];
  if (!file) {
    videoStatus.textContent = "请选择视频";
    return;
  }
  videoStatus.textContent = "视频处理中";
  videoSummary.innerHTML = "";
  const form = new FormData();
  form.append("file", file);
  try {
    const result = await postForm("/api/videos/detect", form);
    videoResult.src = withCacheBust(result.result_url);
    videoResultCard.classList.add("has-media");
    videoStatus.textContent = "视频识别完成";
    videoSummary.innerHTML = summaryPills(result);
    loadRecords();
  } catch (error) {
    videoStatus.textContent = `视频识别失败：${error.message}`;
  }
}

async function loadRecords() {
  try {
    const data = await fetchJson("/api/records");
    const records = data.records || [];
    recordsStatus.textContent = `共 ${records.length} 条`;
    recordsList.innerHTML = records.length ? records.map(recordTemplate).join("") : emptyRecords();
  } catch (error) {
    recordsStatus.textContent = `读取失败：${error.message}`;
  }
}

function drawDetections(detections) {
  const ctx = overlayCanvas.getContext("2d");
  ctx.clearRect(0, 0, overlayCanvas.width, overlayCanvas.height);
  ctx.lineWidth = 3;
  ctx.font = "16px Microsoft YaHei, Segoe UI, sans-serif";
  detections.forEach((item) => {
    const [x1, y1, x2, y2] = item.bbox;
    const alert = item.class_name === "no_helmet";
    const color = alert ? "#dc2626" : "#16a34a";
    const label = `${item.class_name} ${Number(item.confidence).toFixed(2)}`;
    ctx.strokeStyle = color;
    ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
    const textWidth = ctx.measureText(label).width + 12;
    ctx.fillStyle = color;
    ctx.fillRect(x1, Math.max(0, y1 - 28), textWidth, 24);
    ctx.fillStyle = "#fff";
    ctx.fillText(label, x1 + 6, Math.max(18, y1 - 10));
  });
}

function updateRealtimeState(detections, hasNoHelmet, latency) {
  detectionCount.textContent = String(detections.length);
  latencyValue.textContent = latency;
  lastClasses.textContent = detections.length ? [...new Set(detections.map((item) => item.class_name))].join(", ") : "-";
  helmetSignal.classList.remove("ok", "alert", "idle");
  if (!detections.length) {
    helmetSignal.textContent = "未检测到目标";
    helmetSignal.classList.add("idle");
    return;
  }
  if (hasNoHelmet) {
    helmetSignal.textContent = "未戴头盔";
    helmetSignal.classList.add("alert");
  } else {
    helmetSignal.textContent = "已戴头盔";
    helmetSignal.classList.add("ok");
  }
}

function setRealtimeIdle() {
  detectionCount.textContent = "-";
  latencyValue.textContent = "-";
  lastClasses.textContent = "-";
  helmetSignal.classList.remove("ok", "alert");
  helmetSignal.classList.add("idle");
  helmetSignal.textContent = "等待摄像头";
}

function clearOverlay() {
  const ctx = overlayCanvas.getContext("2d");
  ctx.clearRect(0, 0, overlayCanvas.width, overlayCanvas.height);
}

function canvasToBlob(canvas) {
  return new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.86));
}

async function fetchJson(url) {
  const response = await fetch(url);
  return parseResponse(response);
}

async function postForm(url, form) {
  const response = await fetch(url, { method: "POST", body: form });
  return parseResponse(response);
}

async function parseResponse(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || response.statusText);
  }
  return data;
}

function summaryPills(result) {
  const counts = result.counts || {};
  const countHtml = Object.keys(counts).length
    ? Object.entries(counts).map(([name, count]) => `<span class="pill">${escapeHtml(name)}：${count}</span>`).join("")
    : '<span class="pill">未检测到目标</span>';
  const status = result.has_no_helmet
    ? '<span class="pill alert">存在未戴头盔</span>'
    : '<span class="pill ok">未发现未戴头盔</span>';
  const time = result.latency_ms ? `<span class="pill">耗时：${Math.round(result.latency_ms)} ms</span>` : "";
  return `${status}${countHtml}${time}`;
}

function recordTemplate(record) {
  const status = record.has_no_helmet ? '<span class="pill alert">违规</span>' : '<span class="pill ok">正常</span>';
  const type = record.task_type === "video" ? "视频" : "图片";
  const resultLink = record.result_url ? `<a href="${record.result_url}" target="_blank" rel="noreferrer">查看结果</a>` : "-";
  return `
    <div class="record-row">
      <div>${type}</div>
      <div>${escapeHtml(record.created_at || record.task_id)}</div>
      <div>${status}</div>
      <div>${resultLink}</div>
    </div>
  `;
}

function emptyRecords() {
  return `
    <div class="records-empty">
      <div class="empty-icon">≡</div>
      <h3>暂无识别记录</h3>
      <p>完成图片或视频识别后，任务结果会出现在这里</p>
      <span class="hint-chip">记录保存在 data/results/records.jsonl</span>
    </div>
  `;
}

function defaultImageSummary() {
  return '<span class="pill">等待上传图片</span><span class="pill">结果将保存到 data/results/images</span>';
}

function defaultVideoSummary() {
  return '<span class="pill">等待上传视频</span><span class="pill">结果将保存到 data/results/videos</span>';
}

function withCacheBust(url) {
  return `${url}?t=${Date.now()}`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

window.addEventListener("resize", () => {
  if (state.stream) {
    resizeCanvases();
  }
});

loadHealth();
loadRecords();
setRealtimeIdle();
