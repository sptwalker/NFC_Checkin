# NFC 趣味打卡系统

基于 Python + Web + PostgreSQL 的 NFC 趣味打卡 MVP，包含 FastAPI 后端、管理员 Web 后台和用户手机 Web 端。

## 模块

- `backend`：FastAPI、SQLAlchemy 2.0、Alembic、JWT Cookie 鉴权、飞书 OAuth 接入点、NFC 签名校验、积分流水。
- `admin-web`：Vue3 + Vite + Element Plus + ECharts 管理后台。
- `mobile-web`：HTML5 + TailwindCSS + 原生 JS/Axios 手机端。
- `docker-compose.yml`：PostgreSQL、Redis、后端、两个前端的一键启动配置。

## 本地启动

1. 可选：复制环境变量并按需修改。未创建 `.env` 时，`docker-compose.yml` 会使用开发默认值。

   ```bash
   cp .env.example .env
   ```

2. 启动服务：

   ```bash
   docker compose up --build
   ```

3. 访问：

   - 后端 API：http://localhost:8000/docs
   - 管理后台：http://localhost:5173
   - 手机端：http://localhost:5174

开发阶段默认允许 mock 登录。进入管理后台或手机端后点击“开发登录”，系统会创建一个超级管理员账号。

## 飞书配置

正式环境需要在 `.env` 中配置：

- `FEISHU_APP_ID`
- `FEISHU_APP_SECRET`
- `FEISHU_REDIRECT_URI`
- `INITIAL_ADMIN_FEISHU_OPEN_ID`
- `ALLOW_MOCK_AUTH=false`

飞书登录回调地址默认为：

```text
http://localhost:8000/api/auth/feishu/callback
```

## NFC 标签写入

管理员后台创建点位后，会生成 `NFC URL`，格式类似：

```text
http://localhost:5174/checkin?p=<point_code>&s=<signature>
```

将该 URL 写入 NFC 标签即可。用户手机浏览器打开后，系统会校验签名、点位、任务时间、重复打卡，并发放积分。

## 点位组合规则

任务支持三种点位完成规则：

- `任一点位完成`：任务绑定 A1、A2、A3 时，用户扫任意一个点位即完成任务。
- `全部点位完成`：任务绑定 A1、A2、A3 时，用户必须在任务时间窗口内依次扫完三个点位，最后一个点位完成后才发放积分。
- `至少 N 个点位`：任务绑定多个点位时，用户完成任意 N 个不同点位后发放积分。

例如可以配置两个每日循环任务：

- 早上 09:00-10:00，绑定 A1/A2/A3，点位规则选择“任一点位完成”。
- 中午 12:00-13:00，绑定 A1/A2/A3，点位规则选择“全部点位完成”。

## 后端开发命令

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

## 前端开发命令

```bash
cd admin-web
npm install
npm run dev

cd ../mobile-web
npm install
npm run dev
```

## 测试

```bash
cd backend
pytest
```
