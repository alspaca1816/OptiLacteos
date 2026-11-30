/**
 * OptiLácteos — estado y eventos de la aplicación.
 * Coordina el formulario, la API y el renderizado (ui.js).
 */
"use strict";

(() => {

  const { $, parsearNumero, escapar } = UI;

  /* ---------- Estado en memoria del escenario en edición ---------- */

  /** Escenario de la última petición enviada (para unidades en resultados). */
  let ultimoEscenario = { productos: [], recursos: [] };

  /* ---------- Formulario: productos y recursos ---------- */

  function agregarProducto(p) {
    $("tabla-productos").insertAdjacentHTML("beforeend", UI.filaProducto(p));
    repintarMatriz();
    actualizarBotonEjecutar();
  }

  function agregarRecurso(r) {
    $("tabla-recursos").insertAdjacentHTML("beforeend", UI.filaRecurso(r));
    repintarMatriz();
    actualizarBotonEjecutar();
  }

  /** Redibuja la matriz de consumos a partir de códigos no vacíos. */
  function repintarMatriz() {
    const productos = UI.leerTabla("tabla-productos")
      .map((f) => ({ codigo: f.codigo }))
      .filter((p) => p.codigo !== "");
    const recursos = UI.leerTabla("tabla-recursos")
      .map((f) => ({ codigo: f.codigo }))
      .filter((r) => r.codigo !== "");
    UI.pintarMatrizConsumos(productos, recursos);
  }

  /** Refresca los contadores de filas de las secciones del formulario. */
  function actualizarContadores() {
    const contadorProductos = $("contador-productos");
    const contadorRecursos = $("contador-recursos");
    if (contadorProductos) {
      contadorProductos.textContent =
        document.querySelectorAll("#tabla-productos tr").length;
    }
    if (contadorRecursos) {
      contadorRecursos.textContent =
        document.querySelectorAll("#tabla-recursos tr").length;
    }
  }

  function actualizarBotonEjecutar() {
    const hayProducto = document.querySelectorAll("#tabla-productos tr").length > 0;
    $("btn-ejecutar").disabled = !hayProducto || ejecutando;
    actualizarContadores();
  }

  /* ---------- Construcción de la petición ---------- */

  /** Marca visualmente los inputs requeridos vacíos; devuelve la lista. */
  function marcarVacios(filas) {
    const vacios = [];
    for (const celda of filas) {
      for (const [campo, valor] of Object.entries(celda)) {
        const requerido = campo !== "demanda_max" && campo !== "demanda_min";
        if (requerido && valor === "") vacios.push({ celda, campo });
      }
    }
    return vacios;
  }

  /**
   * Lee el formulario completo y construye el cuerpo de
   * POST /api/optimizar. Devuelve {peticion, errores} SIN lanzar: los
   * errores de tipos imposibles (texto donde va número) se reportan aquí
   * y el resto los decide el servidor.
   */
  function construirPeticion() {
    const errores = [];

    const productos = UI.leerTabla("tabla-productos").map((f) => {
      const margen = parsearNumero(f.margen);
      // Vacío = sin tope (null); basura digitada = error, nunca se descarta
      // en silencio.
      let dmax = null;
      if (f.demanda_max !== "") {
        dmax = parsearNumero(f.demanda_max);
        if (dmax === null) {
          errores.push(`Producto '${f.codigo || "(sin código)"}': la demanda máxima debe ser un número o dejarse vacía (sin tope).`);
        }
      }
      const dmin = f.demanda_min === "" ? 0 : parsearNumero(f.demanda_min);
      if (dmin === null) {
        errores.push(`Producto '${f.codigo || "(sin código)"}': la demanda mínima debe ser un número.`);
      }
      return {
        codigo: f.codigo, nombre: f.nombre, unidad: f.unidad,
        margen, demanda_max: dmax, demanda_min: dmin,
      };
    });

    const recursos = UI.leerTabla("tabla-recursos").map((f) => ({
      codigo: f.codigo, nombre: f.nombre, unidad: f.unidad,
      disponibilidad: parsearNumero(f.disponibilidad),
    }));

    const consumos = [];
    for (const tr of document.querySelectorAll("#cuerpo-consumos tr[data-producto]")) {
      const producto = tr.dataset.producto;
      for (const input of tr.querySelectorAll("input[data-recurso]")) {
        if (input.value.trim() === "") continue;         // vacío = 0: se omite
        const valor = parsearNumero(input.value);
        if (valor === null) {
          errores.push(`Consumo de ${input.dataset.recurso} para '${producto}': no es un número válido.`);
          continue;
        }
        if (valor === 0) continue;                        // 0 explícito: se omite
        consumos.push({ producto, recurso: input.dataset.recurso, cantidad: valor });
      }
    }

    // Errores de tipo imposibles de enviar (números mal digitados).
    for (const p of productos) {
      if (p.margen === null) errores.push(`Producto '${p.codigo || "(sin código)"}': el margen debe ser un número.`);
    }
    for (const r of recursos) {
      if (r.disponibilidad === null) errores.push(`Recurso '${r.codigo || "(sin código)"}': la disponibilidad debe ser un número.`);
    }

    return {
      peticion: { productos, recursos, consumos, tiempo_maximo_s: 30 },
      errores,
      // Copia para unidades en resultados.
      escenario: {
        productos: productos.map((p) => ({ ...p })),
        recursos: recursos.map((r) => ({ ...r })),
      },
    };
  }

  /** true si la demanda máxima fue digitada pero no parsea. */
  function f2(p) { return p.demanda_max === null && p._dmaxDigitada === true; }

  /* ---------- Ejecución ---------- */

  let ejecutando = false;

  async function ejecutar() {
    if (ejecutando) return;
    const { peticion, errores, escenario } = construirPeticion();

    if (errores.length) {
      UI.aviso("error", "Revise el formulario antes de ejecutar:", errores);
      return;
    }
    if (!peticion.productos.length) {
      UI.aviso("error", "Defina al menos un producto antes de ejecutar.");
      return;
    }

    ejecutando = true;
    $("btn-ejecutar").disabled = true;
    $("spinner-ejecutar").classList.remove("d-none");
    $("zona-avisos").replaceChildren();

    try {
      const resultado = await API.optimizar(peticion);
      ultimoEscenario = escenario;
      UI.pintarResultado(resultado, escenario);
      activarSeccion("seccion-resultados");
    } catch (e) {
      // ERROR_SOLVER llega con trazabilidad del núcleo en e.resultado.
      if (e.resultado) {
        UI.pintarResultado(e.resultado, escenario);
      }
      UI.aviso("error", e.message, e.detalles || []);
    } finally {
      ejecutando = false;
      $("spinner-ejecutar").classList.add("d-none");
      actualizarBotonEjecutar();
    }
  }

  /* ---------- Escenario base ---------- */

  async function cargarEscenarioBase() {
    try {
      const escenario = await API.escenarioBase();
      $("tabla-productos").innerHTML = escenario.productos.map(UI.filaProducto).join("");
      $("tabla-recursos").innerHTML = escenario.recursos.map(UI.filaRecurso).join("");
      UI.pintarMatrizConsumos(
        escenario.productos.map((p) => ({ codigo: p.codigo })),
        escenario.recursos.map((r) => ({ codigo: r.codigo })),
      );
      // Rellenar la matriz con los consumos del escenario.
      for (const c of escenario.consumos || []) {
        const input = document.querySelector(
          `#cuerpo-consumos tr[data-producto="${CSS.escape(c.producto)}"] input[data-recurso="${CSS.escape(c.recurso)}"]`);
        if (input) input.value = c.cantidad;
      }
      ultimoEscenario = escenario;
      actualizarBotonEjecutar();
      UI.aviso("info", `Escenario base cargado: ${escenario.descripcion}`);
    } catch (e) {
      UI.aviso("error", "No se pudo cargar el escenario base.", [e.message]);
    }
  }

  function limpiar() {
    $("tabla-productos").replaceChildren();
    $("tabla-recursos").replaceChildren();
    $("encabezado-consumos").replaceChildren();
    $("cuerpo-consumos").innerHTML =
      `<tr><td class="text-body-secondary small">Defina primero al menos un producto.</td></tr>`;
    $("panel-resultado").classList.add("d-none");
    $("estado-inicial").classList.remove("d-none");
    $("zona-avisos").replaceChildren();
    ultimoEscenario = { productos: [], recursos: [] };
    actualizarBotonEjecutar();
  }

  /* ---------- Salud de la API ---------- */

  async function verificarSalud() {
    const badge = $("badge-api");
    try {
      const s = await API.salud();
      if (s.solver_disponible) {
        badge.className = "badge text-bg-light text-success-emphasis";
        badge.textContent = `API en línea · ${s.motor}`;
      } else {
        badge.className = "badge text-bg-warning text-dark";
        badge.textContent = "API en línea · solver NO disponible";
      }
    } catch (e) {
      badge.className = "badge text-bg-danger";
      badge.textContent = "API fuera de línea";
    }
  }

  /* ---------- Navegación de secciones ---------- */

  /** Marca como activo el enlace de la sección indicada. */
  function activarSeccion(destino) {
    for (const enlace of document.querySelectorAll(".enlace-seccion")) {
      enlace.classList.toggle("activo", enlace.dataset.destino === destino);
    }
  }

  /* ---------- Eventos ---------- */

  document.addEventListener("click", (ev) => {
    const enlaceSeccion = ev.target.closest(".enlace-seccion");
    if (enlaceSeccion) {
      activarSeccion(enlaceSeccion.dataset.destino);
      return;
    }
    if (ev.target.closest("#btn-agregar-producto")) agregarProducto();
    else if (ev.target.closest("#btn-agregar-recurso")) agregarRecurso();
    else if (ev.target.closest("#btn-cargar-base")) cargarEscenarioBase();
    else if (ev.target.closest("#btn-ejecutar")) ejecutar();
    else if (ev.target.closest("#btn-limpiar")) limpiar();
    else if (ev.target.closest(".btn-quitar")) {
      ev.target.closest("tr").remove();
      repintarMatriz();
      actualizarBotonEjecutar();
    }
  });

  // Al salir de un input de código, la matriz de consumos se actualiza.
  document.addEventListener("focusout", (ev) => {
    if (ev.target.matches("#tabla-productos input[data-campo=codigo], #tabla-recursos input[data-campo=codigo]")) {
      repintarMatriz();
    }
  });

  document.addEventListener("keydown", (ev) => {
    if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") { ev.preventDefault(); ejecutar(); }
  });

  /* ---------- Arranque ---------- */

  verificarSalud();
  // El formulario inicia con el escenario base precargado (demo fluida).
  cargarEscenarioBase();
})();
