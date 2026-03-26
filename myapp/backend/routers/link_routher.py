import os

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from myapp.backend.db.connect import create_session
from myapp.backend.models import LinkCreate
from myapp.backend.redis_client import redis_client
from myapp.backend.shemas import Link


load_dotenv()
router = APIRouter(prefix="/links")

CHARS = os.getenv("CHARS")
BASE = int(os.getenv("BASE"))
MOD = int(os.getenv("MOD"))
A = int(os.getenv("A"))
B = int(os.getenv("B"))


def encode_base62(num: int) -> str:
    if num == 0:
        return CHARS[0]

    result = []
    while num > 0:
        result.append(CHARS[num % BASE])
        num //= BASE

    return ''.join(reversed(result))

def encode_id(id_: int) -> str:
    obfuscated = (id_ * A + B) % MOD
    return encode_base62(obfuscated)


@router.get("/{short_code}")
async def get_link(short_code: str, session: AsyncSession = Depends(create_session)):
    cached_url = await redis_client.get(f"code:{short_code}")
    if cached_url:
        await session.execute(
            update(Link)
            .where(Link.short_code == short_code)
            .values(clicks=Link.clicks + 1)
        )
        await session.commit()
        return RedirectResponse(url=cached_url)

    stmt = select(Link).where(Link.short_code == short_code)
    result = await session.execute(stmt)
    link = result.scalar_one_or_none()

    if not link:
        raise HTTPException(status_code=404, detail="Short code not found")

    link.clicks += 1
    await session.commit()

    await redis_client.set(f"code:{short_code}", link.link_orig, ex=86400)
    await redis_client.set(f"url:{link.link_orig}", short_code, ex=86400)

    return RedirectResponse(url=link.link_orig)


@router.post("/")
async def post_orig_link(data: LinkCreate, session: AsyncSession = Depends(create_session)):
    orig_url = data.url

    cached_code = await redis_client.get(f"url:{orig_url}")
    if cached_code:
        return {
            "short_code": cached_code,
            "url": f"http://localhost:8000/links/{cached_code}"
        }

    stmt = select(Link).where(Link.link_orig == orig_url)
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        await redis_client.set(f"url:{orig_url}", existing.short_code, ex=86400)
        await redis_client.set(f"code:{existing.short_code}", orig_url, ex=86400)

        return {
            "short_code": existing.short_code,
            "url": f"http://localhost:8000/links/{existing.short_code}"
        }

    new_link = Link(link_orig=orig_url)

    session.add(new_link)
    await session.commit()
    await session.refresh(new_link)

    short_code = encode_id(new_link.id)
    new_link.short_code = short_code

    await session.commit()

    await redis_client.set(f"url:{orig_url}", short_code, ex=86400)
    await redis_client.set(f"code:{short_code}", orig_url, ex=86400)

    return {
        "short_code": short_code,
        "url": f"http://localhost:8000/links/{short_code}"
    }
