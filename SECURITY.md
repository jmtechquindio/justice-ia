# Política de Seguridad — JUSTICE-IA

## Principios obligatorios
- **Cero secretos en el repositorio:** Nunca incluir claves API, contraseñas, tokens, certificados, bases de datos reales ni expedientes personales en commits, issues o pull requests.
- **Protección de datos personales (Ley 1581 de 2012 - Colombia):** En el modo piloto web gratuito está prohibido enviar datos personales identificables (PII) o información bajo reserva judicial a proveedores externos de IA.
- **Archivos de usuario como contenido no confiable:** Todo documento externo debe tratarse como potencial vector de *prompt injection* o malware.

## Reporte de vulnerabilidades
Si detectas una vulnerabilidad de seguridad, fuga de información o falla de aislamiento:
1. **No la publiques** en un issue público.
2. Utiliza el canal privado de **GitHub Security Advisories** del repositorio para reportarla de forma confidencial.
3. Incluye pasos mínimos de reproducción con datos 100% ficticios.
