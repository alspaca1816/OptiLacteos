"""Análisis del resultado: clasificación de restricciones, verificación
independiente e interpretación empresarial.

Tres responsabilidades:

1. ``clasificar_restricciones``: calcula, para cada restricción funcional,
   el lado izquierdo en la solución, la holgura, si está activa y su
   precio dual (cuando el solver lo entrega).
2. ``verificar``: recalcula TODO desde los parámetros originales, sin
   usar los valores que reporta el solver, y compara. Es la capa de
   integridad: detecta cualquier inconsistencia entre el solver, la
   formulación y los datos.
3. ``interpretar``: traduce el resultado a un texto empresarial en
   español, listo para la interfaz y los reportes.

El redondeo y el formato monetario es-CO viven aquí (capa de texto);
los valores numéricos se conservan completos.
"""

from __future__ import annotations

from dataclasses import dataclass

from .domain import (
    EvaluacionRestriccion,
    EstadoSolver,
    ParametrosModelo,
    RestriccionInfo,
    TipoRestriccion,
    VerificacionIndependiente,
)
from .builder import RestriccionDefinida

#: Tolerancia relativa para comparaciones de coma flotante.
TOLERANCIA = 1e-6


# ---------------------------------------------------------------------------
# Formato de presentación (es-CO)
# ---------------------------------------------------------------------------

def formato_cop(valor: float) -> str:
    """Formatea un valor monetario en pesos colombianos: $1.140.000,00."""
    texto = f"{valor:,.2f}"
    return "$" + texto.replace(",", "@").replace(".", ",").replace("@", ".")


def formato_cantidad(valor: float) -> str:
    """Formatea una cantidad: sin decimales si es entera ('600'), con dos si no ('13,5')."""
    if abs(valor - round(valor)) < 1e-9:
        texto = f"{round(valor):,.0f}"
    else:
        texto = f"{valor:,.2f}"
    return texto.replace(",", "@").replace(".", ",").replace("@", ".")


def _normalizar(valor: float | None) -> float | None:
    """Elimina el '-0.0' que devuelve CBC en valores nulos."""
    if valor is None:
        return None
    return float(valor) + 0.0


# ---------------------------------------------------------------------------
# Clasificación de restricciones
# ---------------------------------------------------------------------------

def clasificar_restricciones(
    restricciones_definidas: dict[str, RestriccionDefinida],
    cantidades: dict[str, float],
    duales: dict[str, float | None],
) -> tuple[RestriccionInfo, ...]:
    """Clasifica cada restricción en la solución dada.

    La holgura se define siempre ≥ 0:
    - restricción "≤": holgura = lado derecho - lado izquierdo (recurso sin usar);
    - restricción "≥": holgura = lado izquierdo - lado derecho (margen de cumplimiento).
    """
    informes: list[RestriccionInfo] = []
    for definida in restricciones_definidas.values():
        lhs = sum(
            coef * cantidades.get(codigo, 0.0)
            for codigo, coef in definida.coeficientes.items()
        )
        if definida.es_max:
            holgura = definida.lado_derecho - lhs
        else:
            holgura = lhs - definida.lado_derecho
        tolerancia = TOLERANCIA * max(1.0, abs(definida.lado_derecho))
        activa = holgura <= tolerancia
        informes.append(
            RestriccionInfo(
                tipo=definida.tipo,
                codigo=definida.referencia,
                nombre=definida.nombre,
                descripcion=definida.descripcion,
                lado_derecho=definida.lado_derecho,
                valor_izquierdo=lhs,
                holgura=holgura,
                activa=activa,
                precio_dual=_normalizar(duales.get(definida.clave)),
            )
        )
    return tuple(informes)


@dataclass(frozen=True)
class UtilizacionRecurso:
    """Uso de un recurso frente a su disponibilidad (para gráficas e informes)."""

    codigo: str
    nombre: str
    unidad: str
    usado: float
    disponible: float
    porcentaje: float  # 0..100
    holgura: float

    def to_dict(self) -> dict:
        return {
            "codigo": self.codigo,
            "nombre": self.nombre,
            "unidad": self.unidad,
            "usado": self.usado,
            "disponible": self.disponible,
            "porcentaje": self.porcentaje,
            "holgura": self.holgura,
        }


def utilizacion_recursos(
    parametros: ParametrosModelo,
    restricciones: tuple[RestriccionInfo, ...],
) -> list[UtilizacionRecurso]:
    """Resume la utilización de cada recurso a partir de las restricciones clasificadas."""
    informes: dict[str, RestriccionInfo] = {
        r.codigo: r for r in restricciones if r.tipo is TipoRestriccion.RECURSO
    }
    resultado: list[UtilizacionRecurso] = []
    for recurso in parametros.recursos:
        info = informes.get(recurso.codigo)
        usado = info.valor_izquierdo if info else 0.0
        disponible = recurso.disponibilidad
        porcentaje = (usado / disponible * 100.0) if disponible > 0 else 0.0
        holgura = info.holgura if info else disponible
        resultado.append(
            UtilizacionRecurso(
                codigo=recurso.codigo,
                nombre=recurso.nombre,
                unidad=recurso.unidad,
                usado=usado,
                disponible=disponible,
                porcentaje=porcentaje,
                holgura=holgura,
            )
        )
    return resultado


# ---------------------------------------------------------------------------
# Verificación independiente (capa de integridad)
# ---------------------------------------------------------------------------

def verificar(
    parametros: ParametrosModelo,
    cantidades: dict[str, float],
    z_solver: float,
    restricciones: tuple[RestriccionInfo, ...],
) -> VerificacionIndependiente:
    """Recalcula la solución desde los parámetros y la compara con el solver.

    No usa ninguna estructura de PuLP: la aritmética se hace directamente
    sobre los datos originales. Si el solver (o la formulación, o la capa
    que sea) entregara valores incoherentes, esta verificación falla.
    """
    evaluaciones: list[EvaluacionRestriccion] = []
    todas_satisfechas = True
    no_negatividad_ok = True

    # Función objetivo recalculada.
    z_recalculado = sum(
        producto.margen * cantidades.get(producto.codigo, 0.0)
        for producto in parametros.productos
    )

    # Recursos: consumo total vs. disponibilidad.
    for recurso in parametros.recursos:
        lhs = sum(
            parametros.consumos.get((p.codigo, recurso.codigo), 0.0)
            * cantidades.get(p.codigo, 0.0)
            for p in parametros.productos
        )
        tolerancia = TOLERANCIA * max(1.0, abs(recurso.disponibilidad))
        satisfecha = lhs <= recurso.disponibilidad + tolerancia
        todas_satisfechas = todas_satisfechas and satisfecha
        evaluaciones.append(
            EvaluacionRestriccion(
                codigo=recurso.codigo,
                descripcion=f"Consumo de {recurso.nombre} ≤ {recurso.disponibilidad:g} {recurso.unidad}",
                valor_izquierdo=lhs,
                lado_derecho=recurso.disponibilidad,
                satisfecha=satisfecha,
            )
        )

    # Demandas y no negatividad.
    for producto in parametros.productos:
        cantidad = cantidades.get(producto.codigo, 0.0)
        if cantidad < -TOLERANCIA:
            no_negatividad_ok = False
        if producto.demanda_max is not None:
            tolerancia = TOLERANCIA * max(1.0, abs(producto.demanda_max))
            satisfecha = cantidad <= producto.demanda_max + tolerancia
            todas_satisfechas = todas_satisfechas and satisfecha
            evaluaciones.append(
                EvaluacionRestriccion(
                    codigo=f"demanda_max::{producto.codigo}",
                    descripcion=(
                        f"Producción de {producto.nombre} ≤ "
                        f"{producto.demanda_max:g} {producto.unidad}"
                    ),
                    valor_izquierdo=cantidad,
                    lado_derecho=producto.demanda_max,
                    satisfecha=satisfecha,
                )
            )
        if producto.demanda_min > 0:
            tolerancia = TOLERANCIA * max(1.0, abs(producto.demanda_min))
            satisfecha = cantidad >= producto.demanda_min - tolerancia
            todas_satisfechas = todas_satisfechas and satisfecha
            evaluaciones.append(
                EvaluacionRestriccion(
                    codigo=f"demanda_min::{producto.codigo}",
                    descripcion=(
                        f"Producción de {producto.nombre} ≥ "
                        f"{producto.demanda_min:g} {producto.unidad}"
                    ),
                    valor_izquierdo=cantidad,
                    lado_derecho=producto.demanda_min,
                    satisfecha=satisfecha,
                )
            )

    # Consistencia del lado izquierdo reportado por la clasificación vs. el recálculo.
    consistencia_restricciones = True
    for info in restricciones:
        if info.tipo is TipoRestriccion.RECURSO:
            recurso = next(
                (r for r in parametros.recursos if r.codigo == info.codigo), None
            )
            if recurso is None:
                consistencia_restricciones = False
                continue
            lhs = sum(
                parametros.consumos.get((p.codigo, recurso.codigo), 0.0)
                * cantidades.get(p.codigo, 0.0)
                for p in parametros.productos
            )
        else:
            lhs = cantidades.get(info.codigo, 0.0)
        if abs(lhs - info.valor_izquierdo) > TOLERANCIA * max(1.0, abs(lhs)):
            consistencia_restricciones = False

    diferencia = z_recalculado - z_solver
    consistente_z = abs(diferencia) <= TOLERANCIA * max(1.0, abs(z_solver))

    return VerificacionIndependiente(
        z_solver=z_solver,
        z_recalculado=z_recalculado,
        diferencia_z=diferencia,
        consistente_z=consistente_z,
        consistencia_restricciones=consistencia_restricciones,
        todas_satisfechas=todas_satisfechas,
        no_negatividad_ok=no_negatividad_ok,
        evaluaciones=tuple(evaluaciones),
    )


# ---------------------------------------------------------------------------
# Interpretación empresarial
# ---------------------------------------------------------------------------

def interpretar(
    parametros: ParametrosModelo,
    estado_solver: EstadoSolver,
    cantidades: dict[str, float],
    z: float | None,
    restricciones: tuple[RestriccionInfo, ...],
) -> str:
    """Redacta la lectura empresarial del resultado, en español.

    Este texto es el que verá el usuario administrativo en la interfaz y
    en los reportes; se genera siempre desde los datos reales del modelo.
    """
    if estado_solver is EstadoSolver.OPTIMO and z is not None:
        productos_por_codigo = {p.codigo: p for p in parametros.productos}
        plan = ", ".join(
            f"{formato_cantidad(cantidades[codigo])} {productos_por_codigo[codigo].unidad}"
            f" de {productos_por_codigo[codigo].nombre.lower()}"
            for codigo in productos_por_codigo
            if codigo in cantidades
        )
        partes = [
            f"Plan de producción diario recomendado: {plan}.",
            f"Margen de contribución máximo esperado: {formato_cop(z)} COP por día.",
        ]

        activas = [r for r in restricciones if r.activa]
        inactivas = [r for r in restricciones if not r.activa]
        if activas:
            lista = "; ".join(r.nombre.lower() for r in activas)
            partes.append(f"La decisión está condicionada por (restricciones activas): {lista}.")
        if inactivas:
            lista = "; ".join(
                f"{r.nombre.lower()} con holgura de {formato_cantidad(r.holgura)}"
                f" {unidad_de(parametros, r)}"
                for r in inactivas
            )
            partes.append(f"No condicionan la decisión: {lista}.")

        mejoras = [
            r for r in restricciones if r.precio_dual is not None and abs(r.precio_dual) > TOLERANCIA
        ]
        if mejoras:
            lineas = []
            for r in mejoras:
                if r.tipo is TipoRestriccion.RECURSO:
                    linea = (
                        f"cada {unidad_recurso(parametros, r)} adicional de {r.nombre.lower()} "
                        f"cambiaría el margen en {formato_cop(abs(r.precio_dual))}"
                    )
                elif r.tipo is TipoRestriccion.DEMANDA_MAX:
                    linea = (
                        f"ampliar la {r.nombre.lower()} en una unidad cambiaría el margen en "
                        f"{formato_cop(abs(r.precio_dual))}"
                    )
                else:
                    linea = (
                        f"elevar la {r.nombre.lower()} en una unidad cambiaría el margen en "
                        f"{formato_cop(abs(r.precio_dual))}"
                    )
                lineas.append(linea)
            partes.append(
                "Análisis de sensibilidad (precios duales, válidos mientras la mezcla "
                "óptima no cambie): " + "; ".join(lineas) + "."
            )
        return " ".join(partes)

    if estado_solver is EstadoSolver.INViable:
        return (
            "El escenario no admite una solución factible: las restricciones se "
            "contradicen entre sí. Revise especialmente las demandas mínimas "
            "comprometidas frente a la disponibilidad real de recursos y los topes "
            "de demanda máxima."
        )

    if estado_solver is EstadoSolver.NO_ACOTADO:
        sin_tope = [
            p.nombre
            for p in parametros.productos
            if p.demanda_max is None and p.margen > 0
        ]
        detalle = (
            f" Productos posiblemente implicados: {', '.join(sin_tope)}."
            if sin_tope
            else ""
        )
        return (
            "El modelo no está acotado: existe al menos un producto con margen "
            "positivo sin tope de demanda y sin consumo limitante de recursos, por "
            "lo que el margen puede crecer indefinidamente."
            f"{detalle} Defina una demanda máxima o un consumo de recursos mayor que cero."
        )

    if estado_solver is EstadoSolver.ERROR_SOLVER:
        return (
            "La optimización no pudo completarse por un fallo técnico del solver. "
            "El error quedó registrado en el historial de ejecuciones; no se "
            "generaron resultados."
        )

    return (
        "El solver terminó sin una conclusión utilizable sobre el modelo. "
        "Revise los parámetros e intente de nuevo."
    )


def unidad_de(parametros: ParametrosModelo, restriccion: RestriccionInfo) -> str:
    """Unidad de presentación de la holgura de una restricción."""
    if restriccion.tipo is TipoRestriccion.RECURSO:
        for recurso in parametros.recursos:
            if recurso.codigo == restriccion.codigo:
                return recurso.unidad
    for producto in parametros.productos:
        if producto.codigo == restriccion.codigo:
            return producto.unidad
    return ""


def unidad_recurso(parametros: ParametrosModelo, restriccion: RestriccionInfo) -> str:
    for recurso in parametros.recursos:
        if recurso.codigo == restriccion.codigo:
            return recurso.unidad
    return "unidad"
