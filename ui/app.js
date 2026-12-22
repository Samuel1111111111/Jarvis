// JARVIS — lógica de la ventana. Habla con Python a través de window.pywebview.api
"use strict";

const $ = (id) => document.getElementById(id);
let api = null;

const ESTADOS = {
  iniciando:  { pill: "Arrancando", frase: "Arrancando…" },
  esperando:  { pill: "Esperando",  frase: "Di «Jarvis» y lo que necesites" },
  escuchando: { pill: "Escuchando", frase: "Te escucho…" },
  pensando:   { pill: "Pensando",   frase: "Un momento…" },
  hablando:   { pill: "Hablando",   frase: null },
  pausado:    { pill: "En pausa",   frase: "En pausa. No escucho hasta que me reanudes." },
  dictando:   { pill: "Dictando",   frase: "Escribo lo que digas donde tengas el cursor. Di «fin del dictado» para acabar." },
  error:      { pill: "Error",      frase: null },
};

const DESCRIPCION_MOTOR = {
  claude_code: "Usa tu suscripción de Claude. Puede usar tu Chrome y tu PC.",
  codex: "Usa tu suscripción de ChatGPT (Plus, Pro, Business, Edu o Enterprise). Puede usar Chrome y tu PC.",
  openai: "Necesita una clave de la API de OpenAI (de pago).",
  groq: "Gratis con una clave de Groq: la opción gratis con más uso al día.",
  gemini: "Clave gratis de Google AI Studio, pero con pocas peticiones al día.",
  ollama: "Gratis y en tu PC. Necesita Ollama instalado.",
};

const CORTO_CLAUDE = { opus: "Opus", sonnet: "Sonnet", haiku: "Haiku", fable: "Fable" };
const NOMBRES_CLAUDE = {
  opus: "Opus (el más listo del día a día)",
  sonnet: "Sonnet (rápido, gasta menos)",
  haiku: "Haiku (el más rápido)",
  fable: "Fable (el más potente, si tu plan lo incluye)",
};
const NOMBRES_ESFUERZO = { low: "poco", medium: "normal", high: "alto", xhigh: "muy alto", max: "máximo" };

let estado = "iniciando";
let ultimaRespuesta = "";

/* ------------------------------------------------------------- el núcleo */
let nucleo = null, fondo = null, cuadroApp = 0;
let efectos3d = true;

// Tocar la bola: si está hablando o trabajando, se calla; si no, te escucha
async function tocarBola() {
  if (!api) return;
  if (estado === "hablando" || estado === "pensando") { api.parar(); return; }
  if (estado === "escuchando" || estado === "dictando") return;
  if (!(await api.escuchar())) anadirMensaje({ quien: "sistema", texto: "No hay micrófono. Escríbeme la orden.", hora: "" });
}

// La ventana entera en 3D: sigue un poco al ratón y se balancea mientras Jarvis habla
const raton = { x: 0, y: 0 }, inclinacion = { x: 0, y: 0, z: 0 };
let ultimaInclinacion = "";
addEventListener("pointermove", (e) => {
  raton.x = e.clientX / innerWidth - .5;
  raton.y = e.clientY / innerHeight - .5;
});
document.documentElement.addEventListener("pointerleave", () => { raton.x = 0; raton.y = 0; });
let sobrePanel = false;
addEventListener("pointerover", (e) => { sobrePanel = !!e.target.closest?.(".lado, .dock, .barra, .menu-dock"); });

function moverApp({ t, nivel, estado: e }) {
  pintarOnda(t, nivel, e);
  if (fondo && (cuadroApp++ % 15) === 0) fondo.ponerColor(nucleo.color);
  const tablero = $("hud");
  if (!efectos3d || document.body.classList.contains("con-ajustes")) {
    if (ultimaInclinacion) { tablero.style.transform = ""; ultimaInclinacion = ""; }
    return;
  }
  // Si vas a pulsar o escribir algo, la ventana se queda quieta (no se puede acertar en algo que se mueve)
  const quieta = sobrePanel || document.activeElement?.id === "texto";
  const habla = e === "hablando" && !quieta ? .45 + nivel : 0;
  const objetivo = {
    y: raton.x * 2.2 + Math.sin(t * .8) * 1.2 * habla,
    x: -raton.y * 1.4 + Math.sin(t * 1.25) * .5 * habla,
    z: Math.sin(t * 1.7) * 10 * habla * nivel,
  };
  for (const k of ["x", "y", "z"]) inclinacion[k] += (objetivo[k] - inclinacion[k]) * .06;
  const valor = `perspective(1500px) rotateX(${inclinacion.x.toFixed(2)}deg) rotateY(${inclinacion.y.toFixed(2)}deg) translateZ(${inclinacion.z.toFixed(1)}px)`;
  if (valor !== ultimaInclinacion) { tablero.style.transform = valor; ultimaInclinacion = valor; }
}

function ponerEfectos3d(activos) {
  efectos3d = activos !== false;
  document.body.classList.toggle("sin-3d", !efectos3d);
  if (nucleo) nucleo.movimiento = efectos3d;
  if (fondo) { fondo.movimiento = efectos3d; fondo.pintarCuadro(0); }
}

// La onda del panel «Asistente de voz»: se mueve con la voz de Jarvis o mientras te escucha
function pintarOnda(t, nivel, e) {
  const c = $("onda");
  if (!c.clientWidth) return;
  const dpr = Math.min(devicePixelRatio || 1, 2);
  const W = Math.round(c.clientWidth * dpr), H = Math.round(c.clientHeight * dpr);
  if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
  const g = c.getContext("2d");
  g.clearRect(0, 0, W, H);
  const fuerza = e === "hablando" ? .15 + nivel * .85 : e === "escuchando" ? .35 + .25 * Math.abs(Math.sin(t * 7))
    : e === "dictando" ? .3 : e === "pensando" ? .12 : .04;
  const [r, v, a] = nucleo.color.map(Math.round);
  g.globalCompositeOperation = "lighter";
  for (const [capa, alfa, frec] of [[0, .9, 1], [1, .45, 1.7], [2, .25, 2.6]]) {
    g.strokeStyle = `rgba(${r},${v},${a},${alfa})`;
    g.lineWidth = (capa ? 1 : 2) * dpr;
    g.beginPath();
    for (let x = 0; x <= W; x += 3 * dpr) {
      const u = x / W;
      const envolvente = Math.sin(Math.PI * u);  // más alta en el centro, como el dibujo de una voz
      const y = H / 2 + Math.sin(u * 22 * frec + t * (6 + capa * 2)) * Math.sin(u * 5 + t * 2.3 + capa)
        * envolvente * fuerza * H * .45;
      x ? g.lineTo(x, y) : g.moveTo(x, y);
    }
    g.stroke();
  }
  g.globalCompositeOperation = "source-over";
}

// Las respuestas aparecen «descifrándose», como en las pantallas de la peli
const SIGNOS = "<>/\\|=+*#%_01ABCDEFXZ";
let descifrado = null;
function descifrar(el, texto) {
  clearInterval(descifrado);
  if (matchMedia("(prefers-reduced-motion: reduce)").matches || texto.length > 400) { el.textContent = texto; return; }
  const inicio = performance.now(), duracion = Math.min(900, 250 + texto.length * 6);
  descifrado = setInterval(() => {
    const k = Math.min(1, (performance.now() - inicio) / duracion);
    const listos = Math.floor(texto.length * k);
    let ruido = "";
    for (let i = listos; i < Math.min(texto.length, listos + 14); i++)
      ruido += texto[i] === " " ? " " : SIGNOS[Math.floor(Math.random() * SIGNOS.length)];
    el.textContent = texto.slice(0, listos) + ruido;
    if (k >= 1) { clearInterval(descifrado); el.textContent = texto; }
  }, 30);
}

function ponerFrase(texto) {
  clearInterval(descifrado);
  $("frase").textContent = texto;
}

/* ---------------------------------------------------------- estado y chat */
function ponerEstado(nuevo) {
  const antes = estado;
  estado = ESTADOS[nuevo] ? nuevo : "esperando";
  document.body.dataset.estado = estado;
  const info = ESTADOS[estado];
  $("estado-texto").textContent = Ingles.traducir(info.pill);
  $("estado-centro").textContent = Ingles.traducir(info.pill);
  if (estado === "hablando" && antes !== "hablando") descifrar($("frase"), ultimaRespuesta);
  else ponerFrase(info.frase == null ? ultimaRespuesta : Ingles.traducir(info.frase));
  nucleo?.ponerEstado(estado);
  $("btn-pausa").title = estado === "pausado" ? "Reanudar" : "Pausar (no escuchar)";
  $("btn-micro").classList.toggle("activo", estado === "escuchando");
  $("btn-parar").hidden = estado !== "pensando";
}

function anadirMensaje(m) {
  const chat = $("chat");
  // Al abrir, un aviso puede llegar a la vez en la lista inicial y como evento: una vez basta
  if (m.quien === "sistema" && [...chat.children].some((li) => li.className === m.quien
      && li.lastChild?.textContent === m.texto && li.querySelector("time")?.textContent === (m.hora || ""))) return;
  chat.querySelector(".vacio")?.remove();
  const li = document.createElement("li");
  li.className = m.quien;
  const hora = document.createElement("time");
  hora.textContent = m.hora || "";
  li.append(hora, document.createTextNode(m.texto));
  chat.appendChild(li);
  chat.scrollTop = chat.scrollHeight;
  if (m.quien === "jarvis") {
    panelesEnUnRato();
    ultimaRespuesta = m.texto;
    if (estado === "hablando" || estado === "error") descifrar($("frase"), m.texto);
  }
}

const MOTIVOS = {
  "otro tema": "Otro tema: chat nuevo",
  "despedida": "Chat terminado",
  "Jarvis cerrado": "Chat terminado",
  "ajustes cambiados": "Chat nuevo con los ajustes nuevos",
};
function mostrarActualizacion(e) {
  const boton = $("btn-actualizar");
  boton.hidden = !e;
  if (!e) return;
  const textos = {
    disponible: [`Actualizar a ${e.version}`, false],
    descargando: [`Descargando ${e.version}… ${e.progreso ?? 0} %`, true],
    lista: [`Instalar ${e.version}`, false],
    instalando: [`Instalando ${e.version}…`, true],
  };
  const [texto, ocupado] = textos[e.estado] || textos.disponible;
  boton.textContent = texto;
  boton.disabled = ocupado;
}

function separadorChat(motivo) {
  const chat = $("chat");
  const ultimo = chat.lastElementChild;
  if (!ultimo || ultimo.classList.contains("corte") || ultimo.classList.contains("vacio")) return;
  const li = document.createElement("li");
  li.className = "corte";
  li.textContent = MOTIVOS[motivo] ?? "Chat nuevo";
  chat.appendChild(li);
  chat.scrollTop = chat.scrollHeight;
}

function ponerPalabra(local) {
  // Con la detección en el PC o sin ella, basta con «Jarvis»
  ESTADOS.esperando.frase = "Di «Jarvis» y lo que necesites";
}

function chatVacio() {
  const li = document.createElement("li");
  li.className = "vacio";
  li.textContent = "Aquí verás lo que le pides a Jarvis y lo que te contesta.";
  $("chat").appendChild(li);
}

function mostrarMotor(m) {
  $("motor-nombre").textContent = m.nombre;
  const modelo = m.modelo ? (CORTO_CLAUDE[m.modelo] ?? m.modelo) : "Modelo automático";
  $("motor-modelo").textContent = m.esfuerzo ? `${modelo}, esfuerzo ${NOMBRES_ESFUERZO[m.esfuerzo] ?? m.esfuerzo}` : modelo;
  $("motor-error").hidden = !m.error;
  $("motor-error").textContent = m.error || "";
  atajosActuales = m.atajos || [];
  if (menuAbierto === "atajos") pintarMenu();
}

/* -------------------------------------------------- el dock y su menú */
let atajosActuales = [], rutinasActuales = [], menuAbierto = null;

function opcionMenu(texto, titulo, alPulsar) {
  const li = document.createElement("li");
  const b = document.createElement("button");
  b.textContent = texto;
  b.title = titulo;
  b.onclick = () => { cerrarMenu(); alPulsar(); };
  li.appendChild(b);
  return li;
}

function pintarMenu() {
  const lista = $("atajos");
  lista.replaceChildren();
  const atajos = menuAbierto === "atajos";
  $("menu-titulo").textContent = atajos ? "Atajos" : "Rutinas";
  const elementos = atajos ? atajosActuales : rutinasActuales;
  if (!elementos.length) {
    const li = document.createElement("li");
    li.className = "vacio";
    li.append(atajos ? "Todavía no tienes atajos. " : "Todavía no tienes rutinas. ");
    const b = document.createElement("button");
    b.textContent = atajos ? "Añadir uno" : "Crear una";
    b.onclick = () => { cerrarMenu(); abrirAjustes(); };
    li.append(b);
    lista.appendChild(li);
    return;
  }
  for (const nombre of elementos) {
    lista.appendChild(atajos
      ? opcionMenu(nombre, `Abrir ${nombre}`, () => api.abrir_atajo(nombre))
      : opcionMenu(nombre, `Hacer la rutina «${nombre}»`, () => api.enviar(nombre)));
  }
}

function abrirMenu(cual) {
  if (menuAbierto === cual) { cerrarMenu(); return; }
  menuAbierto = cual;
  pintarMenu();
  $("menu-dock").hidden = false;
  $("dock-atajos").classList.toggle("abierto", cual === "atajos");
  $("dock-rutinas").classList.toggle("abierto", cual === "rutinas");
}

function cerrarMenu() {
  menuAbierto = null;
  $("menu-dock").hidden = true;
  $("dock-atajos").classList.remove("abierto");
  $("dock-rutinas").classList.remove("abierto");
}

/* ---------------------------------------------- los paneles: tiempo, pendiente, hoy */
const SVG_TIEMPO = {
  sol: '<circle cx="12" cy="12" r="4.5"/><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/>',
  nubes: '<path d="M7 18h10a4 4 0 0 0 .5-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 7 18z"/>',
  lluvia: '<path d="M7 15h10a4 4 0 0 0 .5-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 7 15z"/><path d="M8 18l-1 3M12 18l-1 3M16 18l-1 3"/>',
  nieve: '<path d="M7 15h10a4 4 0 0 0 .5-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 7 15z"/><path d="M8 19h.01M12 20h.01M16 19h.01"/>',
  tormenta: '<path d="M7 14h10a4 4 0 0 0 .5-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 7 14z"/><path d="M12.5 15l-2 3.5h3l-2 3.5"/>',
  niebla: '<path d="M4 9h16M3 13h18M5 17h14"/>',
};
function iconoTiempo(codigo) {
  const tipo = codigo <= 1 ? "sol" : codigo <= 3 ? "nubes" : codigo <= 48 ? "niebla" : codigo >= 95 ? "tormenta"
    : (codigo >= 71 && codigo <= 77) || codigo >= 85 ? "nieve" : "lluvia";
  return `<svg class="icono-tiempo" viewBox="0 0 24 24" aria-hidden="true">${SVG_TIEMPO[tipo]}</svg>`;
}

function elemento(etiqueta, clase, texto) {
  const e = document.createElement(etiqueta);
  if (clase) e.className = clase;
  if (texto !== undefined) e.textContent = texto;
  return e;
}

function pintarTiempo(t, tieneCiudad) {
  const caja = $("tiempo");
  caja.replaceChildren();
  if (!t) {
    const p = elemento("p", "vacio", tieneCiudad ? "Sin conexión para mirar el tiempo." : "Pon tu ciudad en ");
    if (!tieneCiudad) {
      const b = elemento("button", "enlace", "Ajustes → Tu día");
      b.onclick = abrirAjustes;
      p.append(b, " y aquí verás el tiempo.");
    }
    caja.appendChild(p);
    return;
  }
  caja.insertAdjacentHTML("beforeend", iconoTiempo(t.codigo));
  caja.append(elemento("span", "grados", `${t.grados}°`), elemento("span", "estado-tiempo", t.estado || ""),
    elemento("span", "ciudad", t.ciudad));
  const datos = elemento("span", "datos-tiempo");
  datos.append(elemento("span", "", `↑${t.maxima}° ↓${t.minima}°`));
  if (t.humedad != null) datos.append(elemento("span", "", `Humedad ${t.humedad}%`));
  if (t.lluvia != null) datos.append(elemento("span", "", `Lluvia ${t.lluvia}%`));
  datos.append(elemento("span", "", `Viento ${t.viento} km/h`));
  caja.appendChild(datos);
}

function pintarPendientes(lista) {
  const ul = $("pendientes");
  ul.replaceChildren();
  if (!lista.length) {
    ul.appendChild(elemento("li", "vacio", "Nada pendiente. Prueba: «Jarvis, recuérdame a las seis llamar a casa»."));
    return;
  }
  for (const p of lista) {
    const li = elemento("li");
    li.append(elemento("b", "", p.hora), elemento("span", "", p.texto));
    li.title = `${p.hora}: ${p.texto}`;
    ul.appendChild(li);
  }
}

function pintarHoy(hoy) {
  const total = Object.values(hoy).reduce((a, b) => a + b, 0);
  const ahorro = (hoy.sin_ia || 0) + (hoy.local || 0) + (hoy.ligero || 0);
  const porcentaje = total ? Math.round((ahorro / total) * 100) : 0;
  $("anillo-hoy").style.strokeDasharray = `${(porcentaje / 100) * 264} 264`;
  $("hoy-porcentaje").textContent = total ? `${porcentaje}%` : "—";
  $("hoy-ordenes").textContent = total ? `${total} ${total === 1 ? "orden" : "órdenes"} hoy` : "Aún no le has pedido nada hoy";
  $("hoy-detalle").textContent = total ? `${ahorro} sin gastar tu IA (sin IA, la de tu PC o un modelo ligero)` : "Aquí verás cuántas hace sin gastar tu IA";
}

let pidiendoPaneles = null;
async function paneles() {
  if (!api?.paneles) return;
  try {
    const d = await api.paneles();
    pintarTiempo(d.tiempo, d.tiene_ciudad);
    pintarPendientes(d.pendientes || []);
    pintarHoy(d.hoy || {});
    rutinasActuales = d.rutinas || [];
    if (menuAbierto === "rutinas") pintarMenu();
  } catch { /* la ventana puede ir por delante de Python un momento */ }
}
function panelesEnUnRato() {  // tras cada respuesta (puede haber un recordatorio nuevo)
  clearTimeout(pidiendoPaneles);
  pidiendoPaneles = setTimeout(paneles, 1500);
}

/* ------------------------------------------------------- pantalla completa */
async function pantallaCompleta() {
  if (!api?.pantalla_completa) return;
  ponerCompleta(await api.pantalla_completa());
}
function ponerCompleta(activa) {
  document.body.classList.toggle("completa", !!activa);
  $("dock-completa").querySelector("span").textContent = activa ? "Ventana" : "Pantalla completa";
  $("btn-completa").title = activa ? "Salir de pantalla completa (F11)" : "Pantalla completa (F11)";
}

// Python llama a esto con cada novedad
window.jarvis = {
  recibir(e) {
    if (e.tipo === "estado") ponerEstado(e.valor);
    else if (e.tipo === "mensaje") anadirMensaje(e);
    else if (e.tipo === "oido") $("oido").textContent = `«${e.texto}»`;
    else if (e.tipo === "motor") mostrarMotor(e.valor);
    else if (e.tipo === "confirmar") { $("confirmar-pregunta").textContent = e.pregunta; $("confirmar").hidden = false; }
    else if (e.tipo === "confirmado") $("confirmar").hidden = true;
    else if (e.tipo === "nuevo_chat") separadorChat(e.motivo);
    else if (e.tipo === "trabajando" && estado === "pensando") ponerFrase(e.texto);
    else if (e.tipo === "voz") nucleo?.voz(e.niveles, e.paso);
    else if (e.tipo === "aviso_tecla") $("ayuda-tecla").textContent = e.texto;
    else if (e.tipo === "voz_local_arreglada") { $("estado-voz-local").textContent = e.texto; $("arreglar-voz-local").disabled = false; if (e.ok) $("arreglar-voz-local").hidden = true; }
    else if (e.tipo === "actualizacion") mostrarActualizacion(e);
    else if (e.tipo === "ensenar_avance") $("ensenar-aviso").textContent = e.texto;
    else if (e.tipo === "ensenar_hecho") ensenarHecho(e);
  },
};

/* ------------------------------------------------------------ reloj y equipo */
function reloj() {
  const ahora = new Date();
  $("hora").textContent = ahora.toLocaleTimeString(Ingles.locale, { hour: "2-digit", minute: "2-digit" });
  const fecha = ahora.toLocaleDateString(Ingles.locale, { weekday: "long", day: "numeric", month: "long" });
  $("fecha").textContent = fecha.charAt(0).toUpperCase() + fecha.slice(1);
}

const historialCpu = Array(40).fill(0);
async function equipo() {
  try {
    const d = await api.sistema();
    historialCpu.push(d.cpu); historialCpu.shift();
    $("cpu").textContent = `${Math.round(d.cpu)}%`;
    $("cpu-barra").style.width = `${d.cpu}%`;
    if (d.disco !== undefined) { $("disco").textContent = `${Math.round(d.disco)}%`; $("disco-barra").style.width = `${d.disco}%`; }
    if (d.bajada !== undefined) {
      const kb = d.bajada + d.subida;
      $("red").textContent = kb >= 1024 ? `${(kb / 1024).toFixed(1)} MB/s` : `${Math.round(kb)} KB/s`;
      $("red-barra").style.width = `${Math.min(100, (Math.log10(1 + kb) / 4) * 100)}%`;  // 10 MB/s llena la barra
    }
    if (nucleo) nucleo.datos = { cpu: d.cpu, ram: d.ram };
    $("cpu-linea").setAttribute("points",
      historialCpu.map((v, i) => `${(i / (historialCpu.length - 1)) * 120},${31 - (v / 100) * 30}`).join(" "));
    $("ram").textContent = `${Math.round(d.ram)}%`;
    $("ram-barra").style.width = `${d.ram}%`;
    if (d.bateria !== undefined) {
      $("bloque-bateria").hidden = false;
      $("bateria").textContent = `${d.bateria}%`;
      $("bateria-nombre").textContent = d.cargando ? "Batería ⚡" : "Batería";
      $("bloque-bateria").title = d.cargando ? "Cargando" : "";
      $("bateria-barra").style.width = `${d.bateria}%`;
    }
  } catch { /* la ventana puede ir por delante de Python un momento */ }
}

/* ----------------------------------------------------------------- ajustes */
let datosAjustes = null;

function opcion(valor, texto) {
  const o = document.createElement("option");
  o.value = valor; o.textContent = texto;
  return o;
}

function motorElegido() {
  return document.querySelector('input[name="motor"]:checked')?.value || "claude_code";
}

function rellenarModelos(motor, lista, elegido) {
  const sel = $("modelo");
  sel.replaceChildren();
  if (motor === "claude_code") {
    for (const [v, t] of Object.entries(NOMBRES_CLAUDE)) sel.appendChild(opcion(v, t));
    sel.value = elegido || "opus";
    return;
  }
  sel.appendChild(opcion("", motor === "codex" ? "Automático (el de tu plan)" : "Automático (uno rápido)"));
  const todos = new Set(lista);
  if (elegido) todos.add(elegido);
  for (const m of todos) sel.appendChild(opcion(m, m));
  sel.value = elegido || "";
}

// Claude in Chrome solo funciona en el perfil de Chrome donde está instalada la extensión
function pintarPerfilesChrome() {
  const perfiles = datosAjustes.perfiles_chrome || [];
  const sel = $("perfil-chrome");
  sel.replaceChildren();
  const conClaude = perfiles.filter((p) => p.claude);
  const auto = document.createElement("option");
  auto.value = "";
  auto.textContent = "Automático: el que tiene Claude in Chrome";
  sel.appendChild(auto);
  for (const p of perfiles) {
    const o = document.createElement("option");
    o.value = p.carpeta;
    o.textContent = p.nombre + (p.cuenta ? ` (${p.cuenta})` : "") + (p.claude ? " ✓ Claude in Chrome" : "");
    sel.appendChild(o);
  }
  sel.value = perfiles.some((p) => p.carpeta === datosAjustes.perfil_chrome) ? datosAjustes.perfil_chrome : "";
  verFilaPerfil();
  const ayuda = $("ayuda-perfil-chrome");
  ayuda.replaceChildren();
  if (!perfiles.length) {
    ayuda.textContent = "No encuentro Chrome en este PC.";
  } else if (!conClaude.length) {
    ayuda.append("No encuentro la extensión Claude in Chrome en ningún perfil. ");
    const a = document.createElement("a");
    a.href = "#";
    a.textContent = "Instálala";
    a.onclick = (e) => { e.preventDefault(); api.abrir_web("https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn"); };
    ayuda.append(a, " en el perfil donde tienes tus sesiones (Moodle, Gmail…) e inicia sesión en ella con tu cuenta de Claude.");
  } else {
    ayuda.textContent = "Jarvis abre Chrome con este perfil. Si tu cuenta de Claude está en otro, elígelo aquí.";
  }
}

// Solo con Claude, y solo si hay algo que elegir o que avisar (con un único perfil que ya la tiene, no)
function verFilaPerfil() {
  const perfiles = datosAjustes.perfiles_chrome || [];
  $("fila-perfil-chrome").hidden = motorElegido() !== "claude_code"
    || (perfiles.length < 2 && perfiles.some((p) => p.claude));
}

function alCambiarMotor() {
  const motor = motorElegido();
  const info = datosAjustes.motores[motor];
  $("grupo-clave").hidden = !info.necesita_clave;
  const esClaude = motor === "claude_code";
  const conPlan = esClaude || motor === "codex";  // usan tu suscripción: sin clave, con esfuerzo
  $("grupo-esfuerzo").hidden = !conPlan;
  $("texto-chrome").textContent = esClaude ? "Dejar que use mi Chrome con la extensión Claude in Chrome"
                                           : "Dejar que use Chrome (entrar en webs, leer, rellenar…)";
  $("ayuda-chrome-claude").hidden = !esClaude;
  verFilaPerfil();
  $("chrome-otras").hidden = esClaude;
  $("grupo-brave").hidden = esClaude;
  for (const [campo, motor, nombre] of [["clave-reserva-groq", "groq", "Groq"], ["clave-reserva-gemini", "gemini", "Gemini"]])
    $(campo).placeholder = datosAjustes.tiene_clave[motor] ? `${nombre}: guardada` : `Clave de ${nombre}`;
  for (const [campo, clave] of [["clave-playwright", "playwright"], ["clave-brave", "brave"]]) {
    $(campo).value = "";
    $(campo).placeholder = datosAjustes.tiene_clave[clave] ? "Ya hay uno guardado" : "Opcional";
  }
  pintarClave("clave", motor);
  $("enlace-clave").dataset.url = info.web_clave || "";
  $("buscar-modelos").hidden = conPlan;
  $("ayuda-modelo").textContent = motor === "ollama"
    ? "Descarga modelos con «ollama pull nombre» y pulsa Buscar modelos. Para que use el navegador y el PC, elige uno que sepa usar herramientas (qwen3, llama3.1…)."
    : motor === "codex" ? "Automático usa el modelo que tu plan de ChatGPT tenga por defecto (el mejor que incluya)."
    : motor === "claude_code" ? "" : "Pulsa Buscar modelos para ver los que tienes disponibles.";
  rellenarModelos(motor, [], datosAjustes.modelos[motor]);
}

function filaAtajo(nombre = "", url = "") {
  const fila = document.createElement("div");
  fila.className = "atajo";
  const n = document.createElement("input");
  n.type = "text"; n.placeholder = "Nombre"; n.value = nombre;
  const u = document.createElement("input");
  u.type = "url"; u.placeholder = "https://…"; u.value = url;
  const quitar = document.createElement("button");
  quitar.type = "button"; quitar.className = "icono-btn"; quitar.title = "Quitar atajo"; quitar.setAttribute("aria-label", "Quitar atajo");
  quitar.innerHTML = '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>';
  quitar.onclick = () => fila.remove();
  fila.append(n, u, quitar);
  $("lista-atajos").appendChild(fila);
  return n;
}

function botonQuitar(titulo, alPulsar) {
  const b = document.createElement("button");
  b.type = "button"; b.className = "icono-btn"; b.title = titulo; b.setAttribute("aria-label", titulo);
  b.innerHTML = '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>';
  b.onclick = alPulsar;
  return b;
}

const LETRAS_DIAS = ["L", "M", "X", "J", "V", "S", "D"];
const NOMBRES_DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"];
const LETRAS_DAYS = ["M", "T", "W", "T", "F", "S", "S"];  // en inglés

function filaRutina(nombre = "", pasos = "", horario = null) {
  const fila = document.createElement("div");
  fila.className = "rutina";
  const n = document.createElement("input");
  n.type = "text"; n.placeholder = "Nombre (p. ej. modo clase)"; n.value = nombre;
  const p = document.createElement("textarea");
  p.placeholder = "abre moodle xarxes locals\nabre la carpeta de apuntes de Xarxes\nsilencia";
  p.value = pasos;
  p.rows = Math.max(3, pasos.split("\n").length + 1);
  // Hora y días para que se haga sola (vacío: solo cuando se la pides)
  const cuando = document.createElement("div");
  cuando.className = "rutina-cuando";
  const etiqueta = elemento("span", "rutina-sola", "Sola a las");
  const hora = document.createElement("input");
  hora.type = "time"; hora.className = "rutina-hora"; hora.value = horario ? horario.hora : "";
  hora.setAttribute("aria-label", "Hora a la que se hace sola (vacío: nunca)");
  const dias = document.createElement("div");
  dias.className = "rutina-dias";
  const marcados = new Set(horario ? horario.dias : [0, 1, 2, 3, 4, 5, 6]);
  LETRAS_DIAS.forEach((letra, i) => {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = Ingles.activo ? LETRAS_DAYS[i] : letra; b.dataset.dia = i;
    b.title = NOMBRES_DIAS[i]; b.setAttribute("aria-label", NOMBRES_DIAS[i]);
    b.setAttribute("aria-pressed", marcados.has(i) ? "true" : "false");
    b.onclick = () => b.setAttribute("aria-pressed", b.getAttribute("aria-pressed") === "true" ? "false" : "true");
    dias.appendChild(b);
  });
  const pintarDias = () => { dias.hidden = !hora.value; };
  hora.oninput = pintarDias;
  pintarDias();
  cuando.append(etiqueta, hora, dias);
  fila.append(n, botonQuitar("Quitar rutina", () => fila.remove()), p, cuando);
  $("lista-rutinas").appendChild(fila);
  return n;
}

function alCambiarIaLocal() {
  const activa = $("ia-local").checked, o = datosAjustes.ollama || {};
  const modelo = $("modelo-local").value.trim() || "qwen3:8b";
  $("modelo-local").hidden = !activa;
  let estadoOllama = "";
  if (activa && !o.abierto) estadoOllama = " Ahora mismo Ollama no está abierto (o no está instalado: ollama.com).";
  else if (activa && !(o.modelos || []).some((m) => m === modelo || m === `${modelo}:latest`))
    estadoOllama = ` Falta descargar el modelo: abre una terminal y escribe «ollama pull ${modelo}».`;
  $("ayuda-ia-local").textContent = "Chistes, datos, cuentas o traducciones cortas los contesta Ollama en tu PC; lo que necesita internet, " +
    "el navegador o pensar mucho, tu IA principal. Con una tarjeta de 8 GB va bien qwen3:8b." + estadoOllama;
}

function ponerContadorAhorro(ahorro) {
  const h = (ahorro || {}).hoy || {};
  const total = Object.values(h).reduce((a, b) => a + b, 0);
  if (!total) { $("contador-ahorro").textContent = "Hoy todavía no me has pedido nada."; return; }
  const partes = [[h.sin_ia, "sin IA"], [h.local, "con la IA de tu PC"], [h.ligero, "con un modelo más ligero"],
    [h.reserva, "con una IA de reserva"], [h.completo, "con tu IA al completo"]].filter(([n]) => n).map(([n, t]) => `${n} ${Ingles.traducir(t)}`);
  const ahorradas = (h.sin_ia || 0) + (h.local || 0) + (h.ligero || 0) + (h.reserva || 0);
  $("contador-ahorro").textContent = `Hoy: ${partes.join(" · ")}. Has ahorrado ${ahorradas} de ${total} (${Math.round(100 * ahorradas / total)} %).`;
}

// Mac y Linux: instalar Claude Code, Codex u Ollama desde aquí (en Windows lo hace el instalador)
const PROGRAMAS = { claude: "Claude Code (tu plan de Claude)", codex: "Codex (tu plan de ChatGPT)", ollama: "Ollama (IA gratis en tu PC)" };

function pintarProgramas() {
  const sistema = datosAjustes.sistema || "windows";
  $("grupo-programas").hidden = sistema === "windows";
  const cont = $("programas");
  cont.replaceChildren();
  for (const [id, nombre] of Object.entries(PROGRAMAS)) {
    const fila = document.createElement("div");
    fila.className = "programa";
    const texto = document.createElement("span");
    const instalado = (datosAjustes.programas || {})[id];
    texto.textContent = `${nombre}: ${instalado ? "instalado" : "no instalado"}`;
    const boton = document.createElement("button");
    boton.className = "boton pequeno";
    boton.type = "button";
    boton.textContent = instalado ? "Reinstalar" : "Instalar";
    boton.onclick = async () => {
      boton.disabled = true;
      const r = await api.instalar_programa(id);
      texto.textContent = r.ok ? `${nombre}: instalándose en la terminal…` : `${nombre}: ${r.error}`;
      boton.disabled = false;
    };
    fila.append(texto, boton);
    cont.appendChild(fila);
  }
}

function alCambiarOido() {
  const whisper = $("oido-motor").value === "whisper";
  $("modelo-whisper").hidden = !whisper;
  $("ayuda-oido").textContent = !whisper
    ? (datosAjustes.nvidia && datosAjustes.whisper_instalado
      ? "Tu voz se envía a Google para pasarla a texto. Tienes tarjeta NVIDIA: con Whisper y el modelo «El mejor» te entenderá mejor, sobre todo en catalán y con nombres, y sin internet. Si te contesta lento, elige el modelo «Normal»."
      : "Tu voz se envía a Google para pasarla a texto. Gratis, pero con internet.")
    : datosAjustes.whisper_instalado
      ? "Tu voz no sale del PC. La primera vez descarga el modelo (de 150 MB a 1,6 GB según el que elijas) y al encender tarda unos segundos en cargarse; mientras, usa Google."
      : (datosAjustes.sistema || "windows") === "windows"
        ? "Whisper no está instalado: ejecuta instalar.bat y elige «todo gratis» o di que sí a «oírte en tu PC». Mientras, usa Google."
        : "Whisper no está en esta instalación: vuelve a instalar Jarvis. Mientras, usa Google.";
}

function alCambiarIdioma() {
  const ambos = $("idioma").value === "es-ca";
  if ($("idioma").value.startsWith("en")) {
    $("ayuda-idioma").textContent = "Háblale en inglés: te contesta en inglés, con la voz británica de Microsoft. La ventana se pone en inglés al guardar.";
    return;
  }
  $("ayuda-idioma").textContent = !ambos ? "" : $("oido-motor").value === "whisper"
    ? "Háblale en castellano o en catalán: te contesta en el mismo. En catalán habla con la voz catalana de Microsoft."
    : "Háblale en castellano o en catalán: Google escucha en los dos a la vez y Jarvis se queda con la frase que tiene sentido. Te contesta en el mismo idioma.";
}

function alCambiarVoz() {
  const motor = $("voz-motor").value;
  $("grupo-voz-microsoft").hidden = motor !== "microsoft";
  // La voz del PC copia tu voz «Jarvis» de ElevenLabs: la primera vez necesita la clave
  $("grupo-voz-elevenlabs").hidden = motor !== "elevenlabs" && motor !== "local";
  $("ayuda-voz-local").hidden = motor !== "local";
  $("ayuda-voz-local").textContent = datosAjustes.voz_local_instalada
    ? "Copia tu voz «Jarvis» de ElevenLabs (solo la primera vez usa tu clave) y luego habla en tu PC, sin límite. Al encender Jarvis tarda unos segundos en cargarse; mientras, habla con Microsoft."
    : (datosAjustes.sistema || "windows") === "windows"
      ? "No está instalada: ejecuta instalar.bat y di que sí a «la voz de Jarvis en tu PC». Mientras, habla con Microsoft."
      : "Por ahora solo está en Windows. Mientras, habla con Microsoft.";
  $("ayuda-voz").textContent = "";
  pintarVozLocal();
}

/* La voz del PC: si está cargada, y si usa la tarjeta NVIDIA o el procesador (y entonces, arreglarla) */
async function pintarVozLocal() {
  const grupo = $("grupo-voz-local");
  grupo.hidden = $("voz-motor").value !== "local" || !datosAjustes.voz_local_instalada;
  if (grupo.hidden || !api.estado_voz_local) return;
  const e = await api.estado_voz_local();
  if (!e) return;
  $("estado-voz-local").textContent = e.error ? e.error
    : !e.lista ? "Se está cargando (al encender Jarvis tarda un poco)."
    : e.dispositivo === "cuda" ? `Usa tu tarjeta: ${e.tarjeta || "NVIDIA"}.`
      + (e.memoria_total ? ` Memoria libre: ${(e.memoria_libre / 1024).toFixed(1)} de ${(e.memoria_total / 1024).toFixed(0)} GB.` : "")
      + (e.lentitud ? ` Tarda ${e.lentitud} s por cada segundo que habla${e.lentitud > 1.2 ? ": va lenta (con menos de 1 iría fluida)" : ""}.` : "")
    : e.nvidia ? `Usa el procesador y no tu tarjeta NVIDIA${e.motivo ? ` (${e.motivo})` : ""}: por eso va lenta. Pulsa Arreglar: se abre una ventana que lo instala bien (unos 3 GB) y luego vuelve a cargarla.`
    : "Usa el procesador (no hay tarjeta NVIDIA): tarda unos segundos por frase.";
  $("arreglar-voz-local").hidden = !e.arreglar;
}

async function arreglarVozLocal() {
  const boton = $("arreglar-voz-local");
  boton.disabled = true;
  const r = await api.arreglar_voz_local();
  if (!r || !r.ok) { boton.disabled = false; $("estado-voz-local").textContent = (r && r.error) || "No he podido arreglarla."; return; }
  $("estado-voz-local").textContent = "Arreglando en la otra ventana… Mientras, habla con Microsoft. Te aviso al acabar.";
}

/* Enseñarle tu voz: graba «Jarvis» varias veces y frases sin él, y aprende a reconocerte (personal.py) */
let ensenando = null;  // {frases, con_jarvis, segundos, n}

function pintarVozAprendida() {
  const info = datosAjustes.voz_aprendida;
  $("borrar-voz").hidden = !info;
  $("ensenar-voz").textContent = info ? "Volver a enseñarle mi voz" : "Enseñarle mi voz";
  if (info) $("estado-voz-aprendida").textContent = `Ya conoce tu voz (desde el ${info.fecha}). ${resultadoPrueba(info)}`;
}

function resultadoPrueba(r) {
  const base = `En la prueba, con grabaciones que no usó para aprender, te reconoció ${r.despues} de ${r.pruebas}`;
  return r.antes >= r.pruebas ? `${base}. Ya te entendía bien así; ahora está afinado a tu voz y tu micrófono.`
                              : `${base} (sin enseñarle, ${r.antes}).`;
}

function pintarPasoEnsenar() {
  const { frases, con_jarvis, n } = ensenando;
  $("ensenar-paso").textContent = `${n + 1} ${Ingles.activo ? "of" : "de"} ${frases.length}`
    + (con_jarvis[n] ? " · Pulsa Grabar y dilo como le hablas normalmente" : " · Ahora una frase sin «Jarvis», normal");
  $("ensenar-frase").textContent = con_jarvis[n] ? `«${frases[n]}»` : frases[n];
  $("ensenar-progreso").style.width = `${(100 * n) / frases.length}%`;
}

async function empezarEnsenar() {
  if (!api.ensenar_empezar) return;
  ensenando = { ...(await api.ensenar_empezar()), n: 0 };
  $("ensenar").hidden = false;
  $("ensenar-voz").disabled = true;
  $("ensenar-grabar").disabled = false;
  $("ensenar-cancelar").disabled = false;
  $("ensenar-aviso").textContent = "Mientras, Jarvis no te escucha. Mejor en un sitio tranquilo y con el micrófono de siempre.";
  pintarPasoEnsenar();
}

async function grabarEnsenar() {
  const boton = $("ensenar-grabar"), frase = $("ensenar-frase");
  boton.disabled = true;
  $("ensenar-cancelar").disabled = true;
  frase.classList.add("grabando");
  const segundos = ensenando.con_jarvis[ensenando.n] ? ensenando.segundos : (ensenando.segundos_frase || ensenando.segundos);
  $("ensenar-aviso").textContent = `Ahora: dilo (${segundos} segundos)…`;
  const r = await api.ensenar_grabar(ensenando.n);
  frase.classList.remove("grabando");
  boton.disabled = false;
  $("ensenar-cancelar").disabled = false;
  if (!ensenando) return;
  if (!r.ok) { $("ensenar-aviso").textContent = r.problema + " Pulsa Grabar otra vez."; return; }
  ensenando.n += 1;
  if (ensenando.n < ensenando.frases.length) {
    $("ensenar-aviso").textContent = "¡Bien! La siguiente.";
    pintarPasoEnsenar();
    return;
  }
  $("ensenar-progreso").style.width = "100%";
  $("ensenar-paso").textContent = "Hecho";
  $("ensenar-frase").textContent = "Aprendiendo…";
  boton.disabled = true;
  $("ensenar-cancelar").disabled = true;
  $("ensenar-aviso").textContent = "Tarda un minuto más o menos.";
  const t = await api.ensenar_terminar();
  if (!t.ok) ensenarHecho({ ok: false, error: t.error });
}

function ensenarHecho(e) {
  ensenando = null;
  $("ensenar").hidden = true;
  $("ensenar-voz").disabled = false;
  if (!e.ok) { $("estado-voz-aprendida").textContent = e.error; return; }
  datosAjustes.voz_aprendida = e.info;
  datosAjustes.detector_local = true;
  $("detector-local").checked = true;
  ponerPalabra(true);
  pintarVozAprendida();
  $("estado-voz-aprendida").textContent = `¡Listo! Ya conoce tu voz. ${resultadoPrueba(e)} La detección en el PC queda activada.`;
}

async function cancelarEnsenar() {
  ensenando = null;
  $("ensenar").hidden = true;
  $("ensenar-voz").disabled = false;
  await api.ensenar_cancelar();
}

async function borrarVoz() {
  await api.borrar_voz_aprendida();
  datosAjustes.voz_aprendida = null;
  pintarVozAprendida();
  $("estado-voz-aprendida").textContent = "Olvidada. Usa otra vez el modelo general.";
}

/* Una clave guardada: se dice cómo acaba (para saber cuál es), se cambia pegando otra y se puede borrar */
function pintarClave(campo, nombre) {
  const guardada = !!datosAjustes.tiene_clave[nombre], final = (datosAjustes.final_clave || {})[nombre];
  const input = $(campo), estado = $(`estado-${campo}`), borrar = $(`borrar-${campo}`);
  input.value = "";
  input.type = "password";
  input.dataset.nombre = nombre;
  input.placeholder = guardada ? "Pega aquí la nueva para cambiarla" : "Pega aquí tu clave";
  estado.classList.remove("clave-mala");
  estado.textContent = !guardada ? ""
    : final ? `Hay una guardada, la que acaba en «…${final}». Para cambiarla, pega la nueva y pulsa Guardar.`
    : "Hay una guardada. Para cambiarla, pega la nueva y pulsa Guardar.";
  borrar.hidden = !guardada;
  if ($(`ver-${campo}`)) $(`ver-${campo}`).textContent = "Ver";
}

async function borrarClave(campo) {
  const nombre = $(campo).dataset.nombre;
  if (!nombre) return;
  const r = await api.borrar_clave(nombre);
  if (!r || !r.ok) { $(`estado-${campo}`).textContent = (r && r.error) || "No he podido borrarla."; return; }
  datosAjustes.tiene_clave[nombre] = false;
  if (datosAjustes.final_clave) delete datosAjustes.final_clave[nombre];
  pintarClave(campo, nombre);
  $(`estado-${campo}`).textContent = "Borrada. Pega la nueva y pulsa Guardar.";
  $(campo).focus();
}

function rellenarVocesElevenlabs(voces, elegida, nombreElegida) {
  const sel = $("voz-elevenlabs");
  sel.replaceChildren();
  if (!voces.length && !elegida) sel.appendChild(opcion("", "Pulsa Buscar voces"));
  if (elegida && !voces.some((v) => v.id === elegida)) sel.appendChild(opcion(elegida, nombreElegida || elegida));
  for (const v of voces) sel.appendChild(opcion(v.id, v.detalles ? `${v.nombre}: ${v.detalles}` : v.nombre));
  sel.value = elegida || "";
}

function datosVoz() {
  const sel = $("voz-elevenlabs");
  return {
    voz_motor: $("voz-motor").value, voz_microsoft: $("voz-microsoft").value, voz_grave: $("voz-grave").checked,
    voz_elevenlabs: sel.value, voz_elevenlabs_nombre: sel.value ? sel.selectedOptions[0].textContent.split(":")[0] : "",
    clave_elevenlabs: $("clave-elevenlabs").value,
  };
}

// Si algo falla por dentro, que se diga: antes el botón se quedaba en «Guardando…» para siempre
async function intentar(promesa) {
  try {
    return await promesa;
  } catch (e) {
    console.error(e);
    return { ok: false, error: "Algo ha fallado. Mira el registro." };
  }
}

async function buscarVoces() {
  const boton = $("buscar-voces");
  boton.disabled = true; boton.textContent = "Buscando…";
  const r = await intentar(api.listar_voces($("clave-elevenlabs").value));
  boton.disabled = false; boton.textContent = "Buscar voces";
  if (!r.ok) { $("ayuda-voz").textContent = r.error; return; }
  rellenarVocesElevenlabs(r.voces, $("voz-elevenlabs").value || r.recomendada);
  $("ayuda-voz").textContent = r.voces.length
    ? "Te he marcado la que más se parece a un mayordomo británico. Pulsa Probar voz."
    : "Tu cuenta no tiene voces. Añade alguna en la web de ElevenLabs.";
}

async function probarVoz() {
  const boton = $("probar-voz");
  boton.disabled = true; boton.textContent = "Hablando…";
  $("ayuda-voz").textContent = "";
  const r = await intentar(api.probar_voz(datosVoz()));
  boton.disabled = false; boton.textContent = "Probar voz";
  if (!r.ok) $("ayuda-voz").textContent = r.error;
}

let memoria = [];
function pintarMemoria() {
  const lista = $("lista-memoria");
  lista.replaceChildren();
  if (!memoria.length) {
    const li = document.createElement("li");
    li.className = "vacia"; li.textContent = "Nada todavía.";
    lista.appendChild(li);
    return;
  }
  memoria.forEach((texto, i) => {
    const li = document.createElement("li");
    const span = document.createElement("span");
    span.textContent = texto;
    li.append(span, botonQuitar("Olvidar esto", () => { memoria.splice(i, 1); pintarMemoria(); }));
    lista.appendChild(li);
  });
}

async function abrirAjustes() {
  datosAjustes = await api.obtener_ajustes();
  const cont = $("motores");
  cont.replaceChildren();
  for (const [id, info] of Object.entries(datosAjustes.motores)) {
    const label = document.createElement("label");
    const input = document.createElement("input");
    input.type = "radio"; input.name = "motor"; input.value = id;
    input.checked = id === datosAjustes.motor;
    input.onchange = alCambiarMotor;
    const nombre = document.createElement("span");
    nombre.textContent = info.nombre;
    const desc = document.createElement("small");
    desc.textContent = DESCRIPCION_MOTOR[id] || "";
    label.append(input, nombre, desc);
    cont.appendChild(label);
  }
  alCambiarMotor();
  pintarProgramas();
  $("fila-al-encender").hidden = datosAjustes.abrir_al_encender == null;
  $("abrir-al-encender").checked = !!datosAjustes.abrir_al_encender;
  $("usar-chrome").checked = datosAjustes.usar_chrome;
  pintarPerfilesChrome();
  $("esfuerzo").value = datosAjustes.esfuerzo;
  $("control-pc").checked = datosAjustes.control_pc;
  $("nuevo-chat-tema").checked = datosAjustes.nuevo_chat_al_cambiar_tema;
  $("frase-espera").checked = datosAjustes.frase_espera !== false;
  $("tecla-hablar").value = datosAjustes.tecla_hablar ?? "ctrl+alt+j";
  $("tecla-dictado").value = datosAjustes.tecla_dictado ?? "ctrl+alt+d";
  $("detector-local").checked = datosAjustes.detector_local;
  pintarVozAprendida();
  $("sensibilidad-jarvis").value = datosAjustes.sensibilidad_jarvis || "alta";
  $("actualizar-solo").checked = datosAjustes.actualizar_solo !== false;
  $("interrumpir-hablando").checked = datosAjustes.interrumpir_hablando !== false;
  $("version-actual").textContent = `Versión ${datosAjustes.version}`;
  $("estado-actualizacion").textContent = "";
  if (datosAjustes.actualizar_pide_clave)
    $("ayuda-actualizar").textContent = "Cuando sale una versión nueva, Jarvis te avisa y sale el botón «Actualizar» arriba: la instala con un clic (Linux te pide tu contraseña). Tus ajustes, claves y lo que recuerda no se tocan.";
  $("modelo-auto").checked = datosAjustes.modelo_segun_dificultad;
  $("reservas").checked = datosAjustes.reservas_automaticas;
  $("oido-motor").value = datosAjustes.oido_motor || "google";
  $("ciudad").value = datosAjustes.ciudad || "";
  $("resumen-manana").checked = datosAjustes.resumen_al_encender;
  $("memoria-auto").checked = datosAjustes.memoria_automatica;
  $("wikipedia").checked = datosAjustes.wikipedia !== false;
  ponerContadorAhorro(datosAjustes.ahorro);
  $("ultimo-gasto").textContent = datosAjustes.ultimo_gasto
    ? datosAjustes.ultimo_gasto + " Cada tarea queda apuntada en uso_ia.csv (se abre con Excel)." : "";
  $("modelo-whisper").value = datosAjustes.modelo_whisper || "small";
  alCambiarOido();
  $("ia-local").checked = datosAjustes.ia_local;
  $("modelo-local").value = datosAjustes.modelo_local || "qwen3:8b";
  alCambiarIaLocal();
  $("idioma").value = datosAjustes.idioma;
  alCambiarIdioma();
  $("tema").value = datosAjustes.tema || "azul";
  $("efectos-3d").checked = datosAjustes.efectos_3d !== false;
  $("pantalla-completa").checked = !!datosAjustes.pantalla_completa;
  $("voz-microsoft").replaceChildren();
  for (const [id, texto] of Object.entries(datosAjustes.voces_microsoft || {})) $("voz-microsoft").appendChild(opcion(id, texto));
  $("voz-motor").value = datosAjustes.voz_motor || "elevenlabs";
  $("voz-microsoft").value = datosAjustes.voz_microsoft;
  $("voz-grave").checked = datosAjustes.voz_grave;
  pintarClave("clave-elevenlabs", "elevenlabs");
  rellenarVocesElevenlabs([], datosAjustes.voz_elevenlabs, datosAjustes.voz_elevenlabs_nombre);
  alCambiarVoz();
  $("lista-atajos").replaceChildren();
  for (const [n, u] of Object.entries(datosAjustes.atajos)) filaAtajo(n, u);
  $("lista-rutinas").replaceChildren();
  for (const [n, p] of Object.entries(datosAjustes.rutinas || {})) filaRutina(n, p, (datosAjustes.horarios || {})[n]);
  $("movil-activo").checked = !!(datosAjustes.movil && datosAjustes.movil.activo);
  pintarMovil(datosAjustes.movil);
  $("noticias-resumen").checked = datosAjustes.noticias_resumen !== false;
  $("noticias-url").value = datosAjustes.noticias_url || "";
  $("tratamiento").value = datosAjustes.tratamiento || "";
  memoria = [...(datosAjustes.memoria || [])];
  pintarMemoria();
  $("aviso-ajustes").textContent = "";
  $("velo").hidden = false;
  document.body.classList.add("con-ajustes");
  $("ajustes").classList.add("abierto");
  $("ajustes").setAttribute("aria-hidden", "false");
}

function pintarMovil(m) {
  const activo = $("movil-activo").checked;
  $("movil-datos").hidden = !(activo && m && m.codigo);
  if (m && m.codigo) {
    $("movil-codigo").textContent = m.codigo;
    $("movil-ip").textContent = `${m.ip}:${m.puerto}`;
  }
  let estado = "";
  if (activo && !(m && m.codigo)) estado = "Al guardar, saldrá aquí el código para el móvil.";
  else if (activo && m && !m.funcionando) estado = "Se pondrá en marcha al guardar.";
  else if (activo && m && m.ultimo) estado = `Último móvil: ${m.ultimo}.`;
  $("movil-estado").textContent = estado;
}

function cerrarAjustes() {
  if (ensenando && !$("ensenar-grabar").disabled) cancelarEnsenar();  // a medias: que vuelva a escuchar
  $("velo").hidden = true;
  document.body.classList.remove("con-ajustes");
  $("ajustes").classList.remove("abierto");
  $("ajustes").setAttribute("aria-hidden", "true");
}

async function buscarModelos() {
  const motor = motorElegido();
  const boton = $("buscar-modelos");
  boton.disabled = true; boton.textContent = "Buscando…";
  const r = await intentar(api.listar_modelos(motor, $("clave").value));
  boton.disabled = false; boton.textContent = "Buscar modelos";
  if (!r.ok) { $("ayuda-modelo").textContent = r.error; return; }
  const actual = $("modelo").value;
  rellenarModelos(motor, r.modelos, actual || r.recomendado);
  $("ayuda-modelo").textContent = r.modelos.length
    ? `${r.modelos.length} modelos disponibles. Te he marcado uno rápido.`
    : "No hay modelos. En Ollama, descarga uno con «ollama pull nombre».";
}

async function guardarAjustes() {
  const atajos = {};
  for (const fila of $("lista-atajos").querySelectorAll(".atajo")) {
    const [n, u] = fila.querySelectorAll("input");
    if (n.value.trim() && u.value.trim()) atajos[n.value.trim()] = u.value.trim();
  }
  const rutinas = {}, horarios = {};
  for (const fila of $("lista-rutinas").querySelectorAll(".rutina")) {
    const n = fila.querySelector("input"), p = fila.querySelector("textarea");
    if (!n.value.trim() || !p.value.trim()) continue;
    rutinas[n.value.trim()] = p.value.trim();
    const hora = fila.querySelector(".rutina-hora").value;
    const dias = [...fila.querySelectorAll(".rutina-dias button[aria-pressed=true]")].map(b => Number(b.dataset.dia));
    if (hora && dias.length) horarios[n.value.trim()] = { hora, dias };
  }
  const boton = $("guardar-ajustes");
  boton.disabled = true; boton.textContent = "Guardando…";
  const r = await intentar(api.guardar_ajustes({
    motor: motorElegido(), modelo: $("modelo").value, clave: $("clave").value,
    usar_chrome: $("usar-chrome").checked, perfil_chrome: $("perfil-chrome").value, idioma: $("idioma").value, atajos,
    esfuerzo: $("esfuerzo").value, control_pc: $("control-pc").checked, nuevo_chat_al_cambiar_tema: $("nuevo-chat-tema").checked,
    frase_espera: $("frase-espera").checked, tecla_hablar: $("tecla-hablar").value,
    tecla_dictado: $("tecla-dictado").value,
    ...(datosAjustes.abrir_al_encender == null ? {} : { abrir_al_encender: $("abrir-al-encender").checked }),
    detector_local: $("detector-local").checked, sensibilidad_jarvis: $("sensibilidad-jarvis").value,
    actualizar_solo: $("actualizar-solo").checked, interrumpir_hablando: $("interrumpir-hablando").checked,
    modelo_segun_dificultad: $("modelo-auto").checked,
    reservas_automaticas: $("reservas").checked,
    oido_motor: $("oido-motor").value, modelo_whisper: $("modelo-whisper").value,
    ciudad: $("ciudad").value.trim(), resumen_al_encender: $("resumen-manana").checked, horarios,
    movil_activo: $("movil-activo").checked,
    noticias_resumen: $("noticias-resumen").checked, noticias_url: $("noticias-url").value.trim(),
    tratamiento: $("tratamiento").value.trim(),
    memoria_automatica: $("memoria-auto").checked, wikipedia: $("wikipedia").checked,
    ia_local: $("ia-local").checked, modelo_local: $("modelo-local").value.trim(), rutinas, memoria, tema: $("tema").value,
    efectos_3d: $("efectos-3d").checked, pantalla_completa: $("pantalla-completa").checked, ...datosVoz(),
    clave_playwright: $("clave-playwright").value, clave_brave: $("clave-brave").value,
    clave_reserva_groq: $("clave-reserva-groq").value, clave_reserva_gemini: $("clave-reserva-gemini").value,
  }));
  boton.disabled = false; boton.textContent = "Guardar";
  if (!r.ok) {
    $("aviso-ajustes").textContent = r.error;
    if (r.campo) {  // la clave que no vale: se señala y se deja escrita para corregirla
      const estado = $(`estado-${r.campo}`);
      if (estado) { estado.textContent = r.error; estado.classList.add("clave-mala"); }
      $(r.campo).scrollIntoView({ block: "center", behavior: "smooth" });
      $(r.campo).focus();
    }
    return;
  }
  if (!!r.ingles !== Ingles.activo) Ingles.activar(!!r.ingles, r.ingles ? await api.traducciones() : null);
  document.body.dataset.tema = $("tema").value;
  ponerEfectos3d($("efectos-3d").checked);
  ponerPalabra($("detector-local").checked);
  ponerEstado(estado);
  if (r.aviso) { $("aviso-ajustes").textContent = `Guardado, pero: ${r.aviso}`; return; }
  const antes = datosAjustes && datosAjustes.movil;
  if (r.movil && r.movil.activo && r.movil.funcionando && !(antes && antes.funcionando)) {
    datosAjustes.movil = r.movil;  // recién activado: que se vea el código para escribirlo en el móvil
    pintarMovil(r.movil);
    $("movil-datos").scrollIntoView({ block: "center", behavior: "smooth" });
    $("aviso-ajustes").textContent = "Guardado. Pon el código en el móvil.";
    return;
  }
  cerrarAjustes();
}

/* ---------------------------------------------------------------- arranque */
async function iniciar() {
  api = window.pywebview.api;
  const inicial = await api.estado_inicial();
  if (inicial.ingles) Ingles.activar(true, await api.traducciones());
  document.body.dataset.tema = inicial.tema || "azul";
  ponerEfectos3d(inicial.efectos_3d);
  ponerCompleta(inicial.pantalla_completa);
  document.body.dataset.sistema = inicial.sistema || "windows";
  ponerPalabra(inicial.detector_local);
  mostrarActualizacion(inicial.actualizacion);
  mostrarMotor(inicial.motor);
  if (inicial.mensajes.length) inicial.mensajes.forEach(anadirMensaje); else chatVacio();
  ponerEstado(inicial.estado);
  equipo(); setInterval(equipo, 2000);
  paneles(); setInterval(paneles, 60000);
}

function conectarBotones() {
  $("btn-pausa").onclick = () => api.alternar_pausa();
  $("btn-nuevo-chat").onclick = () => api.nuevo_chat();
  $("btn-parar").onclick = () => api.parar();
  $("btn-ajustes").onclick = abrirAjustes;
  $("motor").onclick = abrirAjustes;
  $("btn-minimizar").onclick = () => api.minimizar();
  $("btn-cerrar").onclick = () => api.ocultar();
  $("btn-micro").onclick = tocarBola;
  $("dock-hablar").onclick = tocarBola;
  $("dock-nuevo").onclick = () => api.nuevo_chat();
  $("dock-ajustes").onclick = abrirAjustes;
  $("dock-atajos").onclick = () => abrirMenu("atajos");
  $("dock-rutinas").onclick = () => abrirMenu("rutinas");
  $("dock-completa").onclick = pantallaCompleta;
  $("btn-completa").onclick = pantallaCompleta;
  document.addEventListener("pointerdown", (e) => {
    if (menuAbierto && !e.target.closest("#menu-dock, #dock-atajos, #dock-rutinas")) cerrarMenu();
  });
  $("entrada").onsubmit = (e) => {
    e.preventDefault();
    const texto = $("texto").value.trim();
    if (texto) { api.enviar(texto); $("texto").value = ""; }
  };
  $("confirmar-si").onclick = () => api.responder_confirmacion(true);
  $("confirmar-no").onclick = () => api.responder_confirmacion(false);
  $("ajustes-cerrar").onclick = cerrarAjustes;
  $("cancelar-ajustes").onclick = cerrarAjustes;
  $("velo").onclick = cerrarAjustes;
  $("guardar-ajustes").onclick = guardarAjustes;
  $("buscar-modelos").onclick = buscarModelos;
  $("anadir-atajo").onclick = () => filaAtajo().focus();
  $("anadir-rutina").onclick = () => filaRutina().focus();
  $("voz-motor").onchange = alCambiarVoz;
  $("ia-local").onchange = alCambiarIaLocal;
  $("oido-motor").onchange = () => { alCambiarOido(); alCambiarIdioma(); };
  $("idioma").onchange = alCambiarIdioma;
  $("modelo-local").oninput = alCambiarIaLocal;
  $("buscar-voces").onclick = buscarVoces;
  $("probar-voz").onclick = probarVoz;
  $("arreglar-voz-local").onclick = arreglarVozLocal;
  $("ensenar-voz").onclick = empezarEnsenar;
  $("ensenar-grabar").onclick = grabarEnsenar;
  $("ensenar-cancelar").onclick = cancelarEnsenar;
  $("borrar-voz").onclick = borrarVoz;
  $("borrar-clave-elevenlabs").onclick = () => borrarClave("clave-elevenlabs");
  $("borrar-clave").onclick = () => borrarClave("clave");
  $("ver-clave-elevenlabs").onclick = () => {
    const c = $("clave-elevenlabs");
    c.type = c.type === "password" ? "text" : "password";
    $("ver-clave-elevenlabs").textContent = c.type === "password" ? "Ver" : "Ocultar";
  };
  $("movil-activo").onchange = () => pintarMovil(datosAjustes && datosAjustes.movil);
  $("movil-otro").onclick = async () => {
    const m = await api.movil_otro_codigo();
    if (datosAjustes) datosAjustes.movil = m;
    pintarMovil(m);
  };
  $("enlace-apk").onclick = (e) => { e.preventDefault(); api.abrir_web("https://github.com/Samuel1111111111/Jarvis/releases/latest"); };
  $("enlace-elevenlabs").onclick = (e) => { e.preventDefault(); api.abrir_web("https://elevenlabs.io/app/settings/api-keys"); };
  $("enlace-clave").onclick = (e) => { e.preventDefault(); if (e.target.dataset.url) api.abrir_web(e.target.dataset.url); };
  $("salir-jarvis").onclick = () => api.salir();
  $("btn-actualizar").onclick = () => api.actualizar_ahora();
  $("buscar-actualizacion").onclick = async () => {
    $("estado-actualizacion").textContent = "Mirando…";
    const r = await api.buscar_actualizacion();
    $("estado-actualizacion").textContent = r.texto;
  };
  $("enlace-node").onclick = (e) => { e.preventDefault(); api.abrir_web("https://nodejs.org/es/download"); };
  $("enlace-playwright").onclick = (e) => { e.preventDefault(); api.abrir_web("https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm"); };
  for (const enlace of document.querySelectorAll("a[data-web]"))
    enlace.onclick = (e) => { e.preventDefault(); api.abrir_web(enlace.dataset.web); };
  $("enlace-brave").onclick = (e) => { e.preventDefault(); api.abrir_web("https://brave.com/search/api/"); };
  document.addEventListener("keydown", (e) => {
    if (e.key === "F11") { e.preventDefault(); pantallaCompleta(); }
    else if (e.key === "Escape") {
      if (menuAbierto) cerrarMenu();
      else if ($("ajustes").classList.contains("abierto")) cerrarAjustes();
      else if (document.body.classList.contains("completa")) pantallaCompleta();
    }
  });
}

fondo = new Fondo3D($("fondo3d"));
nucleo = new Nucleo3D($("nucleo"), { alPulsar: tocarBola, alPintar: moverApp });
reloj(); setInterval(reloj, 1000);
conectarBotones();
if (window.pywebview?.api) iniciar(); else window.addEventListener("pywebviewready", iniciar);
