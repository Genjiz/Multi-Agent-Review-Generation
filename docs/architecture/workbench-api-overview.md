# Workbench API Overview

## 0. 文档定位

本文档说明本地可视化工作台当前已经落地的 API 结构、启动方式与前后端协作关系。

它补充：

1. `README.md` 中的启动说明
2. `docs/architecture/current-system-architecture.md` 中的整体系统视图

---

## 1. 启动方式

后端启动命令：

```powershell
conda run -n mac_auto_review python scripts/run_workbench_api.py --host 127.0.0.1 --port 8000 --reload
```

前端启动命令：

```powershell
npm --prefix workbench_ui run dev -- --host 127.0.0.1 --port 5173
```

开发态前后端协作规则：

1. Vite 负责提供浏览器页面
2. `workbench_ui/vite.config.ts` 将 `/api` 代理到 `http://127.0.0.1:8000`
3. 前端统一通过相对路径 `/api/*` 访问后端，因此不需要在开发态手动改前端请求地址

---

## 2. 代码位置

### 2.1 后端

主要代码位于：

```text
review_pipeline/workbench_api/
  app.py
  config_projection.py
  run_index.py
  task_catalog.py
  task_runner.py
  routers/
```

职责分工：

1. `app.py`：创建 FastAPI 应用并挂载共享状态
2. `task_catalog.py`：定义任务目录、参数模型与命令预览；当前已覆盖 `pipeline_run`、`single_agent_baseline_run` 与 `review_absolute_judge`
3. `task_runner.py`：执行单活跃任务、记录日志与任务历史
4. `run_index.py`：收集 `run_index.json`，为 run 列表与详情页提供索引
5. `config_projection.py`：把 `configs/run.yaml` 投影成“生效配置 + 诊断配置”
6. `routers/*.py`：对外暴露 HTTP API

### 2.2 前端

主要代码位于：

```text
workbench_ui/
  src/pages/
  src/components/tasks/
  src/components/runs/
  src/components/config/
  src/lib/api.ts
```

页面分区：

1. `ConfigPage`：配置页
2. `TaskWorkbenchPage`：预处理、综述生成、评测、维护与校验四个顶层任务入口复用的任务执行页
3. `ExperimentsPage`：实验对比台
4. `RunDetailPage`：运行结果页

---

## 3. 当前核心路由

### 3.1 健康检查

- `GET /api/health`

### 3.2 任务相关

- `GET /api/tasks/catalog`
- `POST /api/tasks/preview`
- `POST /api/tasks/start`
- `GET /api/tasks/active`
- `GET /api/tasks/history`
- `GET /api/tasks/stream/{task_id}`

### 3.3 运行与产物

- `GET /api/runs`
- `GET /api/runs/{run_id}`
- `GET /api/artifacts/tree`
- `GET /api/artifacts/content`

### 3.4 配置

- `GET /api/config/effective`
- `GET /api/config/diagnostics`
- `PUT /api/config/effective`

---

## 4. 与运行目录的关系

当前 workbench 依赖以下运行目录契约：

1. `runs/<run_id>/run_index.json`：run 列表页与实验对比页的摘要来源
2. `runs/<run_id>/task_history.json`：任务历史入口
3. `runs/<run_id>/logs/`：实时日志与历史日志文件
4. `runs/<run_id>/00_prepare/` 至 `06_auditor/`：阶段化中间产物
5. `runs/<run_id>/final/`：稳定最终交付产物
6. `runs/<run_id>/evaluation/deepseek_absolute/`：绝对评分任务的逐轮结果与聚合结果
7. 单智能体与多智能体 run 对应的引用注册表路径口径不同：前者通常在 run 根目录，后者通常在 `final/` 子目录

---

## 5. 当前边界

当前 workbench 仍然只面向本地单用户，不包含：

1. 登录、权限、多用户并发
2. 远程部署与公网访问
3. 批量实验调度
4. 图编排可视化
5. 自动 revision loops

## 2026-04-14 API 补充

任务相关 API 在 2026-04-14 新增一条状态接口：

- `GET /api/tasks/status?topic_id=<id>`

该接口用于给四个顶层任务入口返回 topic 维度的主入口任务状态，当前返回内容包括：

1. `xlsx_to_papers`
2. `highlight_build`
3. `highlight_response_generate` 以及 `r3/r5` 分表征状态
4. `pipeline_run`

前端使用方式也同步调整：

1. 各顶层任务入口内部先选择 `topic_id`
2. 切换 topic 时调用 `/api/topics/{topic_id}/activate`
3. 再调用 `/api/tasks/status` 刷新左侧状态徽标和中间摘要面板
4. 主入口任务的命令预览与启动请求统一携带 `topic_id`，由后端派生 topic 内部路径

## 2026-04-18 Judge 补充

截至 2026-04-18，task catalog 新增了 `review_absolute_judge` 任务，当前行为如下：

1. 支持直接指定 `review_file`，或基于已有 run 目录派生默认综述路径。
2. 多智能体 run 默认读取 `final/review_final.md + final/reference_registry_final.json`。
3. 单智能体 run 默认读取 `review_final.md + reference_registry.json`。
4. UI 目前只暴露最小参数：`run_config`、`review_file`、`repeat_count`。
5. 输出统一落到对应 run 目录下的 `evaluation/deepseek_absolute/`，便于运行结果页和论文复盘复用。
