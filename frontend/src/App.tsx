import { useState } from "react";

type TabKey = "asistente" | "normativa" | "terminos" | "expedientes";

interface NormItem {
  id: string;
  doc_kind: string;
  specialty: string;
  norm_number: string;
  norm_year: number;
  title: string;
  official_url: string;
  current_status: string;
}

interface AssistantSections {
  resumen_consulta: string;
  problema_juridico: string;
  hechos_conocidos: string[];
  informacion_faltante: string[];
  normativa_aplicable: Array<{
    norma: string;
    estado_vigencia: string;
    verification_status: string;
    official_url?: string;
  }>;
  analisis: string;
  alternativas_disponibles: string[];
  riesgos: string[];
  proximos_pasos: string[];
  fuentes_consultadas: string[];
  limitaciones: string;
}

interface AssistantResponse {
  run_id: string;
  mode: string;
  reference_date: string;
  disclaimer: string;
  sections: AssistantSections;
}

interface DeadlineResponse {
  status: string;
  rule_code: string;
  norm_reference: string;
  calculated_due_date: string | null;
  missing_data?: string[];
  assumptions: string;
  verification_status: string;
}

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000/api/v1";

const SPECIALTIES = [
  { value: "", label: "Todas las especialidades piloto" },
  { value: "CONSTITUCIONAL_PETICION", label: "Constitucional y Derecho de Petición" },
  { value: "LABORAL", label: "Derecho Laboral Individual" },
  { value: "CONSUMIDOR", label: "Derecho del Consumidor" },
  { value: "TRANSITO", label: "Tránsito y Convivencia" },
];

const DEADLINE_RULES = [
  { code: "PET_GENERAL_15D", label: "Derecho de petición general (15 días hábiles - Ley 1755/2015)" },
  { code: "PET_DOCS_10D", label: "Petición de documentos (10 días hábiles - Ley 1755/2015)" },
  { code: "PET_CONSULTA_30D", label: "Consulta a autoridades (30 días hábiles - Ley 1755/2015)" },
  { code: "TUTELA_FALLO_10D", label: "Fallo de tutela (10 días hábiles - Decreto 2591/1991)" },
  { code: "CONS_RETRACTO_5D", label: "Derecho de retracto (5 días hábiles - Ley 1480/2011)" },
  { code: "CONS_RECLAMO_15D", label: "Reclamación directa consumidor (15 días hábiles - Ley 1480/2011)" },
  { code: "LAB_PRESCRIPCION_3A", label: "Prescripción laboral general (3 años - Art. 488 CST)" },
  { code: "TRANS_IMPUGNACION_5D", label: "Comparendo en vía (5 días hábiles - Art. 136 Ley 769/2002)" },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<TabKey>("asistente");
  const [query, setQuery] = useState("");
  const [specialty, setSpecialty] = useState("");
  const [loading, setLoading] = useState(false);
  const [slowNotice, setSlowNotice] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [assistantResult, setAssistantResult] = useState<AssistantResponse | null>(null);

  const [norms, setNorms] = useState<NormItem[]>([]);
  const [ruleCode, setRuleCode] = useState("PET_GENERAL_15D");
  const [startDate, setStartDate] = useState("");
  const [deadlineResult, setDeadlineResult] = useState<DeadlineResponse | null>(null);

  async function runWithColdStartNotice<T>(fn: () => Promise<T>): Promise<T> {
    setSlowNotice(false);
    const timer = window.setTimeout(() => setSlowNotice(true), 3000);
    try {
      return await fn();
    } finally {
      window.clearTimeout(timer);
      setSlowNotice(false);
    }
  }

  async function handleAssistantSubmit(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    setLoading(true);
    try {
      const data = await runWithColdStartNotice(async () => {
        const res = await fetch(`${API_BASE}/assistant/query`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query, specialty: specialty || null }),
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "No fue posible procesar la consulta.");
        return body as AssistantResponse;
      });
      setAssistantResult(data);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error de conexión con el servidor.");
    } finally {
      setLoading(false);
    }
  }

  async function loadNorms() {
    setErrorMsg(null);
    setLoading(true);
    try {
      const data = await runWithColdStartNotice(async () => {
        const qs = specialty ? `?specialty=${encodeURIComponent(specialty)}` : "";
        const res = await fetch(`${API_BASE}/legal-documents${qs}`);
        if (!res.ok) throw new Error("Error al consultar el catálogo normativo.");
        return (await res.json()) as NormItem[];
      });
      setNorms(data);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error al cargar normativa.");
    } finally {
      setLoading(false);
    }
  }

  async function handleDeadlineSubmit(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    setLoading(true);
    try {
      const data = await runWithColdStartNotice(async () => {
        const res = await fetch(`${API_BASE}/deadlines/calculate`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            rule_code: ruleCode,
            start_date: startDate || null,
          }),
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Error al calcular el término.");
        return body as DeadlineResponse;
      });
      setDeadlineResult(data);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error de conexión.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ fontFamily: "Inter, system-ui, sans-serif", backgroundColor: "#F8FAFC", color: "#0F172A", minHeight: "100vh" }}>
      <header style={{ backgroundColor: "#0F2942", color: "#FFFFFF", padding: "1.25rem 1.5rem" }}>
        <div style={{ maxWidth: "960px", margin: "0 auto", display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: "1rem", alignItems: "center" }}>
          <div>
            <h1 style={{ margin: 0, fontSize: "1.5rem", letterSpacing: "0.02em" }}>JUSTICE-IA</h1>
            <p style={{ margin: "0.25rem 0 0", fontSize: "0.9rem", color: "#CBD5E1" }}>
              Orientación e investigación jurídica verificable para Colombia · Modo Piloto Gratuito
            </p>
          </div>
          <span style={{ backgroundColor: "#1B6B52", padding: "0.35rem 0.75rem", borderRadius: "999px", fontSize: "0.8rem", fontWeight: 600 }}>
            Beta Documental · Sin PII
          </span>
        </div>
      </header>

      <nav aria-label="Secciones principales" style={{ backgroundColor: "#FFFFFF", borderBottom: "1px solid #E2E8F0" }}>
        <div style={{ maxWidth: "960px", margin: "0 auto", display: "flex", gap: "0.5rem", padding: "0.75rem 1.5rem", flexWrap: "wrap" }}>
          {(
            [
              ["asistente", "Asistente Jurídico"],
              ["normativa", "Normativa y Vigencia"],
              ["terminos", "Términos y Vencimientos"],
              ["expedientes", "Mis Expedientes"],
            ] as Array<[TabKey, string]>
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => {
                setActiveTab(key);
                if (key === "normativa" && norms.length === 0) void loadNorms();
              }}
              style={{
                padding: "0.5rem 1rem",
                borderRadius: "6px",
                border: "1px solid #CBD5E1",
                backgroundColor: activeTab === key ? "#0F2942" : "#FFFFFF",
                color: activeTab === key ? "#FFFFFF" : "#0F172A",
                fontWeight: 600,
                cursor: "pointer",
              }}
            >
              {label}
            </button>
          ))}
        </div>
      </nav>

      <main style={{ maxWidth: "960px", margin: "1.5rem auto", padding: "0 1.5rem 3rem" }}>
        <div role="status" aria-live="polite">
          {slowNotice && (
            <div style={{ backgroundColor: "#FEF3C7", color: "#92400E", padding: "0.75rem 1rem", borderRadius: "8px", marginBottom: "1rem", border: "1px solid #F59E0B" }}>
              Despertando servidor gratuito de pruebas (puede tomar hasta 45 segundos)...
            </div>
          )}
          {errorMsg && (
            <div style={{ backgroundColor: "#FEE2E2", color: "#991B1B", padding: "0.75rem 1rem", borderRadius: "8px", marginBottom: "1rem", border: "1px solid #EF4444" }}>
              {errorMsg}
            </div>
          )}
        </div>

        {activeTab === "asistente" && (
          <section style={{ backgroundColor: "#FFFFFF", padding: "1.5rem", borderRadius: "10px", border: "1px solid #E2E8F0" }}>
            <h2 style={{ marginTop: 0, color: "#0F2942" }}>Consulta Jurídica Estructurada</h2>
            <p style={{ color: "#475569", fontSize: "0.95rem" }}>
              Describe tu situación sin incluir números de cédula, teléfonos ni correos personales. Todas las citas se verifican contra el corpus oficial antes de mostrarse.
            </p>
            <form onSubmit={handleAssistantSubmit} style={{ display: "grid", gap: "1rem" }}>
              <label style={{ display: "grid", gap: "0.35rem", fontWeight: 600 }}>
                Especialidad piloto
                <select
                  value={specialty}
                  onChange={(e) => setSpecialty(e.target.value)}
                  style={{ padding: "0.6rem", borderRadius: "6px", border: "1px solid #CBD5E1" }}
                >
                  {SPECIALTIES.map((s) => (
                    <option key={s.value} value={s.value}>{s.label}</option>
                  ))}
                </select>
              </label>

              <label style={{ display: "grid", gap: "0.35rem", fontWeight: 600 }}>
                Situación o pregunta jurídica
                <textarea
                  rows={4}
                  required
                  minLength={5}
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Ejemplo: Presenté un derecho de petición ante una entidad pública hace 18 días hábiles y no me han respondido."
                  style={{ padding: "0.75rem", borderRadius: "6px", border: "1px solid #CBD5E1", fontFamily: "inherit" }}
                />
              </label>

              <button
                type="submit"
                disabled={loading}
                style={{
                  backgroundColor: "#0F2942",
                  color: "#FFFFFF",
                  padding: "0.75rem 1.25rem",
                  borderRadius: "6px",
                  border: "none",
                  fontWeight: 600,
                  cursor: "pointer",
                  width: "fit-content",
                }}
              >
                {loading ? "Verificando fuentes..." : "Consultar orientación"}
              </button>
            </form>

            {assistantResult && (
              <article style={{ marginTop: "1.5rem", borderTop: "2px solid #E2E8F0", paddingTop: "1.25rem", display: "grid", gap: "0.9rem" }}>
                <div style={{ backgroundColor: "#FEF3C7", color: "#92400E", padding: "0.65rem 0.9rem", borderRadius: "6px", fontSize: "0.9rem" }}>
                  <strong>Aviso:</strong> {assistantResult.disclaimer}
                </div>
                <div>
                  <strong>Problema jurídico:</strong> {assistantResult.sections.problema_juridico}
                </div>
                <div>
                  <strong>Análisis fundamentado:</strong>
                  <p style={{ margin: "0.35rem 0 0", lineHeight: 1.6 }}>{assistantResult.sections.analisis}</p>
                </div>
                <div>
                  <strong>Normativa verificada:</strong>
                  {assistantResult.sections.normativa_aplicable.length === 0 ? (
                    <p style={{ color: "#991B1B" }}>Sin normativa verificada coincidente en el corpus piloto.</p>
                  ) : (
                    <ul>
                      {assistantResult.sections.normativa_aplicable.map((n, idx) => (
                        <li key={idx}>
                          <span>{n.norma}</span> — <strong>{n.estado_vigencia}</strong> ({n.verification_status}){" "}
                          {n.official_url && (
                            <a href={n.official_url} target="_blank" rel="noreferrer">
                              Fuente oficial
                            </a>
                          )}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
                <div>
                  <strong>Información faltante:</strong> {assistantResult.sections.informacion_faltante.join("; ")}
                </div>
                <div>
                  <strong>Riesgos:</strong> {assistantResult.sections.riesgos.join("; ")}
                </div>
                <div>
                  <strong>Limitaciones:</strong> {assistantResult.sections.limitaciones}
                </div>
              </article>
            )}
          </section>
        )}

        {activeTab === "normativa" && (
          <section style={{ backgroundColor: "#FFFFFF", padding: "1.5rem", borderRadius: "10px", border: "1px solid #E2E8F0" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem" }}>
              <h2 style={{ margin: 0, color: "#0F2942" }}>Normativa Oficial Piloto</h2>
              <button type="button" onClick={() => void loadNorms()} style={{ padding: "0.5rem 0.9rem", borderRadius: "6px", border: "1px solid #0F2942", backgroundColor: "#FFFFFF", color: "#0F2942", fontWeight: 600, cursor: "pointer" }}>
                Actualizar listado
              </button>
            </div>
            <ul style={{ marginTop: "1rem", display: "grid", gap: "0.75rem", listStyle: "none", padding: 0 }}>
              {norms.map((n) => (
                <li key={n.id} style={{ padding: "0.9rem", border: "1px solid #E2E8F0", borderRadius: "8px" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem", flexWrap: "wrap" }}>
                    <strong>{n.title}</strong>
                    <span
                      style={{
                        fontSize: "0.8rem",
                        fontWeight: 700,
                        padding: "0.2rem 0.55rem",
                        borderRadius: "999px",
                        backgroundColor: n.current_status === "VIGENTE" ? "#DCFCE7" : "#FEE2E2",
                        color: n.current_status === "VIGENTE" ? "#166534" : "#991B1B",
                      }}
                    >
                      {n.current_status}
                    </span>
                  </div>
                  <div style={{ fontSize: "0.85rem", color: "#475569", marginTop: "0.35rem" }}>
                    Especialidad: {n.specialty} ·{" "}
                    <a href={n.official_url} target="_blank" rel="noreferrer">
                      Consultar fuente oficial
                    </a>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        )}

        {activeTab === "terminos" && (
          <section style={{ backgroundColor: "#FFFFFF", padding: "1.5rem", borderRadius: "10px", border: "1px solid #E2E8F0" }}>
            <h2 style={{ marginTop: 0, color: "#0F2942" }}>Calculadora Determinista de Términos (Colombia)</h2>
            <p style={{ color: "#475569", fontSize: "0.95rem" }}>
              Este módulo utiliza reglas legales exactas y el calendario oficial de festivos de Colombia (Ley 51 de 1983), nunca modelos generativos.
            </p>
            <form onSubmit={handleDeadlineSubmit} style={{ display: "grid", gap: "1rem", maxWidth: "560px" }}>
              <label style={{ display: "grid", gap: "0.35rem", fontWeight: 600 }}>
                Regla legal aplicable
                <select value={ruleCode} onChange={(e) => setRuleCode(e.target.value)} style={{ padding: "0.6rem", borderRadius: "6px", border: "1px solid #CBD5E1" }}>
                  {DEADLINE_RULES.map((r) => (
                    <option key={r.code} value={r.code}>{r.label}</option>
                  ))}
                </select>
              </label>

              <label style={{ display: "grid", gap: "0.35rem", fontWeight: 600 }}>
                Fecha inicial del hecho activador (radicación / notificación / entrega)
                <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} style={{ padding: "0.6rem", borderRadius: "6px", border: "1px solid #CBD5E1" }} />
              </label>

              <button type="submit" disabled={loading} style={{ backgroundColor: "#1B6B52", color: "#FFFFFF", padding: "0.7rem 1.2rem", borderRadius: "6px", border: "none", fontWeight: 600, cursor: "pointer", width: "fit-content" }}>
                Calcular vencimiento
              </button>
            </form>

            {deadlineResult && (
              <div style={{ marginTop: "1.25rem", padding: "1rem", borderRadius: "8px", border: "1px solid #CBD5E1", backgroundColor: "#F8FAFC" }}>
                <p style={{ margin: 0 }}>
                  <strong>Estado:</strong> {deadlineResult.status} ({deadlineResult.norm_reference})
                </p>
                {deadlineResult.calculated_due_date ? (
                  <p style={{ margin: "0.5rem 0 0", fontSize: "1.1rem", color: "#1B6B52", fontWeight: 700 }}>
                    Fecha límite estimada: {deadlineResult.calculated_due_date}
                  </p>
                ) : (
                  <p style={{ margin: "0.5rem 0 0", color: "#92400E" }}>
                    No se puede emitir fecha definitiva. Faltan datos: {deadlineResult.missing_data?.join(", ")}
                  </p>
                )}
                <p style={{ margin: "0.5rem 0 0", fontSize: "0.85rem", color: "#475569" }}>
                  <strong>Supuestos:</strong> {deadlineResult.assumptions}
                </p>
              </div>
            )}
          </section>
        )}

        {activeTab === "expedientes" && (
          <section style={{ backgroundColor: "#FFFFFF", padding: "1.5rem", borderRadius: "10px", border: "1px solid #E2E8F0" }}>
            <h2 style={{ marginTop: 0, color: "#0F2942" }}>Mis Expedientes y Documentos Privados (Próximamente)</h2>
            <p style={{ color: "#475569", lineHeight: 1.6 }}>
              Por cumplimiento de la Ley 1581 de 2012 y protección de información judicial reservada, la carga de expedientes privados y documentos personales está deshabilitada temporalmente en el modo piloto web gratuito hasta disponer de infraestructura aislada dedicada.
            </p>
          </section>
        )}
      </main>
    </div>
  );
}
