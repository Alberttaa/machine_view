# 智能选片系统

机器视觉课程项目「智能选片系统（Smart Photo Selector）」的完整实现（React 前端 + FastAPI 后端 + A/B 算法模块）。

**核心链路**：上传同场景多张照片 → A 预处理、生成候选并筛查质量 → B 进行局部特征融合或美学排序 → C 在前端展示推荐、各项得分和**原始图片选片 ID**，并记录用户反馈。

> **选片结果以 `best_image_id`（原始图片 ID）为准**，这是提交给老师的答案；`best_candidate_id` 只是内部追踪用的候选 ID（可能是裁剪图）。结果页对此有醒目展示。

完整目录和 A、B、C 分工见 [仓库目录与责任分工](docs/team_division.md)。

## 快速开始（真实后端）

### 1. 安装 Python 依赖

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows；Linux/macOS 用 source .venv/bin/activate
pip install -r requirements.txt
```

B 的美学模型还需安装 CLIP 并下载权重，详见 [models/README.md](models/README.md)。**权重文件不进 Git**，需自行下载到 `models/checkpoints/`。CLIP ViT-B-32 官方直链（约 338 MB，文件名里的哈希就是校验值）：

```bash
curl -L -o models/checkpoints/ViT-B-32.pt \
  "https://openaipublic.azureedge.net/clip/models/40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af/ViT-B-32.pt"
```

### 2. 启动后端（仓库根目录执行）

```bash
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
# 健康检查：http://127.0.0.1:8000/api/health
```

### 3. 启动前端（另开一个终端）

```bash
cd frontend
npm ci
npm run dev      # http://localhost:5174，/api 已代理到 127.0.0.1:8000
```

`frontend/.env` 中 `VITE_USE_MOCK=false` 时前端走真实后端（默认即如此）；想无后端演示可设 `VITE_USE_MOCK=true`，页面右上角会显示「演示数据」标识。

「局部特征融合」默认综合原图 LAION 分、中心清晰度、对比度和曝光惩罚。「基础美学」按美学分初排。两种模式都支持个人偏好学习。

### 个人偏好学习

在右上角为每人新建档案，开启「个性化偏好」。新档案还没有选择记录，初排前两名分差小于 0.05 时，系统使用通用 Pairwise 模型比较前五名。用户在结果页点选合格照片并确认后，系统立即更新当前档案的权重。更改同一任务的选择会替换旧样本。只有一个合格候选时不学习。关闭开关会跳过偏好排序和学习。

每张候选使用完整画面的 512 维 CLIP 特征，并结合亮度、对比度、饱和度、冷暖和细节强度。每组用选中照片与其余照片平均特征之差表示偏好，改选时给原推荐照片额外一半的参照权重。向量除以其范数和 0.08 中的较大值，避免放大微小差异。模型将 n 组差异向量求和后除以 n+1，降低少量样本的影响。新任务把每张照片相对组内平均特征的方向与模型权重做点积，乘以 0.32 加入初始分，再截断到 0 到 1。该调整应用于全部合格候选，不受初排分差限制。这些系数是工程初值，未在课程测试集上针对个人偏好标定。

程序把每个档案的 517 维权重、训练差异向量和选择记录一起保存在 `models/preferences/personal_models.sqlite3`。源码以项目根目录为准，打包版以 EXE 所在目录为准。切换档案不需要密码。重置只清除当前档案的模型和选择记录。详见[个人偏好版使用说明](deployment/个人偏好版使用说明.md)。

```bash
npm run build        # 类型检查 + 生产构建，产物在 dist/
npm run preview      # 本地预览构建产物
npm run type-check   # 仅类型检查
```

## 演示路径（约 1 分钟）

1. **开始选片**：点「载入示例照片组」（8 张同场景照片）→ 观察参数区（场景 / 裁剪 / 偏好 / 结果展示）→ 点「开始智能选片」
2. **任务处理**：进度环 + 7 阶段步骤条，注意「偏好比较」标注了条件执行
3. **选片结果**：最佳照片大图、推荐理由、维度评分、候选网格、已筛除折叠区
4. **反馈**：点任意候选卡片切换选择 → 选原因 → 提交；成功后可去「我的偏好」看到新记录
5. **异常演示**：回到开始选片，把「演示场景」切到「全部照片不理想」或「任务执行失败」

## 技术栈

React 18 + TypeScript + Vite 5 + React Router 6 + Ant Design 5 + Zustand + ECharts + Axios
路由使用 hash 模式，构建产物可直接双击打开或部署到任意静态子路径。

## 目录结构

```
frontend/
├─ public/images/                 示例照片（8 张原图 + 1 张裁剪候选）
├─ src/
│  ├─ components/
│  │  ├─ AppHeader/               顶部状态栏（页面名 / 数据模式 / 用户）
│  │  ├─ AppSidebar/              左侧导航
│  │  ├─ ImageUploader/           拖拽上传 + 缩略图列表 + 校验
│  │  ├─ ImageCard/               候选项卡片（排名 / 评分 / 类型 / 状态）
│  │  ├─ ImagePreview/            大图预览（比例保持 / 失败占位 / 点击放大）
│  │  ├─ ProcessStepper/          7 阶段步骤条（含跳过态）
│  │  ├─ ProgressPanel/           进度环 + 统计 + 异常提示
│  │  ├─ ScorePanel/              维度评分（只渲染后端返回维度）
│  │  ├─ FeedbackPanel/           接受 / 更换 / 手动指定 + 原因
│  ├─ layouts/MainLayout.tsx      侧栏 + 顶栏 + 内容区
│  ├─ pages/
│  │  ├─ Upload/                  开始选片（P0）
│  │  ├─ Processing/              任务处理（P0）
│  │  ├─ Result/                  选片结果（P0，核心页面）
│  │  ├─ CandidateDetail/         候选照片详情（P1）
│  │  ├─ History/                 历史任务（P1）
│  │  ├─ Preferences/             我的偏好（P1）
│  │  ├─ Evaluation/              模型评估（P2）
│  │  └─ Settings/                系统设置（P2）
│  ├─ router/index.tsx            路由表（页面懒加载）
│  ├─ services/
│  │  ├─ request.ts               axios 实例 + Mock/真实切换
│  │  ├─ task.ts                  创建任务 / 查询状态 / 历史
│  │  ├─ result.ts                结果 / 候选详情
│  │  ├─ feedback.ts              提交反馈 / 偏好
│  │  ├─ evaluation.ts            评估指标
│  │  └─ mock/                    本地 Mock 服务（任务队列 + 进度模拟）
│  ├─ stores/taskStore.ts         当前任务与选择状态
│  ├─ stores/userStore.ts         历史 / 偏好 / 评估
│  ├─ types/                      与后端共享的数据结构（snake_case）
│  └─ utils/                      图片校验、格式化、状态文案
└─ vite.config.ts
```

## 接入真实后端

1. 后端已按 `docs/api-mapping.md` 实现 `/api/tasks` 等接口（`backend/app/api/`）
2. `frontend/.env` 设 `VITE_USE_MOCK=false`（默认），`VITE_API_BASE` 默认 `/api`；本地开发由 `vite.config.ts` 代理 `/api` 与 `/static` 到 `http://127.0.0.1:8000`
3. 后端 `services/selection_service.py` 调用现有 A/B 算法接口 `prepare_candidates()` → `run_selection()`
4. 若后端字段不同，**只改 `src/services/*` 与 `src/types/*`**，页面无需改动

## 端到端真跑通（老师给的 testA）

1. 把 `testA.zip` 解压到 `data/raw/testA/`，目录形如 `A01/01.png … A01/GT.jpg`。
2. 前端 `VITE_USE_MOCK=false`（默认），点「载入示例照片组」可走真实后端；要跑老师数据，手动上传同一组里的 2–10 张**数字编号 PNG**。
3. 结果页「原始图片选片 ID」就是 B 返回的 `best_image_id`，来自文件名 stem（例如 `05`），这是后端算法输出，不是前端写死。上传下限已改为 1 张，以兼容 testA 的 A03/A18。
4. 跑完整 20 组时：遍历 `data/raw/testA/A*/`，每组只把数字编号 PNG 传给 `POST /api/tasks`，保存 `group_id, selected_image_id` 为 `test_B_results.csv` 的同格式结果。
5. **GT 说明**：老师说明中 `GT.jpg` 是最终参考图，数字 PNG 是同场景其他候选；本地检查发现 GT 与任一编号图并非像素相同。因此「严格 ID 一致率」需要先和组长/老师确认 GT 到编号 ID 的映射规则（例如取与 GT 语义最相近的编号图）。不要把 `GT.jpg` 喂给算法，否则等于泄露答案。

## 测试与部署交付

### 可执行文件（Windows，已交付）

`deployment/build/智能选片系统.exe` 是单文件可执行程序，**双击即可运行**，无需安装 Python、无需改代码、无需联网：

- 自动启动服务并打开 `http://127.0.0.1:8000`
- 前端页面、A/B 算法、CLIP 权重与 BPE 词表均已打包在内
- 实测：测试集 A05 六图上传 → `completed`，`best_image_id=10`，耗时 6.3 秒

交付说明见 `deployment/可执行文件使用说明.md`。从源码重建：

```powershell
.venv\Scripts\python.exe -m PyInstaller --clean --noconfirm deployment/smart_photo_selector.spec
```

### 开发测试与 Docker 备选

```bash
# C 侧测试（A/B 源码已就位即可跑）
pip install -r requirements-dev.txt
pytest tests/test_api.py tests/test_integration.py -q

# Docker 单容器：前端 dist + 后端 + A/B + 权重打进一个镜像
docker compose -f deployment/docker-compose.yml up --build
# 浏览器打开 http://127.0.0.1:8000

# 导出给老师的 tar.gz
bash deployment/build_image.sh
# 产物：deployment/build/smart-photo-selector.tar.gz
# 对方导入：docker load -i smart-photo-selector.tar.gz && docker run --rm -p 8000:8000 smart-photo-selector:latest
```

## 算法模块来源（A / B）

- A（图像处理）：`algorithms/image_pipeline.py`、`preprocessing/`、`cropping/`、`quality/`
- B（选片决策）：`algorithms/selection.py`、`aesthetics/`、`confidence/`、`preference/`
- C（本分支负责调用）：`backend/app/services/selection_service.py`，只调用上述两个顶层函数，不修改算法内部实现

## 设计约定（与设计文档保持一致）

- **前端不代替算法**：不计算评分、置信度、偏好结果，只渲染后端返回值；维度名也不预设
- **原图与裁剪图关联**：`candidate_type` + `source_image_id` + `crop_box`，详情页支持并排对比
- **条件模块**：`preference_triggered=false` 时步骤条显示"已跳过"，不伪装成必然执行
- **异常不造假**：`all_poor` / `failed` 不输出推荐，给出明确提示与重试入口
- **数据诚实**：Mock 模式全程标注「演示数据」；模型评估页无实测数据时不画虚构曲线

## 验收对照

| 设计文档验收项 | 实现位置 |
|---|---|
| 1 图片上传 | `Upload` + `ImageUploader` |
| 2 图片管理（删除 / 重选） | `ImageUploader`（单张删除、清空全部） |
| 3 任务创建 | `taskStore.startTask` → `POST /api/tasks` |
| 4 任务处理展示 | `Processing` + `ProgressPanel` + `ProcessStepper` |
| 5 条件流程 | 步骤条跳过态 + 结果页「偏好比较环节」 |
| 6 结果与理由 | `Result` 最佳照片区 + 推荐理由区 |
| 7 候选浏览 | `Result` 候选网格 + `CandidateDetail` |
| 8 用户反馈 | `FeedbackPanel`（accept / override / manual_select） |
| 9 异常处理 | all_poor、failed、图片加载失败占位、上传校验 |
| 10 页面适配 | `object-fit: contain` + 响应式断点（1080 / 760） |
