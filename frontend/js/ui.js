/**
 * OptiLácteos — renderizado de la interfaz.
 * Funciones puras de presentación: reciben datos, pintan DOM.
 * Sin llamadas HTTP (eso vive en api.js) ni estado global (app.js).
 */
"use strict";

const UI = (() => {

  /* ---------- Formato es-CO ---------- */

  const fmtCOP = new Intl.NumberFormat("es-CO", {
    style: "currency", currency: "COP", maximumFractionDigits: 0,
  });
  const fmtNum = new Intl.NumberFormat("es-CO", { maximumFractionDigits: 2 });
  const fmtNum2 = new Intl.NumberFormat("es-CO", {
    minimumFractionDigits: 2, maximumFractionDigits: 2,
  });

  /** Cantidad sin decimales si es entera ("600"), con dos si no ("13,5"). */
  function cantidad(valor) {
    if (valor === null || valor === undefined) return "—";
    return Number.isInteger(Number(valor)) ? fmtNum.format(valor) : fmtNum2.format(valor);
  }

  /** "hace 12 ms" */
  function duracion(ms) {
    if (ms < 1000) return `${Math.round(ms)} ms`;
    return `${fmtNum2.format(ms / 1000)} s`;
  }

  /* ---------- Utilidades DOM ---------- */

  function $(id) { return document.getElementById(id); }

  function escapar(texto) {
    return String(texto ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));
  }

  function inputTexto(valor, extra = {}) {
    const attrs = Object.entries(extra)
      .map(([k, v]) => `${k}="${escapar(v)}"`).join(" ");
    return `<input type="text" inputmode="decimal" class="form-control form-control-sm" value="${escapar(valor ?? "")}" ${attrs}>`;
  }

  /** Acepta "1234", "1234,5" y "1234.5". null si está vacío o no es número. */
  function parsearNumero(texto) {
    if (texto === null || texto === undefined) return null;
    const limpio = String(texto).trim().replace(/\s/g, "").replace(",", ".");
    if (limpio === "") return null;
    const n = Number(limpio);
    return Number.isFinite(n) ? n : null;
  }

  /* =====================================================================
     FORMULARIO DE PARÁMETROS
     ===================================================================== */

  const ETIQUETAS_ESTADO = {
    OPTIMO: "ÓPTIMO",
    INViable: "INVIABLE",
    NO_ACOTADO: "NO ACOTADO",
    SIN_SOLUCION: "SIN SOLUCIÓN",
    ERROR_SOLVER: "ERROR DEL SOLVER",
  };

  const ICONOS_ESTADO = {
    OPTIMO: '<svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="8" cy="8" r="6.6" stroke="currentColor" stroke-width="1.6"/><path d="m5.2 8.3 1.9 1.9 3.7-4.2" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    INViable: '<svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="8" cy="8" r="6.6" stroke="currentColor" stroke-width="1.6"/><path d="m5.8 5.8 4.4 4.4M10.2 5.8l-4.4 4.4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>',
    NO_ACOTADO: '<svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M3 13 13 3M13 3H7.5M13 3v5.5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    SIN_SOLUCION: '<svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="8" cy="8" r="6.6" stroke="currentColor" stroke-width="1.6"/><path d="M8 7v4.2" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><circle cx="8" cy="4.7" r=".9" fill="currentColor"/></svg>',
    ERROR_SOLVER: '<svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M8 2.6 14.4 13.4H1.6L8 2.6Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M8 6.8v2.8" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><circle cx="8" cy="11.5" r=".85" fill="currentColor"/></svg>',
  };

  function filaProducto(p = {}) {
    return `<tr>
      <td><input type="text" class="form-control form-control-sm codigo" data-campo="codigo" value="${escapar(p.codigo ?? "")}" placeholder="leche" aria-label="Código del producto"></td>
      <td><input type="text" class="form-control form-control-sm" data-campo="nombre" value="${escapar(p.nombre ?? "")}" placeholder="Leche" aria-label="Nombre del producto"></td>
      <td><input type="text" class="form-control form-control-sm" data-campo="unidad" value="${escapar(p.unidad ?? "")}" placeholder="L" aria-label="Unidad" style="max-width:5rem"></td>
      <td>${inputTexto(p.margen, { "data-campo": "margen", placeholder: "900", "aria-label": "Margen de contribución por unidad" })}</td>
      <td>${inputTexto(p.demanda_max, { "data-campo": "demanda_max", placeholder: "600", "aria-label": "Demanda máxima diaria (vacío = sin tope)" })}</td>
      <td>${inputTexto(p.demanda_min ?? 0, { "data-campo": "demanda_min", placeholder: "0", "aria-label": "Demanda mínima diaria" })}</td>
      <td class="text-center"><button class="btn btn-sm btn-outline-danger btn-quitar" type="button" title="Quitar producto" aria-label="Quitar producto">&times;</button></td>
    </tr>`;
  }

  function filaRecurso(r = {}) {
    return `<tr>
      <td><input type="text" class="form-control form-control-sm codigo" data-campo="codigo" value="${escapar(r.codigo ?? "")}" placeholder="leche" aria-label="Código del recurso"></td>
      <td><input type="text" class="form-control form-control-sm" data-campo="nombre" value="${escapar(r.nombre ?? "")}" placeholder="Leche cruda" aria-label="Nombre del recurso"></td>
      <td><input type="text" class="form-control form-control-sm" data-campo="unidad" value="${escapar(r.unidad ?? "")}" placeholder="L" aria-label="Unidad" style="max-width:5rem"></td>
      <td>${inputTexto(r.disponibilidad, { "data-campo": "disponibilidad", placeholder: "1000", "aria-label": "Disponibilidad diaria" })}</td>
      <td class="text-center"><button class="btn btn-sm btn-outline-danger btn-quitar" type="button" title="Quitar recurso" aria-label="Quitar recurso">&times;</button></td>
    </tr>`;
  }

  /** Lee las filas de productos/recursos del DOM. */
  function leerTabla(idTabla) {
    const filas = [];
    for (const tr of document.querySelectorAll(`#${idTabla} tr`)) {
      const celda = {};
      for (const input of tr.querySelectorAll("input[data-campo]")) {
        celda[input.dataset.campo] = input.value.trim();
      }
      filas.push(celda);
    }
    return filas;
  }

  /**
   * Redibuja la matriz de consumos preservando los valores ya digitados.
   * filas: [{codigo}], columnas: [{codigo}].
   */
  function pintarMatrizConsumos(productos, recursos) {
    // Preservar valores actuales antes de redibujar.
    const actuales = {};
    for (const tr of document.querySelectorAll("#cuerpo-consumos tr")) {
      const prod = tr.dataset.producto;
      for (const input of tr.querySelectorAll("input[data-recurso]")) {
        if (input.value.trim() !== "") actuales[`${prod}::${input.dataset.recurso}`] = input.value.trim();
      }
    }

    const encabezado = `<tr><th>Producto \\ Recurso</th>${
      recursos.map((r) => `<th>${escapar(r.codigo)}</th>`).join("")
    }<th></th></tr>`;

    const cuerpo = productos.map((p) => {
      const celdas = recursos.map((r) => {
        const valor = actuales[`${p.codigo}::${r.codigo}`] ?? "";
        return `<td>${inputTexto(valor, {
          "data-recurso": r.codigo, placeholder: "0",
          "aria-label": `Consumo de ${r.codigo} por unidad de ${p.codigo}`,
        })}</td>`;
      }).join("");
      return `<tr data-producto="${escapar(p.codigo)}"><th scope="row">${escapar(p.codigo)}</th>${celdas}<td></td></tr>`;
    }).join("");

    $("encabezado-consumos").innerHTML = encabezado;
    $("cuerpo-consumos").innerHTML =
      cuerpo || `<tr><td class="text-body-secondary small" colspan="99">Defina primero al menos un producto.</td></tr>`;
  }

  /* =====================================================================
     RESULTADOS
     ===================================================================== */

  function badgeEstado(estado, conId = false) {
    const texto = ETIQUETAS_ESTADO[estado] || estado;
    const id = conId ? ' id="badge-estado-solver"' : "";
    return `<span${id} class="badge chip-estado estado-${escapar(estado)}">${ICONOS_ESTADO[estado] || ""}${texto}</span>`;
  }

  function mostrarEstadoInicial(visible) {
    $("estado-inicial").classList.toggle("d-none", !visible);
    $("panel-resultado").classList.toggle("d-none", visible);
  }

  /** Cabecera de estado: badges y huella de parámetros. */
  function pintarCabeceraResultado(r) {
    const panel = $("panel-resultado");
    if (panel) panel.dataset.estado = r.estado_solver;
    $("badge-estado-solver").outerHTML = badgeEstado(r.estado_solver, true);
    $("badge-estado-ejecucion").textContent =
      r.estado_ejecucion === "COMPLETADA" ? "Ejecución completada" : "Ejecución fallida";
    $("badge-duracion").textContent = `Resuelto en ${duracion(r.duracion_ms)}`;
    $("texto-fingerprint").innerHTML =
      `Huella de parámetros <span class="mono">${escapar(r.fingerprint.slice(0, 16))}…</span>`;
  }

  /** KPIs superiores (solo óptimo). */
  function pintarKpis(r) {
    $("kpis").classList.remove("d-none");
    $("kpi-z").textContent = fmtCOP.format(r.z);
    const activas = r.restricciones.filter((x) => x.activa).length;
    $("kpi-activas").textContent = activas;
    $("kpi-activas-detalle").textContent = `de ${r.restricciones.length} restricciones`;
    const v = r.verificacion;
    if (v && v.correcta) {
      $("kpi-verificacion").innerHTML = `<span class="text-success">Correcta</span>`;
      $("kpi-verificacion-detalle").textContent =
        `Z recalculado ${fmtCOP.format(v.z_recalculado)} = Z del solver`;
    } else {
      $("kpi-verificacion").innerHTML = `<span class="text-danger">Inconsistente</span>`;
      $("kpi-verificacion-detalle").textContent = "revise el detalle de la verificación";
    }
  }

  /** Plan de producción con barras (CSS puro). */
  function pintarProduccion(r, productos) {
    $("tarjeta-produccion").classList.remove("d-none");
    const porCodigo = Object.fromEntries(productos.map((p) => [p.codigo, p]));
    const maximo = Math.max(...Object.values(r.cantidades), 1e-9);

    const filas = Object.entries(r.cantidades).map(([codigo, valor]) => {
      const p = porCodigo[codigo] || { nombre: codigo, unidad: "", margen: 0 };
      const aporte = (p.margen || 0) * valor;
      const vr = r.valores_reducidos[codigo] ?? 0;
      return `<tr>
        <td>${escapar(p.nombre || codigo)} <span class="text-body-secondary small">(${escapar(codigo)})</span></td>
        <td class="text-end fw-semibold">${cantidad(valor)} ${escapar(p.unidad)}</td>
        <td class="text-end">${fmtCOP.format(p.margen || 0)}</td>
        <td class="text-end">${fmtCOP.format(aporte)}</td>
        <td class="text-end">${Math.abs(vr) < 1e-9 ? "0" : fmtNum2.format(vr)}</td>
      </tr>`;
    }).join("");
    $("tabla-produccion").innerHTML = filas;

    $("barras-produccion").innerHTML = Object.entries(r.cantidades)
      .map(([codigo, valor]) => {
        const p = porCodigo[codigo] || { nombre: codigo, unidad: "" };
        const ancho = Math.max(1.5, (valor / maximo) * 100);
        return `<div class="barra-fila">
          <div class="small text-truncate" title="${escapar(p.nombre || codigo)}">${escapar(p.nombre || codigo)}</div>
          <div class="barra-pista"><div class="barra-relleno" style="width:${ancho.toFixed(1)}%"></div></div>
          <div class="barra-valor small">${cantidad(valor)} ${escapar(p.unidad)}</div>
        </div>`;
      }).join("");
  }

  /** Tabla de restricciones con holguras y duales. */
  function pintarRestricciones(r, productos, recursos) {
    $("tarjeta-restricciones").classList.remove("d-none");
    const unidadProducto = Object.fromEntries(productos.map((p) => [p.codigo, p.unidad]));
    const unidadRecurso = Object.fromEntries(recursos.map((x) => [x.codigo, x.unidad]));

    $("tabla-restricciones").innerHTML = r.restricciones.map((c) => {
      const unidad = c.tipo === "RECURSO" ? (unidadRecurso[c.codigo] || "") : (unidadProducto[c.codigo] || "");
      const dual = (c.precio_dual !== null && c.precio_dual !== undefined)
        ? fmtCOP.format(Math.abs(c.precio_dual)) : "—";
      return `<tr class="${c.activa ? "restriccion-activa" : ""}">
        <td><span class="fw-semibold">${escapar(c.nombre)}</span>
          <div class="descripcion-restriccion">${escapar(c.descripcion)}</div></td>
        <td class="text-end celda-numerica">${cantidad(c.valor_izquierdo)} / ${cantidad(c.lado_derecho)} <span class="text-body-secondary">${escapar(unidad)}</span></td>
        <td class="text-end celda-numerica">${cantidad(c.holgura)} <span class="text-body-secondary">${escapar(unidad)}</span></td>
        <td class="text-center">${c.activa
          ? '<span class="chip chip-activa">Activa</span>'
          : '<span class="chip chip-holgura">Holgura</span>'}</td>
        <td class="text-end" title="Cambio del margen por unidad adicional (rango de validez)">${dual}</td>
      </tr>`;
    }).join("");
  }

  /** Barras de utilización de recursos. */
  function pintarUtilizacion(lista) {
    if (!lista || !lista.length) return;
    $("tarjeta-utilizacion").classList.remove("d-none");
    $("barras-utilizacion").innerHTML = lista.map((u) => {
      const pct = Math.min(100, Math.max(0, u.porcentaje));
      const saturada = u.porcentaje >= 99.5;
      return `<div class="util-fila">
        <div class="d-flex justify-content-between small mb-1">
          <span class="fw-semibold">${escapar(u.nombre)}</span>
          <span class="text-body-secondary">
            ${cantidad(u.usado)} de ${cantidad(u.disponible)} ${escapar(u.unidad)} ·
            <strong class="${saturada ? "text-danger" : "text-success"}">${fmtNum.format(u.porcentaje)}%</strong>
          </span>
        </div>
        <div class="barra-pista"><div class="barra-relleno ${saturada ? "saturada" : ""}" style="width:${pct.toFixed(1)}%"></div></div>
      </div>`;
    }).join("");
  }

  /** Certificados: verificación independiente y enumeración de vértices. */
  function pintarCertificados(r) {
    $("tarjeta-certificados").classList.remove("d-none");
    const li = (clase, texto) => `<li class="${clase}">${texto}</li>`;

    // Verificación independiente.
    const v = r.verificacion;
    if (v) {
      const items = [];
      items.push(li(v.consistente_z ? "ok" : "fallo",
        `Z del solver (${fmtCOP.format(v.z_solver)}) = Z recalculado (${fmtCOP.format(v.z_recalculado)})`));
      items.push(li(v.todas_satisfechas ? "ok" : "fallo", "Todas las restricciones se cumplen en la solución"));
      items.push(li(v.no_negatividad_ok ? "ok" : "fallo", "No negatividad de todas las variables"));
      items.push(li(v.correcta ? "ok" : "fallo",
        v.correcta ? "La solución es aritméticamente coherente y factible"
                   : "La verificación detectó inconsistencias: no use este resultado"));
      $("lista-verificacion").innerHTML = items.join("");
      $("lista-verificacion").className = "list-unstyled mb-0 lista-certificados";
    }

    // Enumeración exhaustiva de vértices.
    const c = r.certificado_optimalidad;
    if (c) {
      const e = c.enumeracion;
      const items = [];
      if (e.omitida) {
        items.push(li("info", escapar(e.motivo_omision)));
      } else {
        items.push(li(c.coincide ? "ok" : "fallo",
          c.coincide
            ? `El mejor vértice encontrado (${fmtCOP.format(c.z_enumeracion)}) coincide con el Z del solver: optimalidad confirmada`
            : `El mejor vértice (${fmtCOP.format(c.z_enumeracion)}) NO coincide con el Z del solver`));
        items.push(li("info",
          `${e.numero_vertices} vértices factibles evaluados (${e.sistemas_evaluados} sistemas lineales resueltos, ${e.sistemas_singulares} singulares)`));
        if (e.optimo_unico !== null && e.optimo_unico !== undefined) {
          items.push(li("info", e.optimo_unico
            ? "El óptimo es único (un solo vértice alcanza el mejor Z)"
            : "Existen varios óptimos alternativos (múltiples vértices empatados)"));
        }
      }
      $("lista-enumeracion").innerHTML = items.join("");
      $("lista-enumeracion").className = "list-unstyled mb-0 lista-certificados";
    }
  }

  /** Interpretación empresarial: entrada destacada + puntos por oración. */
  function pintarInterpretacion(texto) {
    if (!texto) { $("tarjeta-interpretacion").hidden = true; return; }
    $("tarjeta-interpretacion").hidden = false;
    // Presentación: primera oración como entrada destacada, el resto como
    // puntos legibles. El texto proviene del núcleo sin modificaciones.
    const oraciones = texto
      .split(/(?<=\.)\s+/)
      .map((o) => o.trim())
      .filter(Boolean);
    const entrada = oraciones.shift() || texto;
    const puntos = oraciones.length
      ? `<ul>${oraciones.map((o) => `<li>${escapar(o)}</li>`).join("")}</ul>`
      : "";
    $("texto-interpretacion").innerHTML =
      `<strong class="entrada">${escapar(entrada)}</strong>${puntos}`;
  }

  /** Resultado completo (raíz del render). */
  function pintarResultado(r, escenario) {
    mostrarEstadoInicial(false);
    pintarCabeceraResultado(r);
    const esOptimo = r.estado_solver === "OPTIMO";
    for (const id of ["kpis", "tarjeta-produccion", "tarjeta-restricciones",
                      "tarjeta-utilizacion", "tarjeta-certificados"]) {
      $(id).classList.add("d-none");
    }
    if (esOptimo) {
      pintarKpis(r);
      pintarProduccion(r, escenario.productos);
      pintarRestricciones(r, escenario.productos, escenario.recursos);
      pintarUtilizacion(r.utilizacion_recursos);
      pintarCertificados(r);
    }
    pintarInterpretacion(r.interpretacion);
  }

  /* ---------- Avisos ---------- */

  const ICONOS_AVISO = {
    error: '<svg class="icono-aviso" width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="M10 3.2 17.6 16.6H2.4L10 3.2Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M10 8v3.6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><circle cx="10" cy="14.1" r=".95" fill="currentColor"/></svg>',
    exito: '<svg class="icono-aviso" width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true"><circle cx="10" cy="10" r="7.3" stroke="currentColor" stroke-width="1.6"/><path d="m6.7 10.3 2.2 2.2 4.3-4.8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    info: '<svg class="icono-aviso" width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true"><circle cx="10" cy="10" r="7.3" stroke="currentColor" stroke-width="1.6"/><path d="M10 9v4.6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><circle cx="10" cy="6.3" r="1" fill="currentColor"/></svg>',
  };

  function aviso(tipo, titulo, detalles = []) {
    const clases = { error: "danger", exito: "success", info: "primary" };
    const lista = detalles.length
      ? `<ul class="mb-0">${detalles.map((d) => `<li>${escapar(d)}</li>`).join("")}</ul>`
      : "";
    const div = document.createElement("div");
    div.className = `alert alert-${clases[tipo]} alert-dismissible`;
    div.setAttribute("role", "alert");
    div.innerHTML = `<div class="cuerpo-aviso">${ICONOS_AVISO[tipo] || ""}<div><strong>${escapar(titulo)}</strong>${lista}</div></div>
      <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Cerrar"></button>`;
    $("zona-avisos").replaceChildren(div);
    // Solo subimos cuando el aviso quedó por encima del viewport (p. ej. tras
    // ejecutar desde el pie del formulario). Al cargar, el aviso está debajo:
    // desplazarlo ocultaría la portada tras la cabecera fija.
    if (div.getBoundingClientRect().top < 0) {
      div.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }

  return {
    $, escapar, parsearNumero, cantidad, fmtCOP, fmtNum, fmtNum2,
    filaProducto, filaRecurso, leerTabla, pintarMatrizConsumos,
    pintarResultado, pintarInterpretacion, aviso, badgeEstado,
  };
})();
