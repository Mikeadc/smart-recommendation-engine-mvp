from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


EVENT_WEIGHTS = {
    "view": 1.0,
    "click": 2.0,
    "favorite": 3.0,
    "purchase": 5.0,
}


@dataclass
class RecommendationEngine:
    data_dir: Path

    def __post_init__(self) -> None:
        self.items_path = self.data_dir / "items.csv"
        self.events_path = self.data_dir / "events.csv"
        self.reload()

    def reload(self) -> None:
        self.items = pd.read_csv(self.items_path)
        self.events = pd.read_csv(self.events_path)

        self.items["content"] = (
            self.items["title"].fillna("")
            + " "
            + self.items["category"].fillna("")
            + " "
            + self.items["tags"].fillna("")
            + " "
            + self.items["description"].fillna("")
        )

        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.item_vectors = self.vectorizer.fit_transform(self.items["content"])
        self.item_similarity = cosine_similarity(self.item_vectors)

        self.item_index = {
            item_id: idx for idx, item_id in enumerate(self.items["item_id"].tolist())
        }

        self.events["event_weight"] = self.events["event_type"].map(EVENT_WEIGHTS).fillna(1.0)
        self.events["rating_weight"] = self.events["rating"].fillna(0) / 5.0
        self.events["score"] = self.events["event_weight"] + self.events["rating_weight"]

        self.popularity = (
            self.events.groupby("item_id")["score"].sum().sort_values(ascending=False)
            if not self.events.empty
            else pd.Series(dtype=float)
        )

    def list_items(self) -> List[Dict]:
        return self.items.drop(columns=["content"], errors="ignore").to_dict(orient="records")

    def list_users(self) -> List[str]:
        return sorted(self.events["user_id"].unique().tolist())

    def add_event(self, user_id: str, item_id: str, event_type: str, rating: float | None) -> Dict:
        if item_id not in set(self.items["item_id"]):
            raise ValueError(f"Item {item_id} does not exist.")

        new_event = pd.DataFrame(
            [
                {
                    "user_id": user_id,
                    "item_id": item_id,
                    "event_type": event_type,
                    "rating": rating if rating is not None else "",
                }
            ]
        )

        existing = pd.read_csv(self.events_path)
        updated = pd.concat([existing, new_event], ignore_index=True)
        updated.to_csv(self.events_path, index=False)
        self.reload()

        return {
            "message": "Event recorded.",
            "user_id": user_id,
            "item_id": item_id,
            "event_type": event_type,
            "rating": rating,
        }

    def recommend_for_user(self, user_id: str, limit: int = 6) -> List[Dict]:
        user_events = self.events[self.events["user_id"] == user_id]

        if user_events.empty:
            return self._popular_items(limit, reason="冷启动用户：根据全站热门度推荐")

        seen_items = set(user_events["item_id"].tolist())
        candidate_scores: Dict[str, float] = {}
        candidate_reasons: Dict[str, str] = {}

        liked_events = user_events.sort_values("score", ascending=False)

        # 内容相似度：根据用户互动过的物品找相似物品
        for _, event in liked_events.iterrows():
            source_item_id = event["item_id"]
            if source_item_id not in self.item_index:
                continue

            source_idx = self.item_index[source_item_id]
            similarities = self.item_similarity[source_idx]

            for idx, sim in enumerate(similarities):
                candidate_id = self.items.iloc[idx]["item_id"]
                if candidate_id in seen_items:
                    continue

                candidate_scores[candidate_id] = candidate_scores.get(candidate_id, 0.0) + float(sim) * float(event["score"])
                candidate_reasons[candidate_id] = f"与你互动过的「{self.items.iloc[source_idx]['title']}」相似"

        # 协同过滤：找相似用户喜欢但当前用户未看过的物品
        user_item = self.events.pivot_table(
            index="user_id",
            columns="item_id",
            values="score",
            aggfunc="sum",
            fill_value=0,
        )

        if user_id in user_item.index and len(user_item.index) > 1:
            target = user_item.loc[[user_id]].values
            sims = cosine_similarity(target, user_item.values)[0]
            sim_users = sorted(
                zip(user_item.index, sims),
                key=lambda x: x[1],
                reverse=True,
            )

            for other_user, sim in sim_users:
                if other_user == user_id or sim <= 0:
                    continue

                other_items = user_item.loc[other_user]
                for candidate_id, value in other_items.items():
                    if candidate_id in seen_items or value <= 0:
                        continue
                    candidate_scores[candidate_id] = candidate_scores.get(candidate_id, 0.0) + float(sim) * float(value)
                    candidate_reasons.setdefault(candidate_id, f"与你兴趣相近的用户也喜欢")

        # 热门度作为轻量兜底信号
        max_pop = float(self.popularity.max()) if not self.popularity.empty else 1.0
        for item_id, pop_score in self.popularity.items():
            if item_id in seen_items:
                continue
            candidate_scores[item_id] = candidate_scores.get(item_id, 0.0) + 0.15 * float(pop_score) / max_pop
            candidate_reasons.setdefault(item_id, "结合热门度与用户兴趣推荐")

        if not candidate_scores:
            return self._popular_items(limit, reason="暂无足够个性化数据：根据热门度推荐")

        ranked = sorted(candidate_scores.items(), key=lambda x: x[1], reverse=True)[:limit]
        return [self._format_item(item_id, score, candidate_reasons.get(item_id, "综合推荐")) for item_id, score in ranked]

    def recommend_similar_items(self, item_id: str, limit: int = 6) -> List[Dict]:
        if item_id not in self.item_index:
            raise ValueError(f"Item {item_id} does not exist.")

        source_idx = self.item_index[item_id]
        similarities = self.item_similarity[source_idx]

        ranked = sorted(
            [
                (self.items.iloc[idx]["item_id"], float(score))
                for idx, score in enumerate(similarities)
                if self.items.iloc[idx]["item_id"] != item_id
            ],
            key=lambda x: x[1],
            reverse=True,
        )[:limit]

        source_title = self.items.iloc[source_idx]["title"]
        return [
            self._format_item(candidate_id, score, f"与「{source_title}」内容相似")
            for candidate_id, score in ranked
        ]

    def _popular_items(self, limit: int, reason: str) -> List[Dict]:
        if self.popularity.empty:
            fallback = self.items.head(limit)
            return [
                self._format_item(row["item_id"], 0.0, reason)
                for _, row in fallback.iterrows()
            ]

        ranked = self.popularity.head(limit)
        return [self._format_item(item_id, float(score), reason) for item_id, score in ranked.items()]

    def _format_item(self, item_id: str, score: float, reason: str) -> Dict:
        row = self.items[self.items["item_id"] == item_id].iloc[0]
        return {
            "item_id": row["item_id"],
            "title": row["title"],
            "category": row["category"],
            "tags": row["tags"],
            "description": row["description"],
            "score": round(float(score), 4),
            "reason": reason,
        }
