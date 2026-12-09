# aiday-demo · Lumina · Dreamina Seedance 2.5

[English](README.md) | [简体中文](README.zh-CN.md)

选择性别并上传一张正面半身人像照片。应用将照片登记到私有虚拟人像素材库，
然后使用 **Dreamina Seedance 2.5** 异步生成具有香港电影风格的视频。
每个提交任务的浏览器窗口对应唯一的 `task_id`，用户可以保存二维码，
稍后重新打开任务页面并下载生成的视频。

## 功能

- **视频 Agent 流程**：后台执行，任务状态持久化到 TOS。
  1. 将人像上传到 TOS，并对媒体对象设置 `private`。
  2. 为每个项目创建独立的素材资产组，维护项目与资产组的一一对应关系。
  3. 登记人像素材，持久化 `asset-id`，并等待素材状态变为 `Active`。
  4. 使用 `dreamina-seedance-2-5-260628` 生成视频。上传人像作为图片 1，
     固定参考图作为图片 2，两张图片均严格使用 `asset://<asset-id>`，
     不向视频模型传入原始图片 URL。完整提示词来自
     `src/aiday_demo/prompt_cantonese.txt`，前置
     `人物性别是 - 男性。` 或 `人物性别是 - 女性。`。
     失败后自动退避重试，最多尝试 **4** 次。新登记素材可能需要数秒
     才能被推理接口解析，重试可应对这类短暂延迟。
  5. 将生成的视频重新上传到私有桶，对视频对象设置公开读取，并验证可读性。
- **视频参数**：
  - 开启音效和对白，提示词明确要求无背景音乐；关闭水印。
  - 比例：`21:9` / `16:9` / `9:16`，默认 `16:9`。
  - 时长：`10s` / `20s` / `30s`，默认 `30s`。
  - 分辨率：`720p` / `480p`，默认 `480p`。
  - 固定参考图由 `.env` 中的 `REFERENCE_IMAGE_ASSET_2` 配置。
  - 视频对象设置 `Content-Disposition: attachment`，支持在 iOS Safari、
    Chrome 及 Android 浏览器中直接下载。
- **Web UI**：
  - 顶部标题为 “Step into the Lead Role with Lumina
    (Powered by Dreamina Seedance 2.5)”，最多两行。
  - 支持繁体中文（默认）和英文。
  - 支持桌面和移动端响应式布局。
  - 移动端标题与紧凑的 `繁中 / EN` 语言下拉框位于同一行，
    预览图片与下方表单保持同宽。
  - 预览图片由 `DEMO_IMAGE_URL` 配置；性别卡片支持无障碍访问。
    先选择性别才能上传图片，上传后显示预览并启用生成按钮。
  - 提交后显示指向唯一任务页面的二维码。
  - 任务页面与后端每 **60 秒**检查一次视频生成状态。
  - 任务页面显示生成中、生成成功及下载地址，或超过 **24 小时**后的过期状态。

## 目录结构

```text
src/aiday_demo/
  config.py           # .env 加载与配置
  tos_store.py        # TOS 上传、读取、对象权限与 Content-Type
  asset_library.py    # AK/SK 签名的素材库 OpenAPI
  prompt_cantonese.txt # 视频提示词唯一运行时来源
  video_client.py     # Seedance 生成，使用 asset:// 参考图
  task_manager.py     # 任务生命周期、后台执行与 TOS 状态持久化
  server.py           # FastAPI 路由与静态页面
app/static/           # index.html、styles.css、i18n.js、app.js
docs/                 # API 参考与本地素材，不提交到 GitHub
```

## 前置条件：需开通的 BytePlus 服务

在 [BytePlus 控制台](https://console.byteplus.com/) 中开通所需服务，
并为使用的 IAM 身份配置对应权限。

| 服务 | 开通或配置内容 | 用途与配置 |
| --- | --- | --- |
| **IAM** | 创建 IAM 用户和 Access Key，授予 TOS 与 ModelArk 权限。 | `BYTEPLUS_AK` / `BYTEPLUS_SK`，用于 TOS 和素材库 OpenAPI 签名。 |
| **TOS 对象存储** | 在 `ap-southeast-1` 创建私有桶，允许对象级 `private` ACL。 | 保存人像、`tasks/<task_id>/` 下的任务状态和视频；配置 `TOS_BUCKET` / `TOS_REGION` / `TOS_ENDPOINT`。 |
| **ModelArk** | 开通平台，为对话、图片及 Dreamina Seedance 2.5 视频模型配置推理接入，创建 API Key。 | 配置 `ARK_API_KEY`、`CHAT_MODEL` / `IMAGE_MODEL` / `VIDEO_MODEL` 及 `LLM_BASE_URL`。 |
| **私有虚拟人像素材库** | 通过 ModelArk / OpenAPI 使用，IAM 身份需有 `CreateAssetGroup` / `CreateAsset` / `GetAsset` 权限。 | 登记 `asset://` 素材；配置 `ARK_OPENAPI_HOST` / `ARK_OPENAPI_REGION` / `ARK_ASSET_PROJECT`。 |
| **veFaaS 与 API Gateway** | 自行部署到云端时按需开通。 | 弹性函数运行及 HTTPS 网关接入。 |

固定参考图仅需登记一次：通过素材库接口或控制台上传图片，
将返回的 `asset-id` 填入 `REFERENCE_IMAGE_ASSET_2`。

将页面预览图片上传到桶的 `assets/demo.jpg`，对该对象设置 `private`；
也可以将 `DEMO_IMAGE_URL` 指向同区域的其他公开图片。桶本身保持私有。

## 配置

所有密钥与环境专属配置存放在被 Git 忽略的 `.env` 中：

```bash
cp .env.example .env
# 编辑 .env，填写凭证、API Key、桶及模型接入点
```

`src/aiday_demo/config.py` 在导入时读取 `.env`，代码中不硬编码真实凭证。

| 配置项 | 用途 |
| --- | --- |
| `BYTEPLUS_AK` / `BYTEPLUS_SK` / `BYTEPLUS_STS_TOKEN` | TOS 和素材库凭证；本地可留空，使用下述 STS 配置。 |
| `TOS_REGION` / `TOS_BUCKET` / `TOS_ENDPOINT` | 私有桶与区域端点。 |
| `DEMO_IMAGE_URL` | 页面预览图片地址，通常为 `<authorized preview URL>/assets/demo.jpg`。 |
| `LLM_BASE_URL` / `ARK_API_KEY` | ModelArk 端点与 API Key。 |
| `CHAT_MODEL` / `IMAGE_MODEL` / `VIDEO_MODEL` | 模型推理接入点，视频模型为 Dreamina Seedance 2.5。 |
| `ARK_OPENAPI_HOST` / `ARK_OPENAPI_REGION` / `ARK_ASSET_PROJECT` | 素材库 OpenAPI 配置。 |
| `REFERENCE_IMAGE_ASSET_2` | 固定参考图的素材 ID。 |
| `HOST` / `PORT` | 服务监听地址和端口。 |
| `ACCESS_PASSWORD` | 可选访问密码，留空表示关闭。 |

### 本地与云端凭证

| 环境 | 凭证来源 | 配置方式 |
| --- | --- | --- |
| 本地 Mac | 自动刷新的 12 小时 STS 临时凭证。 | 安装 `uv pip install -e ~/bpcreds`，将 `BYTEPLUS_AK` / `BYTEPLUS_SK` 留空。 |
| veFaaS / CI | 注入的 AK/SK。 | 设置 `BYTEPLUS_AK` / `BYTEPLUS_SK`；若为临时凭证，同时设置 `BYTEPLUS_STS_TOKEN`。 |

TOS 与签名 OpenAPI 客户端通过凭证 provider 在请求时获取凭证，
常驻进程可读取刷新后的本地 STS。按项目配置使用 `bpcreds`，
或通过运行环境提供静态凭证。

**不要提交 `.env`。** `docs/`、日志和 Python 缓存同样应被 Git 忽略。
自行部署时通过函数环境变量注入密钥，避免将其写入源码或部署包。

## 本地运行

```bash
uv sync

./run_local.sh            # 重启并实时显示日志
./run_local.sh logs       # 仅查看日志
./run_local.sh stop       # 停止服务
# 本地地址：http://127.0.0.1:8000/
```

`run_local.sh` 在后台启动 uvicorn，将 PID 保存到 `.server.pid`，
日志写入被 Git 忽略的 `server.log`。按 Ctrl-C 只会停止日志显示，
服务继续运行；使用 `stop` 停止服务。

也可在前台直接运行：

```bash
.venv/bin/python -m aiday_demo
```

## API 接口

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| `POST` | `/api/task` | 创建任务，返回 `task_id`。 |
| `POST` | `/api/task/{id}/generate` | 提交人像与必选性别；可传入比例、时长、分辨率。 |
| `GET` | `/api/task/{id}` | 查询任务状态及视频地址。 |
| `GET` | `/api/qrcode?url=…` | 返回 PNG 二维码 data URI。 |
| `GET` | `/health` | 健康检查。 |


### Security update

Read [SECURITY-STARTUP.md](SECURITY-STARTUP.md) before deployment.
New tasks are tied to signed browser owners. Task state and generated media are
private. The browser obtains only an owner-checked media route; model inputs use
short-lived signed URLs. Production requires ACCESS_PASSWORD and SESSION_SECRET.
Old ownerless tasks and existing public objects are not migrated by this change.
Use a separately permitted preview image for the public landing page.
Cross-device QR sharing requires an explicit sharing feature and is currently unavailable.
