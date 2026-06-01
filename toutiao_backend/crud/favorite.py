from openpyxl.styles.builtins import total
from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.favorite import Favorite
from models.news import News


# 检查收藏状态：当前用户 是否 收藏了这一条新闻
async def is_news_favorite(
        db: AsyncSession,
        user_id: int,
        news_id: int
):
    query = select(Favorite).where(
        Favorite.user_id == user_id,
        Favorite.news_id == news_id
    )
    result = await db.execute(query)
    # 是否有收藏记录
    return result.scalar_one_or_none() is not None

async def add_news_favorite(
        db: AsyncSession,
        user_id: int,
        news_id: int
):
    # # 前置校验：先检查是否已收藏，避免唯一约束报错
    # is_favorited = await is_news_favorite(db, user_id, news_id)
    # if is_favorited:
    #     raise ValueError("该新闻已收藏，无需重复收藏")
    # 创建收藏记录
    favorite = Favorite(
        user_id=user_id,
        news_id=news_id
    )
    db.add(favorite)
    # await db.flush()  # 先刷入数据库（不提交），检测字段/外键错误
    await db.commit()
    await db.refresh(favorite)
    return favorite

async def remove_news_favorite(
        db: AsyncSession,
        user_id: int,
        news_id: int
):
    query = delete(Favorite).where(
        Favorite.user_id == user_id,
        Favorite.news_id == news_id
    )
    result = await db.execute(query)
    await db.commit()
    return result.rowcount() > 0

# 获取收藏列表:获取某个用户的收藏列表 -> 分页功能
async def get_favorite_list(
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        page_size: int = 10
):
    count_query = select(func.count()).where(Favorite.user_id == user_id)
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()

    # ORM联表查询的写法
    # select(查询的主体模型类, 字段重命名).join(join的模型类, join的条件)
    # 获取收藏列表 - 联表查询 join() + 收藏时间排序 + 分页
    # 新闻对象， 收藏时间， 收藏ID
    query = (select(News, Favorite.created_at.label("favorite_time"), Favorite.id.label("favorite_id"))
             .join(Favorite, News.id == Favorite.news_id)
             .where(Favorite.user_id == user_id)
             .order_by(Favorite.created_at.desc())
             .offset(page_size * (page - 1))
             .limit(page_size)
             )
    result = await db.execute(query)
    rows = result.all()
    return rows, total

# 清空收藏列表
async def remove_all_favorites(
        db: AsyncSession,
        user_id: int,
):
    query = delete(Favorite).where(Favorite.user_id == user_id)
    result = await db.execute(query)
    await db.commit()
    return result.rowcount or 0