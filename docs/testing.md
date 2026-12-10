# Pruebas y QA — JUSTICE-IA

## Pruebas automáticas actuales (Fase 2)
- **Backend:** `pytest` en `backend/tests/`.
- **Frontend:** Verificación de tipado `tsc --noEmit` y compilación `npm run build`.
- **Seguridad en CI:** Detección de secretos con `gitleaks` en cada push/PR.

## Pruebas planificadas (Fases 3 a 10)
- Aislamiento y control de acceso (IDOR / RLS).
- Motor determinista de términos (prescripción, caducidad, días hábiles y festivos).
- Banco de 15 casos jurídicos críticos y verificador de citas (0 citas inventadas).
- Accesibilidad WCAG 2.2 AA con Playwright + `axe-core`.
