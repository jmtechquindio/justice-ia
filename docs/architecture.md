# Arquitectura — JUSTICE-IA (Modo Piloto Web Gratuito)

## Capas principales
1. **Frontend (React + TypeScript + Vite + Tailwind CSS):** Alojado en Cloudflare Pages / GitHub Pages.
2. **Backend (FastAPI - Monolito Modular):** Alojado en Render / Koyeb Free Tier. Expone `/api/v1/*`.
3. **Base de datos y vectores (PostgreSQL 16 + `pgvector`):** Neon Free Tier (1 GB) con esquemas separados: `public_legal`, `app_core`, `security_audit`.
4. **Motor de IA desacoplado:** `Groq API` (principal, sin entrenamiento con prompts) y `Gemini API Free` (respaldo solo para normas públicas, cero PII).
5. **Motor determinista de términos:** Reglas en Python puro con calendario oficial colombiano.
