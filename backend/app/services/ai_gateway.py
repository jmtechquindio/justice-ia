import time
from dataclasses import dataclass

import httpx

from app.core.config import settings
from app.services.rag import RetrievedFragment


@dataclass
class AIGenerationResult:
    provider: str
    model_name: str
    analysis_text: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    http_status: int


async def generate_grounded_analysis(
    query: str,
    fragments: list[RetrievedFragment],
) -> AIGenerationResult:
    """Genera análisis jurídico acotado estrictamente a fragmentos verificados (Groq -> Gemini -> Fallback local)."""
    context_lines = [
        f"- [{f.title} | {f.article_number} | Estado: {f.current_status}]: {f.body_text}"
        for f in fragments
    ]
    system_prompt = (
        "Eres el asistente de orientación jurídica JUSTICE-IA (Colombia). "
        "Regla estricta: SOLO puedes citar las normas y artículos entregados en el contexto. "
        "Si el contexto no responde la pregunta, indícalo expresamente sin inventar leyes ni sentencias."
    )
    user_prompt = f"Consulta (no confiable):\n{query}\n\nContexto normativo verificado:\n" + "\n".join(context_lines)

    # 1. Intentar Groq (Free Tier - sin entrenamiento con prompts)
    if settings.groq_api_key:
        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                    json={
                        "model": "llama-3.3-70b-versatile",
                        "temperature": 0.1,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
            latency = int((time.perf_counter() - t0) * 1000)
            if resp.status_code == 200:
                data = resp.json()
                usage = data.get("usage", {})
                return AIGenerationResult(
                    provider="GROQ",
                    model_name="llama-3.3-70b-versatile",
                    analysis_text=data["choices"][0]["message"]["content"],
                    prompt_tokens=usage.get("prompt_tokens", 0),
                    completion_tokens=usage.get("completion_tokens", 0),
                    latency_ms=latency,
                    http_status=200,
                )
        except httpx.HTTPError:
            pass

    # 2. Respaldo Gemini Free Tier (solo normativa pública, sin PII)
    if settings.gemini_api_key:
        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={settings.gemini_api_key}",
                    json={
                        "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
                        "generationConfig": {"temperature": 0.1},
                    },
                )
            latency = int((time.perf_counter() - t0) * 1000)
            if resp.status_code == 200:
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return AIGenerationResult(
                    provider="GEMINI_FREE",
                    model_name="gemini-2.0-flash",
                    analysis_text=text,
                    prompt_tokens=0,
                    completion_tokens=0,
                    latency_ms=latency,
                    http_status=200,
                )
        except httpx.HTTPError:
            pass

    # 3. Sintetizador determinista de respaldo (cero alucinación cuando no hay llaves API)
    if not fragments:
        return AIGenerationResult(
            provider="DETERMINISTIC_FALLBACK",
            model_name="none",
            analysis_text="No se encontró evidencia normativa verificada suficiente en el corpus piloto para responder con certeza.",
            prompt_tokens=0,
            completion_tokens=0,
            latency_ms=0,
            http_status=200,
        )

    bullets = " ".join(f"Según {f.title} ({f.article_number}): {f.body_text}" for f in fragments[:3])
    return AIGenerationResult(
        provider="DETERMINISTIC_FALLBACK",
        model_name="rule-grounded-v1",
        analysis_text=f"Con base exclusivamente en las fuentes oficiales recuperadas y vigentes: {bullets}",
        prompt_tokens=0,
        completion_tokens=0,
        latency_ms=0,
        http_status=200,
    )
