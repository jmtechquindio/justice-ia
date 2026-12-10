# JUSTICE-IA

**Plataforma pública y gratuita de orientación, investigación y asistencia jurídica para Colombia.**

> [!IMPORTANT]
> **Estado del proyecto:** Fase 2 (Infraestructura base).  
> **Modo de operación:** Piloto Web Gratuito (Beta Documental sin revisión de abogado humano).  
> **Regla central:** Es preferible reconocer que no existe evidencia suficiente antes que proporcionar una respuesta jurídica incorrecta.

## Especialidades Piloto (Oleada 1)
1. Derecho Constitucional y Derecho de Petición
2. Derecho Laboral Individual
3. Derecho del Consumidor
4. Derecho de Tránsito y Convivencia (Policivo básico)

## Arquitectura (Modo Web \$0)
- **Frontend:** React + TypeScript + Vite + Tailwind CSS (Cloudflare Pages / GitHub Pages)
- **Backend:** Python + FastAPI (Monolito modular — Render / Koyeb Free Tier)
- **Base de datos y vectores:** PostgreSQL 16 + `pgvector` (Neon Free Tier en producción; Docker `pgvector/pgvector:pg16` en DEV)
- **Motor de IA:** Híbrido desacoplado (`Groq` principal + `Gemini Free` respaldo solo para normas públicas, sin PII)
- **Cálculo de términos:** Motor determinista en Python puro (nunca delegado al LLM)

## Inicio rápido en desarrollo (DEV)

1. Copia `.env.example` a `.env` y completa las variables locales (nunca subas `.env` al repositorio).
2. Levanta los servicios locales con Docker:
   ```bash
   docker compose up --build
   ```
3. Ejecuta las pruebas del backend:
   ```bash
   cd backend
   pytest
   ```

## Documentación
- [Arquitectura](docs/architecture.md)
- [Pruebas y QA](docs/testing.md)
- [Seguridad](SECURITY.md)
- [Cómo contribuir](CONTRIBUTING.md)
