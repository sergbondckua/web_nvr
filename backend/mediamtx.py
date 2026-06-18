import httpx
from fastapi import HTTPException

# Адреса MediaMTX API
MEDIAMTX_API = "http://localhost:9997"


def get_stream_name(camera_id: int) -> str:
    """Генерує унікальну назву потоку для камери"""
    return f"camera{camera_id}"


async def add_stream(camera_id: int, rtsp_url: str) -> bool:
    """Додає новий потік в MediaMTX"""
    stream_name = get_stream_name(camera_id)

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{MEDIAMTX_API}/v3/config/paths/add/{stream_name}",
            json={
                "source": rtsp_url,
                "sourceOnDemand": True,
                "sourceOnDemandStartTimeout": "10s",
                "sourceOnDemandCloseAfter": "10s",
            }
        )

        if response.status_code not in (200, 201):
            raise HTTPException(
                status_code=500,
                detail=f"MediaMTX помилка: {response.text}"
            )

    return True


async def remove_stream(camera_id: int) -> bool:
    """Видаляє потік з MediaMTX"""
    stream_name = get_stream_name(camera_id)

    async with httpx.AsyncClient() as client:
        response = await client.delete(
            f"{MEDIAMTX_API}/v3/config/paths/delete/{stream_name}"
        )

        # 404 означає що потоку вже не було — це нормально
        if response.status_code not in (200, 204, 404):
            raise HTTPException(
                status_code=500,
                detail=f"MediaMTX помилка: {response.text}"
            )

    return True


async def update_stream(camera_id: int, rtsp_url: str) -> bool:
    """Оновлює потік в MediaMTX"""
    # Видаляємо старий і додаємо новий
    await remove_stream(camera_id)
    await add_stream(camera_id, rtsp_url)
    return True