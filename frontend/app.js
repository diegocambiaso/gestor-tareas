const API_BASE =
  window.location.origin && window.location.origin !== "null"
    ? ""
    : "http://127.0.0.1:8000";

const elementos = {
  resumenTotal: document.getElementById("resumen-total"),
  resumenPendientes: document.getElementById("resumen-pendientes"),
  resumenCompletadas: document.getElementById("resumen-completadas"),
  mensajeEstado: document.getElementById("mensaje-estado"),
  formNuevaTarea: document.getElementById("form-nueva-tarea"),
  inputTitulo: document.getElementById("input-titulo"),
  inputDescripcion: document.getElementById("input-descripcion"),
  inputPrioridad: document.getElementById("input-prioridad"),
  filtroEstado: document.getElementById("filtro-estado"),
  filtroPrioridad: document.getElementById("filtro-prioridad"),
  btnLimpiarFiltros: document.getElementById("btn-limpiar-filtros"),
  listaTareas: document.getElementById("lista-tareas"),
  estadoVacio: document.getElementById("estado-vacio"),
};

let temporizadorMensaje = null;

class ErrorApi extends Error {
  constructor(mensaje, status = 0) {
    super(mensaje);
    this.name = "ErrorApi";
    this.status = status;
  }
}

function mostrarMensaje(texto, tipo = "error") {
  if (temporizadorMensaje) {
    clearTimeout(temporizadorMensaje);
    temporizadorMensaje = null;
  }
  elementos.mensajeEstado.textContent = texto;
  elementos.mensajeEstado.className = `mensaje ${
    tipo === "exito" ? "mensaje-exito" : "mensaje-error"
  }`;
  elementos.mensajeEstado.hidden = false;

  if (tipo === "exito") {
    temporizadorMensaje = setTimeout(() => {
      ocultarMensaje();
    }, 3000);
  }
}

function ocultarMensaje() {
  elementos.mensajeEstado.hidden = true;
  elementos.mensajeEstado.textContent = "";
}

function extraerDetalleError(cuerpo) {
  if (!cuerpo || !cuerpo.detail) {
    return "";
  }
  if (typeof cuerpo.detail === "string") {
    return cuerpo.detail;
  }
  if (Array.isArray(cuerpo.detail)) {
    return cuerpo.detail
      .map((item) => {
        const campo = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : "";
        return campo ? `${campo}: ${item.msg}` : item.msg;
      })
      .join(" | ");
  }
  return "";
}

async function solicitarApi(ruta, opciones = {}) {
  const headers = { ...(opciones.headers || {}) };
  if (opciones.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  let respuesta;
  try {
    respuesta = await fetch(`${API_BASE}${ruta}`, { ...opciones, headers });
  } catch {
    throw new ErrorApi(
      "No se pudo conectar con la API. Verifica que el servidor esté en ejecución.",
      0
    );
  }

  if (!respuesta.ok) {
    let cuerpo = null;
    try {
      cuerpo = await respuesta.json();
    } catch {
      cuerpo = null;
    }
    const detalle = extraerDetalleError(cuerpo);

    if (respuesta.status === 422) {
      throw new ErrorApi(
        detalle
          ? `Error de validación (422): ${detalle}`
          : "Error de validación (422): revisa los datos enviados.",
        422
      );
    }
    if (respuesta.status === 404) {
      throw new ErrorApi(
        detalle
          ? `No encontrado (404): ${detalle}`
          : "No encontrado (404): el recurso solicitado no existe.",
        404
      );
    }
    throw new ErrorApi(
      detalle
        ? `Error HTTP ${respuesta.status}: ${detalle}`
        : `Error HTTP ${respuesta.status} al comunicarse con la API.`,
      respuesta.status
    );
  }

  return respuesta.json();
}

function formatearFecha(iso) {
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) {
    return iso;
  }
  return fecha.toLocaleString("es", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

async function cargarResumen() {
  const resumen = await solicitarApi("/resumen");
  elementos.resumenTotal.textContent = String(resumen.total);
  elementos.resumenPendientes.textContent = String(resumen.por_estado.pendiente);
  elementos.resumenCompletadas.textContent = String(resumen.por_estado.completada);
}

function crearTarjetaTarea(tarea) {
  const item = document.createElement("li");
  item.className = "tarjeta-tarea";
  if (tarea.estado === "completada") {
    item.classList.add("tarjeta-completada");
  }

  const cabecera = document.createElement("div");
  cabecera.className = "tarjeta-cabecera";

  const titulo = document.createElement("h3");
  titulo.className = "tarjeta-titulo";
  titulo.textContent = tarea.titulo;

  const insignias = document.createElement("div");
  insignias.className = "insignias";

  const insigniaPrioridad = document.createElement("span");
  insigniaPrioridad.className = `insignia prioridad-${tarea.prioridad}`;
  insigniaPrioridad.textContent = tarea.prioridad;

  const insigniaEstado = document.createElement("span");
  insigniaEstado.className = `insignia estado-${tarea.estado}`;
  insigniaEstado.textContent = tarea.estado;

  insignias.append(insigniaPrioridad, insigniaEstado);
  cabecera.append(titulo, insignias);
  item.append(cabecera);

  if (tarea.descripcion) {
    const descripcion = document.createElement("p");
    descripcion.className = "tarjeta-descripcion";
    descripcion.textContent = tarea.descripcion;
    item.append(descripcion);
  }

  const pie = document.createElement("div");
  pie.className = "tarjeta-pie";

  const fecha = document.createElement("span");
  fecha.className = "tarjeta-fecha";
  fecha.textContent = `Creada: ${formatearFecha(tarea.creada_en)}`;

  const acciones = document.createElement("div");
  acciones.className = "tarjeta-acciones";

  const nuevoEstado = tarea.estado === "pendiente" ? "completada" : "pendiente";
  const btnEstado = document.createElement("button");
  btnEstado.type = "button";
  btnEstado.className = "btn btn-secundario";
  btnEstado.textContent =
    nuevoEstado === "completada" ? "Marcar completada" : "Marcar pendiente";
  btnEstado.addEventListener("click", () => alternarEstado(tarea.id, nuevoEstado, btnEstado));

  const btnEliminar = document.createElement("button");
  btnEliminar.type = "button";
  btnEliminar.className = "btn btn-peligro";
  btnEliminar.textContent = "Eliminar";
  btnEliminar.addEventListener("click", () => eliminarTarea(tarea.id, btnEliminar));

  acciones.append(btnEstado, btnEliminar);
  pie.append(fecha, acciones);
  item.append(pie);

  return item;
}

function renderizarTareas(tareas) {
  elementos.listaTareas.innerHTML = "";
  if (tareas.length === 0) {
    elementos.estadoVacio.hidden = false;
    return;
  }
  elementos.estadoVacio.hidden = true;
  const fragmento = document.createDocumentFragment();
  for (const tarea of tareas) {
    fragmento.append(crearTarjetaTarea(tarea));
  }
  elementos.listaTareas.append(fragmento);
}

async function cargarTareas() {
  const params = new URLSearchParams();
  if (elementos.filtroEstado.value) {
    params.set("estado", elementos.filtroEstado.value);
  }
  if (elementos.filtroPrioridad.value) {
    params.set("prioridad", elementos.filtroPrioridad.value);
  }
  const query = params.toString();
  const tareas = await solicitarApi(query ? `/tareas?${query}` : "/tareas");
  renderizarTareas(tareas);
}

async function refrescarVista() {
  await Promise.all([cargarResumen(), cargarTareas()]);
}

async function manejarEnvioFormulario(evento) {
  evento.preventDefault();
  ocultarMensaje();

  const btnSubmit = elementos.formNuevaTarea.querySelector('button[type="submit"]');
  btnSubmit.disabled = true;

  try {
    await solicitarApi("/tareas", {
      method: "POST",
      body: JSON.stringify({
        titulo: elementos.inputTitulo.value,
        descripcion: elementos.inputDescripcion.value,
        prioridad: elementos.inputPrioridad.value,
      }),
    });
    elementos.formNuevaTarea.reset();
    elementos.inputPrioridad.value = "media";
    await refrescarVista();
    mostrarMensaje("Tarea creada correctamente.", "exito");
  } catch (error) {
    mostrarMensaje(error.message, "error");
  } finally {
    btnSubmit.disabled = false;
  }
}

async function alternarEstado(id, nuevoEstado, boton) {
  ocultarMensaje();
  boton.disabled = true;
  try {
    await solicitarApi(`/tareas/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ estado: nuevoEstado }),
    });
    await refrescarVista();
  } catch (error) {
    mostrarMensaje(error.message, "error");
    if (error.status === 404) {
      await refrescarVista().catch(() => {});
    } else {
      boton.disabled = false;
    }
  }
}

async function eliminarTarea(id, boton) {
  ocultarMensaje();
  boton.disabled = true;
  try {
    await solicitarApi(`/tareas/${id}`, { method: "DELETE" });
    await refrescarVista();
    mostrarMensaje("Tarea eliminada.", "exito");
  } catch (error) {
    mostrarMensaje(error.message, "error");
    if (error.status === 404) {
      await refrescarVista().catch(() => {});
    } else {
      boton.disabled = false;
    }
  }
}

async function manejarCambioFiltro() {
  ocultarMensaje();
  try {
    await cargarTareas();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function inicializar() {
  elementos.formNuevaTarea.addEventListener("submit", manejarEnvioFormulario);
  elementos.filtroEstado.addEventListener("change", manejarCambioFiltro);
  elementos.filtroPrioridad.addEventListener("change", manejarCambioFiltro);
  elementos.btnLimpiarFiltros.addEventListener("click", () => {
    elementos.filtroEstado.value = "";
    elementos.filtroPrioridad.value = "";
    manejarCambioFiltro();
  });

  refrescarVista().catch((error) => {
    mostrarMensaje(error.message, "error");
  });
}

inicializar();
