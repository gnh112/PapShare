"""首页“为你推荐”服务。

课程项目数据量较小，这里不引入额外的推荐中间件，而是：

1. 只取审核通过的壁纸作为候选池（按热度粗排，限制最大条数保护内存）；
2. 登录用户：聚合其浏览 / 下载 / 点赞 / 收藏行为所命中的标签权重，
   按“标签偏好 + 热度 + 新鲜度”打分；
3. 未登录或没有任何行为：走冷启动，按“热度 + 新鲜度”打分；
4. 叠加一层由 seed 决定的随机扰动，让“换一批”能产生变化，
   同一 seed 下结果可复现；exclude_ids 用于优先排除当前屏已展示的壁纸。

本模块只做查询，不写入任何浏览/行为记录，符合访客“只读”的约束。
"""
from __future__ import annotations

import random
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.models.wallpaper import (
    BrowseHistory,
    DownloadHistory,
    Favorite,
    Like,
    Wallpaper,
    wallpaper_tags,
)

# 不同行为对标签偏好的权重：收藏 / 下载强于点赞，浏览最弱
ACTION_WEIGHTS = (
    (Favorite, 4),
    (DownloadHistory, 3),
    (Like, 3),
    (BrowseHistory, 1),
)

# 候选池上限，避免壁纸量很大时一次性载入过多 ORM 对象
POOL_LIMIT = 1000

# 新鲜度衰减周期（天）：超过该天数的壁纸新鲜度为 0
FRESH_WINDOW_DAYS = 30.0


def heat_score(wp: Wallpaper) -> int:
    """与列表页 hot 排序一致的热度公式：点赞3 + 收藏4 + 下载2 + 浏览1。"""
    return (
        (wp.like_count or 0) * 3
        + (wp.favorite_count or 0) * 4
        + (wp.download_count or 0) * 2
        + (wp.view_count or 0)
    )


def _user_tag_weights(db: Session, user_id: int) -> dict[int, float]:
    """聚合用户各类行为关联壁纸的标签权重。

    返回 {tag_id: 累计权重}，同一标签被多次行为命中会累加。
    """
    weights: dict[int, float] = {}
    for model, action_weight in ACTION_WEIGHTS:
        rows = (
            db.query(wallpaper_tags.c.tag_id, func.count().label("cnt"))
            .join(model, model.wallpaper_id == wallpaper_tags.c.wallpaper_id)
            .filter(model.user_id == user_id)
            .group_by(wallpaper_tags.c.tag_id)
            .all()
        )
        for tag_id, cnt in rows:
            weights[tag_id] = weights.get(tag_id, 0.0) + action_weight * cnt
    return weights


def _freshness(wp: Wallpaper, now: datetime) -> float:
    """新鲜度归一化到 [0,1]：刚发布为 1，30 天前及更早为 0。"""
    create_time = getattr(wp, "create_time", None)
    if not create_time:
        return 0.0
    age_days = max(0.0, (now - create_time).total_seconds() / 86400.0)
    return max(0.0, 1.0 - age_days / FRESH_WINDOW_DAYS)


def recommend_wallpapers(
    db: Session,
    user=None,
    limit: int = 12,
    seed: int | None = None,
    exclude_ids: list[int] | None = None,
) -> list[Wallpaper]:
    """返回推荐壁纸列表（最多 limit 条）。

    :param user: 当前登录用户；None 表示访客或无效登录态。
    :param limit: 返回条数，内部限制在 1~50。
    :param seed: 随机种子，相同 seed 排序可复现；None 时使用系统随机源。
    :param exclude_ids: 希望优先排除的壁纸 id（通常是当前屏已展示的一批）。
    """
    if limit is None:
        limit = 12
    limit = max(1, min(int(limit), 50))

    heat_expr = (
        Wallpaper.like_count * 3
        + Wallpaper.favorite_count * 4
        + Wallpaper.download_count * 2
        + Wallpaper.view_count
    )

    candidates = (
        db.query(Wallpaper)
        .options(selectinload(Wallpaper.tags))
        .filter(Wallpaper.status == "approved")
        .order_by(heat_expr.desc(), Wallpaper.create_time.desc())
        .limit(POOL_LIMIT)
        .all()
    )
    if not candidates:
        return []

    tag_weights: dict[int, float] = {}
    if user is not None:
        tag_weights = _user_tag_weights(db, user.id)

    max_heat = max((heat_score(wp) for wp in candidates), default=0) or 1
    max_pref = max(tag_weights.values(), default=0.0) or 1.0
    now = datetime.now()
    rng = random.Random(seed)

    scored: list[tuple[float, int, Wallpaper]] = []
    for index, wp in enumerate(candidates):
        heat_norm = heat_score(wp) / max_heat
        fresh_norm = _freshness(wp, now)

        if tag_weights:
            # 个性化：标签偏好为主，热度与新鲜度为辅
            pref_raw = sum(tag_weights.get(tag.id, 0.0) for tag in wp.tags)
            pref_norm = min(1.0, pref_raw / max_pref)
            score = 0.55 * pref_norm + 0.30 * heat_norm + 0.10 * fresh_norm
            jitter = 0.05
        else:
            # 冷启动：没有可用偏好，主要看热度
            score = 0.65 * heat_norm + 0.20 * fresh_norm
            jitter = 0.15

        # 随机扰动让“换一批”有变化；用 index 作为同分时的稳定次序兜底
        score += rng.random() * jitter
        scored.append((score, -index, wp))

    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    ordered = [wp for _, _, wp in scored]

    if exclude_ids:
        excluded = set(exclude_ids)
        fresh = [wp for wp in ordered if wp.id not in excluded]
        if fresh:
            # 还有没展示过的内容：只返回这些（不足一屏也不把刚看过的塞回尾部）
            ordered = fresh
        # fresh 为空说明候选已全部看过，保留原排序重新循环

    return ordered[:limit]
