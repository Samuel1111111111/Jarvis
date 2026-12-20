// JARVIS — el núcleo en 3D: una esfera de puntos con anillos que giran a su alrededor.
// Se mueve al ritmo de la voz (Python manda lo fuerte que suena cada trozo de la frase),
// se puede girar arrastrándola y, si se pulsa, Jarvis escucha.
"use strict";

class Nucleo3D {
  constructor(lienzo, { alPulsar = null, alPintar = null } = {}) {
    this.lienzo = lienzo;
    this.g = lienzo.getContext("2d");
    this.alPulsar = alPulsar;
    this.alPintar = alPintar;
    this.estado = "iniciando";
    this.movimiento = true;  // false: la bola gira, pero no flota ni se balancea
    this.datos = { cpu: 0, ram: 0 };

    this.color = [79, 216, 255];
    this.colorObjetivo = [...this.color];
    this.sonda = document.createElement("i");  // para leer el color del estado (var(--acento)) en rgb
    this.sonda.style.cssText = "position:absolute;width:0;height:0;color:var(--acento);pointer-events:none";
    lienzo.parentElement.appendChild(this.sonda);

    this.niveles = null;     // la voz que está sonando: un nivel cada `paso` segundos
    this.inicioVoz = 0;
    this.paso = 0.05;
    this.nivel = 0;          // nivel de voz suavizado, de 0 a 1
    this.excitacion = 0;     // sube de golpe al despertar o al llegar un mensaje

    this.giro = { x: -0.38, y: 0.6 };   // orientación de la bola
    this.vel = { x: 0, y: 0 };          // inercia al soltarla después de arrastrar
    this.velocidadAnillos = 1;
    this.tiempo = 0;
    this.anterior = performance.now();
    this.arranque = 0;       // 0 → 1: la bola se monta al abrir la ventana
    this.pulsos = [];
    this.cuadro = 0;

    this.puntos = Nucleo3D.esfera(460);
    this.anillos = [
      { r: 1.42, inclX: 1.18, inclZ: 0.28, vel: 0.5, grosor: 2, tramos: [[0, .27], [.31, .34], [.40, .69], [.74, .95]], sat: true },
      { r: 1.64, inclX: -0.55, inclZ: -0.92, vel: -0.33, grosor: 1.2, puntos: 72 },
      { r: 1.86, inclX: 0.12, inclZ: 1.42, vel: 0.21, grosor: 3, tramos: [[0, .11], [.5, .61]], sat: true },
    ];
    for (const a of this.anillos) a.angulo = Math.random() * Math.PI * 2;

    this.arrastre = null;
    lienzo.addEventListener("pointerdown", (e) => this.empezarArrastre(e));
    lienzo.addEventListener("pointermove", (e) => this.arrastrar(e));
    lienzo.addEventListener("pointerup", (e) => this.soltar(e));
    lienzo.addEventListener("pointercancel", () => { this.arrastre = null; });

    this.reducido = matchMedia("(prefers-reduced-motion: reduce)").matches;
    new ResizeObserver(() => this.medir()).observe(lienzo);
    this.medir();
    requestAnimationFrame((t) => this.pintar(t));
  }

  // Puntos repartidos por igual en una esfera (espiral de Fibonacci)
  static esfera(n) {
    const puntos = [], oro = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < n; i++) {
      const y = 1 - (i / (n - 1)) * 2, r = Math.sqrt(1 - y * y), a = i * oro;
      puntos.push({
        x: Math.cos(a) * r, y, z: Math.sin(a) * r,
        // de dónde viene al montarse la bola
        ex: (Math.random() - .5) * 9, ey: (Math.random() - .5) * 9, ez: (Math.random() - .5) * 4,
        retraso: Math.random() * .45,
      });
    }
    return puntos;
  }

  medir() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const ancho = this.lienzo.clientWidth, alto = this.lienzo.clientHeight;
    if (!ancho || !alto) return;
    this.lienzo.width = Math.round(ancho * dpr);
    this.lienzo.height = Math.round(alto * dpr);
    this.dpr = dpr;
    this.S = Math.min(this.lienzo.width, this.lienzo.height) / 2;  // medio lado
  }

  /* ------------------------------------------------------------- lo de fuera */
  ponerEstado(estado) {
    const antes = this.estado;
    this.estado = estado;
    if (estado !== "hablando") this.niveles = null;
    if (estado === "escuchando" && antes !== "escuchando") this.pulso();
    requestAnimationFrame(() => this.leerColor());  // cuando el CSS ya haya cambiado el color
  }

  leerColor() {
    const m = getComputedStyle(this.sonda).color.match(/[\d.]+/g);
    if (m && m.length >= 3) this.colorObjetivo = m.slice(0, 3).map(Number);
  }

  voz(niveles, paso) {
    this.niveles = Array.isArray(niveles) && niveles.length ? niveles : null;
    this.paso = paso || 0.05;
    this.inicioVoz = performance.now();
  }

  pulso() {
    this.pulsos.push(0);
    this.excitacion = 1;
  }

  /* ----------------------------------------------------- girarla con el ratón */
  empezarArrastre(e) {
    this.lienzo.setPointerCapture(e.pointerId);
    this.arrastre = { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t0: performance.now(), movido: 0 };
  }

  arrastrar(e) {
    const a = this.arrastre;
    if (!a) return;
    const dx = e.clientX - a.x, dy = e.clientY - a.y;
    a.x = e.clientX; a.y = e.clientY;
    a.movido += Math.abs(dx) + Math.abs(dy);
    this.giro.y += dx * 0.012;
    this.giro.x = Math.max(-1.4, Math.min(1.4, this.giro.x + dy * 0.012));
    this.vel = { x: dy * 0.012, y: dx * 0.012 };
  }

  soltar() {
    const a = this.arrastre;
    this.arrastre = null;
    if (a && a.movido < 6 && performance.now() - a.t0 < 400) {
      this.vel.y += 0.25;  // un toque: da un giro y Jarvis escucha
      this.pulso();
      this.alPulsar?.();
    }
  }

  /* --------------------------------------------------------------- dibujar */
  nivelDeVoz(ahora) {
    if (this.estado !== "hablando") return 0;
    if (!this.niveles) {  // sin el audio (voz del sistema): un ritmo de habla inventado
      const t = this.tiempo;
      return Math.max(0, .35 + .3 * Math.sin(t * 13) * Math.sin(t * 4.1) + .2 * Math.sin(t * 27));
    }
    const i = (ahora - this.inicioVoz) / 1000 / this.paso;
    const a = this.niveles[Math.floor(i)], b = this.niveles[Math.floor(i) + 1];
    if (a === undefined) return 0;
    return b === undefined ? a : a + (b - a) * (i % 1);
  }

  pintar(ahora) {
    requestAnimationFrame((t) => this.pintar(t));
    const dt = Math.min(.05, (ahora - this.anterior) / 1000);
    this.anterior = ahora;
    if (document.hidden || !this.S) return;
    // En reposo basta con 30 imágenes por segundo (gasta la mitad)
    const tranquilo = (this.estado === "esperando" || this.estado === "pausado") && !this.arrastre
      && !this.pulsos.length && this.arranque >= 1;
    if (tranquilo && (this.cuadro++ % 2)) return;
    const paso = tranquilo ? dt * 2 : dt;
    const lento = this.reducido ? .25 : 1;
    this.tiempo += paso * lento;
    const t = this.tiempo;

    // Valores que van poco a poco hacia su objetivo
    const voz = this.nivelDeVoz(ahora);
    this.nivel += (voz - this.nivel) * Math.min(1, paso * (voz > this.nivel ? 22 : 9));
    this.excitacion = Math.max(0, this.excitacion - paso * 1.2);
    for (let k = 0; k < 3; k++) this.color[k] += (this.colorObjetivo[k] - this.color[k]) * Math.min(1, paso * 5);
    this.arranque = Math.min(1, this.arranque + paso / 2.4);
    const velObjetivo = { pensando: 4.5, escuchando: 2.2, hablando: 1.6 + this.nivel * 2, dictando: 1.8,
      pausado: .08, error: 3 }[this.estado] ?? 1;
    this.velocidadAnillos += (velObjetivo - this.velocidadAnillos) * Math.min(1, paso * 2);

    if (!this.arrastre) {
      const giroPropio = this.estado === "pausado" ? .02 : .16 + this.nivel * .5 + (this.estado === "pensando" ? .5 : 0);
      this.giro.y += giroPropio * paso * lento + this.vel.y;
      this.giro.x = Math.max(-1.4, Math.min(1.4, this.giro.x + this.vel.x));
      this.vel.x *= .93; this.vel.y *= .95;
      if (Math.abs(this.vel.y) < 1e-4) this.vel.y = 0;
      if (Math.abs(this.vel.x) < 1e-4) this.vel.x = 0;
      this.giro.x += (-0.38 - this.giro.x) * paso * .6;  // vuelve poco a poco a su inclinación
    }
    for (const a of this.anillos) a.angulo += a.vel * this.velocidadAnillos * paso * lento;

    const g = this.g, S = this.S, W = this.lienzo.width, H = this.lienzo.height;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, W, H);

    // La bola flota, se balancea al hablar y tiembla si hay un error
    const mover = this.movimiento && !this.reducido;
    let cx = W / 2, cy = H / 2, ladeo = 0;
    if (mover) {
      cy += Math.sin(t * .9) * S * .018;
      if (this.estado === "hablando") {
        cy += Math.sin(t * 2.1) * S * .02 * (.4 + this.nivel);
        cx += Math.sin(t * 1.3) * S * .025 * (.4 + this.nivel);
        ladeo = Math.sin(t * 1.1) * .12 * (.3 + this.nivel);
      }
      if (this.estado === "error") { cx += (Math.random() - .5) * S * .02; cy += (Math.random() - .5) * S * .02; }
    }
    const R = S * .3 * (1 + this.nivel * .1 + this.excitacion * .06) * (.6 + .4 * Nucleo3D.suave(this.arranque));
    const [cr, cg, cb] = this.color.map(Math.round);
    const rgba = (a) => `rgba(${cr},${cg},${cb},${a})`;
    const apagado = this.estado === "pausado" ? .45 : 1;

    // Rotación: primero el giro (eje y), luego la inclinación (eje x), luego el ladeo (eje z)
    const sy = Math.sin(this.giro.y), cyR = Math.cos(this.giro.y);
    const sx = Math.sin(this.giro.x), cxR = Math.cos(this.giro.x);
    const sz = Math.sin(ladeo), czR = Math.cos(ladeo);
    const D = 6;  // distancia de la cámara (en radios)
    const proyectar = (x, y, z) => {
      let x1 = x * cyR + z * sy, z1 = -x * sy + z * cyR;
      let y1 = y * cxR - z1 * sx, z2 = y * sx + z1 * cxR;
      const x2 = x1 * czR - y1 * sz, y2 = x1 * sz + y1 * czR;
      const f = D / (D - z2);
      return [cx + x2 * R * f, cy + y2 * R * f, z2, f];
    };

    g.globalCompositeOperation = "lighter";

    // Resplandor del centro
    const brillo = (.55 + this.nivel * .45 + this.excitacion * .3) * apagado;
    const rg = g.createRadialGradient(cx, cy, 0, cx, cy, R * (1.25 + this.nivel * .5));
    rg.addColorStop(0, `rgba(255,255,255,${.55 * brillo})`);
    rg.addColorStop(.22, rgba(.45 * brillo));
    rg.addColorStop(1, rgba(0));
    g.fillStyle = rg;
    g.beginPath(); g.arc(cx, cy, R * (1.25 + this.nivel * .5), 0, Math.PI * 2); g.fill();

    // Paralelos (la rejilla de la esfera)
    g.lineWidth = Math.max(1, this.dpr * .8);
    for (const lat of [-.72, -.38, 0, .38, .72]) {
      const rr = Math.sqrt(1 - lat * lat);
      this.trazo((u) => proyectar(Math.cos(u) * rr, lat, Math.sin(u) * rr), 0, 1, 56, (z) => rgba((.05 + .16 * (z + 1) / 2) * apagado));
    }

    // Los puntos de la esfera
    const a = this.arranque;
    const onda = this.estado === "escuchando" ? .07 : this.estado === "hablando" ? .05 + this.nivel * .24
      : this.estado === "dictando" ? .06 : this.estado === "pensando" ? .03 : .025;
    const rapidez = this.estado === "escuchando" ? 6 : this.estado === "hablando" ? 5 : 1.6;
    const franja = this.estado === "pensando" ? Math.sin(t * 2.4) : null;  // al pensar, una franja recorre la bola
    const cubos = [[], [], [], [], []];
    for (const p of this.puntos) {
      let k = Math.min(1, Math.max(0, (a - p.retraso) / (1 - .45)));
      k = Nucleo3D.suave(k);
      const ruido = Math.sin(3 * p.x + t * rapidez) * Math.sin(3.3 * p.y + t * rapidez * .83) * Math.sin(2.9 * p.z + t * rapidez * .71);
      const r = 1 + onda * ruido + this.excitacion * .08 * Math.sin(t * 20 + p.y * 8);
      const x = p.ex + (p.x * r - p.ex) * k, y = p.ey + (p.y * r - p.ey) * k, z = p.ez + (p.z * r - p.ez) * k;
      const [px, py, pz, f] = proyectar(x, y, z);
      const cerca = (pz + 1) / 2;
      let fuerza = .15 + .85 * cerca * cerca;
      if (franja !== null && Math.abs(y - franja) < .14) fuerza = Math.min(1.4, fuerza + .9);
      cubos[Math.min(4, Math.floor(fuerza * 3.6))].push(px, py, (.7 + cerca * 1.3) * f * this.dpr);
    }
    cubos.forEach((lista, i) => {
      g.fillStyle = i >= 4 ? `rgba(255,255,255,${.85 * apagado})` : rgba((.2 + i * .22) * apagado);
      for (let j = 0; j < lista.length; j += 3) {
        const s = lista[j + 2];
        g.fillRect(lista[j] - s / 2, lista[j + 1] - s / 2, s, s);
      }
    });

    // Anillos que giran alrededor, cada uno con su inclinación
    const escalaAnillos = Nucleo3D.suave(Math.min(1, Math.max(0, (a - .35) / .65)));
    for (const an of this.anillos) {
      const six = Math.sin(an.inclX), cix = Math.cos(an.inclX), siz = Math.sin(an.inclZ), ciz = Math.cos(an.inclZ);
      const radio = an.r * escalaAnillos;
      const punto = (u) => {
        const th = u * Math.PI * 2 + an.angulo;
        let x = Math.cos(th) * radio, y = 0, z = Math.sin(th) * radio;
        const y1 = y * cix - z * six, z1 = y * six + z * cix;
        const x2 = x * ciz - y1 * siz, y2 = x * siz + y1 * ciz;
        return proyectar(x2, y2, z1);
      };
      const color = (z) => rgba((.18 + .7 * Math.min(1, (z + 2) / 4)) * apagado);
      g.lineWidth = an.grosor * this.dpr * (1 + this.nivel * .6);
      if (an.puntos) {
        for (let i = 0; i < an.puntos; i++) {
          const [x, y, z] = punto(i / an.puntos);
          g.fillStyle = color(z);
          const s = (i % 6 === 0 ? 3 : 1.6) * this.dpr;
          g.fillRect(x - s / 2, y - s / 2, s, s);
        }
      } else {
        for (const [d, h] of an.tramos) this.trazo(punto, d, h, Math.ceil((h - d) * 90), color);
      }
      if (an.sat && escalaAnillos > .9) {  // una luz que corre por el anillo
        const [x, y, z] = punto((t * .07 * this.velocidadAnillos) % 1);
        const halo = g.createRadialGradient(x, y, 0, x, y, 9 * this.dpr);
        halo.addColorStop(0, `rgba(255,255,255,${.9 * apagado})`);
        halo.addColorStop(.4, rgba(.6 * apagado * (z > -1 ? 1 : .5)));
        halo.addColorStop(1, rgba(0));
        g.fillStyle = halo;
        g.beginPath(); g.arc(x, y, 9 * this.dpr, 0, Math.PI * 2); g.fill();
      }
    }

    // Barras de la voz alrededor de la bola (planas, de cara a ti)
    const barras = 72, rBarra = R * 1.3;
    g.lineWidth = 2.2 * this.dpr;
    g.lineCap = "round";
    g.strokeStyle = rgba(.75 * apagado);
    g.beginPath();
    for (let i = 0; i < barras; i++) {
      const ang = (i / barras) * Math.PI * 2 - Math.PI / 2;
      let largo;
      switch (this.estado) {
        case "hablando": largo = .03 + this.nivel * (.12 + .18 * Math.abs(Math.sin(i * 1.7 + t * 9))); break;
        case "escuchando": largo = .04 + .08 * Math.abs(Math.sin(t * 6 + i * .9)); break;
        case "pensando": largo = .02 + .1 * Math.max(0, Math.sin(t * 5 - i * .35)); break;
        case "pausado": largo = .008; break;
        default: largo = .015 + .02 * Math.abs(Math.sin(t * 1.2 + i * .4));
      }
      largo *= R * escalaAnillos;
      g.moveTo(cx + Math.cos(ang) * rBarra, cy + Math.sin(ang) * rBarra);
      g.lineTo(cx + Math.cos(ang) * (rBarra + largo), cy + Math.sin(ang) * (rBarra + largo));
    }
    g.stroke();

    // Escala exterior con marcas y datos que viajan por ella
    const rEscala = S * .9;
    const giroEscala = t * .05;
    const montada = Math.min(1, a * 1.3);
    g.lineWidth = this.dpr;
    g.beginPath();
    for (let i = 0; i < 120 * montada; i++) {
      const ang = (i / 120) * Math.PI * 2 + giroEscala;
      const larga = i % 10 === 0, r1 = rEscala * (larga ? .94 : .965);
      g.moveTo(cx + Math.cos(ang) * r1, cy + Math.sin(ang) * r1);
      g.lineTo(cx + Math.cos(ang) * rEscala, cy + Math.sin(ang) * rEscala);
    }
    g.strokeStyle = rgba(.45 * apagado);
    g.stroke();
    g.lineWidth = 2.5 * this.dpr;
    g.strokeStyle = rgba(.8 * apagado);
    g.beginPath(); g.arc(cx, cy, rEscala * 1.02, -giroEscala * 3, -giroEscala * 3 + Math.PI * .42 * montada); g.stroke();
    g.beginPath(); g.arc(cx, cy, rEscala * 1.02, Math.PI - giroEscala * 3, Math.PI - giroEscala * 3 + Math.PI * .18 * montada); g.stroke();

    // La mira: marcas en cruz y cuatro esquinas que se cierran sobre la bola, como un visor que analiza
    if (montada >= 1) {
      const pensando = this.estado === "pensando" || this.estado === "escuchando";
      g.strokeStyle = rgba(.6 * apagado);
      g.lineWidth = 1.5 * this.dpr;
      g.beginPath();
      for (let k = 0; k < 4; k++) {
        const c1 = Math.cos(k * Math.PI / 2), s1 = Math.sin(k * Math.PI / 2);
        g.moveTo(cx + c1 * S * .75, cy + s1 * S * .75);
        g.lineTo(cx + c1 * S * .84, cy + s1 * S * .84);
      }
      g.stroke();
      const e = S * (.6 - (pensando ? .04 + .02 * Math.sin(t * 6) : 0)), l = S * .09;
      g.lineWidth = 2 * this.dpr;
      g.strokeStyle = rgba(.75 * apagado);
      for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
        g.beginPath();
        g.moveTo(cx + sx * e, cy + sy * (e - l));
        g.lineTo(cx + sx * e, cy + sy * e);
        g.lineTo(cx + sx * (e - l), cy + sy * e);
        g.stroke();
      }
    }

    if (montada >= 1) {
      const ingles = typeof Ingles !== "undefined" && Ingles.activo;
      const datos = [`CPU ${Math.round(this.datos.cpu)}%`, `MEM ${Math.round(this.datos.ram)}%`,
        this.estado === "hablando" ? `${ingles ? "VOICE" : "VOZ"} ${Math.round(this.nivel * 100)}`
          : (ingles ? Ingles.traducir(this.estado.charAt(0).toUpperCase() + this.estado.slice(1)) : this.estado).toUpperCase(),
        new Date().toLocaleTimeString(ingles ? "en-GB" : "es-ES")];
      g.font = `${10.5 * this.dpr}px "Cascadia Mono", "SF Mono", Menlo, Consolas, monospace`;
      g.textBaseline = "middle";
      datos.forEach((texto, i) => {
        const ang = giroEscala + i * Math.PI / 2 + Math.PI / 4;
        const x1 = cx + Math.cos(ang) * rEscala * .94, y1 = cy + Math.sin(ang) * rEscala * .94;
        const x2 = cx + Math.cos(ang) * rEscala * .84, y2 = cy + Math.sin(ang) * rEscala * .84;
        g.strokeStyle = rgba(.35 * apagado);
        g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
        g.fillStyle = rgba(.85 * apagado);
        g.textAlign = Math.cos(ang) >= 0 ? "right" : "left";
        g.fillText(texto, x2 + (Math.cos(ang) >= 0 ? -4 : 4) * this.dpr, y2);
      });
    }

    // Ondas que salen al despertar o al tocarla
    this.pulsos = this.pulsos.map((p) => p + paso / 1.3).filter((p) => p < 1);
    for (const p of this.pulsos) {
      g.strokeStyle = rgba((1 - p) * .8);
      g.lineWidth = (1 - p) * 4 * this.dpr;
      g.beginPath(); g.arc(cx, cy, R * (1.1 + p * 2.2), 0, Math.PI * 2); g.stroke();
    }

    g.globalCompositeOperation = "source-over";
    this.alPintar?.({ t, nivel: this.nivel, estado: this.estado });
  }

  // Dibuja una curva de u=desde a u=hasta, con el color según lo cerca que está cada trozo
  trazo(punto, desde, hasta, n, color) {
    const g = this.g;
    let previo = punto(desde);
    for (let i = 1; i <= n; i++) {
      const actual = punto(desde + (hasta - desde) * (i / n));
      g.strokeStyle = color((previo[2] + actual[2]) / 2);
      g.beginPath(); g.moveTo(previo[0], previo[1]); g.lineTo(actual[0], actual[1]); g.stroke();
      previo = actual;
    }
  }

  static suave(k) { return k * k * (3 - 2 * k); }
}
