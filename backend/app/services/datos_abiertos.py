from typing import Any

import httpx


SUIN_SOCRATA_ENDPOINT = "https://www.datos.gov.co/resource/fiev-nid6.json"


async def fetch_suin_catalog_sample(limit: int = 20, offset: int = 0) -> list[dict[str, Any]]:
    """Consulta el catálogo oficial de SUIN-Juriscol publicado en Datos Abiertos Colombia (API Socrata)."""
    params = {"$limit": limit, "$offset": offset}
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(SUIN_SOCRATA_ENDPOINT, params=params)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, list):
            return []
        return data
