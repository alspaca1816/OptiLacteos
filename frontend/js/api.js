/**
 * OptiLácteos — cliente HTTP de la API.
 * Único punto de contacto con el backend; sin lógica de presentación.
 */
"use strict";

const API = (() => {

  /** Lanza con el cuerpo de error uniforme {"error": {...}} si aplica. */
  async function _lanzarSiError(respuesta) {
    if (respuesta.ok) return;
    let cuerpo = null;
    try { cuerpo = await respuesta.json(); } catch (_) { /* sin cuerpo JSON */ }
    if (cuerpo && cuerpo.error) {
      const e = new Error(cuerpo.error.mensaje || "Error de la API");
      e.codigo = cuerpo.error.codigo || "ERROR";
      e.detalles = cuerpo.error.detalles || [];
      e.resultado = cuerpo.resultado || null;   // trazabilidad de ERROR_SOLVER
      throw e;
    }
    const e = new Error(`La API respondió ${respuesta.status} (${respuesta.statusText})`);
    e.codigo = "HTTP_" + respuesta.status;
    e.detalles = [];
    throw e;
  }

  async function get(ruta) {
    const respuesta = await fetch(ruta, { headers: { "Accept": "application/json" } });
    await _lanzarSiError(respuesta);
    return respuesta.json();
  }

  async function post(ruta, cuerpo) {
    const respuesta = await fetch(ruta, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify(cuerpo),
    });
    await _lanzarSiError(respuesta);
    return respuesta.json();
  }

  return {
    /** GET /api/salud */
    salud: () => get("/api/salud"),
    /** GET /api/escenario-base */
    escenarioBase: () => get("/api/escenario-base"),
    /** POST /api/optimizar */
    optimizar: (peticion) => post("/api/optimizar", peticion),
  };
})();
