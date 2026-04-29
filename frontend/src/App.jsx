import React, { useEffect, useMemo, useState } from "react";
import { api } from "./api";
import { RefreshCw, Sparkles, Users, Boxes, MousePointerClick } from "lucide-react";

function ScoreBadge({ score }) {
  return <span className="score">score {Number(score).toFixed(3)}</span>;
}

function ItemCard({ item, onSimilar, onClickEvent }) {
  return (
    <div className="card">
      <div className="card-header">
        <div>
          <div className="title">{item.title}</div>
          <div className="meta">{item.item_id} · {item.category}</div>
        </div>
        {item.score !== undefined && <ScoreBadge score={item.score} />}
      </div>
      <p>{item.description}</p>
      <div className="tags">
        {String(item.tags).split(",").map((tag) => (
          <span key={tag}>{tag.trim()}</span>
        ))}
      </div>
      {item.reason && <div className="reason">推荐理由：{item.reason}</div>}
      <div className="actions">
        <button onClick={() => onSimilar(item.item_id)}>找相似</button>
        <button className="secondary" onClick={() => onClickEvent(item.item_id)}>模拟点击</button>
      </div>
    </div>
  );
}

export default function App() {
  const [items, setItems] = useState([]);
  const [users, setUsers] = useState([]);
  const [selectedUser, setSelectedUser] = useState("u1");
  const [selectedItem, setSelectedItem] = useState("i1");
  const [recommendations, setRecommendations] = useState([]);
  const [mode, setMode] = useState("user");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);

  const userOptions = useMemo(() => {
    const existing = new Set(users);
    existing.add("new_user");
    return Array.from(existing);
  }, [users]);

  async function loadBaseData() {
    const [itemData, userData] = await Promise.all([api.getItems(), api.getUsers()]);
    setItems(itemData);
    setUsers(userData.users || []);
  }

  async function loadUserRecommendations(userId = selectedUser) {
    setLoading(true);
    setStatus("");
    try {
      const data = await api.getUserRecommendations(userId, 6);
      setRecommendations(data);
      setMode("user");
      setStatus(`已为用户 ${userId} 生成推荐`);
    } catch (error) {
      setStatus(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadItemRecommendations(itemId = selectedItem) {
    setLoading(true);
    setStatus("");
    try {
      const data = await api.getItemRecommendations(itemId, 6);
      setRecommendations(data);
      setMode("item");
      setStatus(`已基于物品 ${itemId} 生成相似推荐`);
    } catch (error) {
      setStatus(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function simulateClick(itemId) {
    setStatus("");
    try {
      await api.createEvent({
        user_id: selectedUser,
        item_id: itemId,
        event_type: "click",
        rating: 4,
      });
      await loadBaseData();
      await loadUserRecommendations(selectedUser);
      setStatus(`已记录 ${selectedUser} 点击 ${itemId}，推荐已刷新`);
    } catch (error) {
      setStatus(error.message);
    }
  }

  useEffect(() => {
    loadBaseData().then(() => loadUserRecommendations("u1"));
  }, []);

  return (
    <main>
      <section className="hero">
        <div>
          <div className="eyebrow"><Sparkles size={16} /> Smart Recommendation Engine</div>
          <h1>智能推荐引擎 MVP</h1>
          <p>
            一个可运行的混合推荐系统：内容相似度、用户协同过滤、热门兜底和实时行为写入。
          </p>
        </div>
        <button className="refresh" onClick={() => loadUserRecommendations(selectedUser)}>
          <RefreshCw size={18} />
          刷新推荐
        </button>
      </section>

      <section className="grid controls">
        <div className="panel">
          <h2><Users size={18} /> 用户推荐</h2>
          <label>选择用户</label>
          <select value={selectedUser} onChange={(e) => setSelectedUser(e.target.value)}>
            {userOptions.map((user) => (
              <option key={user} value={user}>{user}</option>
            ))}
          </select>
          <button onClick={() => loadUserRecommendations(selectedUser)}>
            生成用户推荐
          </button>
          <p className="hint">new_user 会触发冷启动热门推荐。</p>
        </div>

        <div className="panel">
          <h2><Boxes size={18} /> 相似物品推荐</h2>
          <label>选择物品</label>
          <select value={selectedItem} onChange={(e) => setSelectedItem(e.target.value)}>
            {items.map((item) => (
              <option key={item.item_id} value={item.item_id}>
                {item.item_id} · {item.title}
              </option>
            ))}
          </select>
          <button onClick={() => loadItemRecommendations(selectedItem)}>
            查找相似物品
          </button>
          <p className="hint">基于标题、分类、标签和描述计算内容相似度。</p>
        </div>

        <div className="panel">
          <h2><MousePointerClick size={18} /> 实时行为</h2>
          <p>
            点击推荐卡片里的“模拟点击”，会写入一条用户行为，并立即刷新推荐结果。
          </p>
          <div className="stat">
            <span>物品数</span>
            <strong>{items.length}</strong>
          </div>
          <div className="stat">
            <span>用户数</span>
            <strong>{users.length}</strong>
          </div>
        </div>
      </section>

      {status && <div className="status">{status}</div>}

      <section>
        <h2>{mode === "user" ? "个性化推荐结果" : "相似物品推荐结果"}</h2>
        {loading ? (
          <div className="loading">正在生成推荐...</div>
        ) : (
          <div className="recommendation-grid">
            {recommendations.map((item) => (
              <ItemCard
                key={item.item_id}
                item={item}
                onSimilar={(itemId) => {
                  setSelectedItem(itemId);
                  loadItemRecommendations(itemId);
                }}
                onClickEvent={simulateClick}
              />
            ))}
          </div>
        )}
      </section>

      <section>
        <h2>全部物品</h2>
        <div className="recommendation-grid">
          {items.map((item) => (
            <ItemCard
              key={item.item_id}
              item={item}
              onSimilar={(itemId) => {
                setSelectedItem(itemId);
                loadItemRecommendations(itemId);
              }}
              onClickEvent={simulateClick}
            />
          ))}
        </div>
      </section>
    </main>
  );
}
