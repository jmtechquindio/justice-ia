# Guía de Contribución — JUSTICE-IA

## Reglas antes de enviar un Pull Request
1. **Nunca subas secretos ni datos reales.** Verifica que `.env` y archivos locales estén ignorados.
2. **Rigor jurídico:** No agregues normas, artículos ni sentencias sin URL oficial verificable y estado de vigencia.
3. **Pruebas obligatorias:** Todo cambio en el backend debe incluir pruebas con `pytest` y pasar el flujo de CI.
4. **Cálculo de términos:** Las reglas de prescripción, caducidad y términos procesales deben implementarse de forma determinista en código y con casos de prueba, nunca delegadas a un LLM.
