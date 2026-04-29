# 智能推荐引擎 MVP

一个完整可运行的推荐系统 MVP，包含：

- FastAPI 后端
- React + Vite 前端
- 内容相似度推荐
- 基于用户行为的协同过滤推荐
- 热门推荐与冷启动兜底
- 示例用户、物品、行为数据
- Docker Compose 一键启动

## 项目结构

```text
smart-recommendation-engine-mvp/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── recommender.py
│   │   ├── schemas.py
│   │   └── data/
│   │       ├── items.csv
│   │       └── events.csv
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   ├── main.jsx
│   │   └── style.css
│   ├── index.html
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## 方式一：本地启动

### 启动后端

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows 用 .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

后端地址：

```text
http://localhost:8000
```

API 文档：

```text
http://localhost:8000/docs
```

### 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端地址：

```text
http://localhost:5173
```

## 方式二：Docker 一键启动

```bash
docker compose up --build
```

前端：

```text
http://localhost:5173
```

后端：

```text
http://localhost:8000
```

## 核心 API

### 获取所有物品

```http
GET /items
```

### 获取所有用户

```http
GET /users
```

### 给用户做推荐

```http
GET /recommend/users/u1?limit=6
```

### 给相似物品做推荐

```http
GET /recommend/items/i1?limit=6
```

### 写入用户行为

```http
POST /events
Content-Type: application/json

{
  "user_id": "u1",
  "item_id": "i3",
  "event_type": "click",
  "rating": 3
}
```

事件权重：

- view = 1
- click = 2
- favorite = 3
- purchase = 5
- rating 会额外参与评分

## 推荐策略说明

用户推荐采用混合推荐：

1. 读取用户历史行为
2. 找到用户喜欢过的物品
3. 用内容向量计算候选物品相似度
4. 用用户-物品行为矩阵做协同过滤
5. 合并内容分、协同分、热门分
6. 排除用户已经互动过的物品
7. 对冷启动用户返回热门物品

物品相似推荐采用内容相似度：

- title
- category
- tags
- description

## 下一步可扩展方向

- 接入真实数据库：PostgreSQL / MySQL / MongoDB
- 接入 Redis 缓存推荐结果
- 用户画像：年龄、地区、兴趣、价格偏好
- 实时事件流：Kafka / Pulsar
- 在线学习和 A/B 测试
- 排序模型：XGBoost / LightGBM / DeepFM
- 向量库：FAISS / Milvus / pgvector
