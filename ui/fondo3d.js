// JARVIS — el fondo: una ciudad de noche hecha por código, un suelo de rejilla en 3D que avanza hacia ti
// y luces que flotan. Se dibuja a 30 imágenes por segundo y en baja resolución, para no gastar.
"use strict";

class Fondo3D {
  constructor(lienzo) {
    this.lienzo = lienzo;
    this.g = lienzo.getContext("2d");
    this.movimiento = true;
    this.color = [79, 216, 255];
    this.t = 0;
    this.anterior = performance.now();
    this.cuadro = 0;
    this.motas = Array.from({ length: 70 }, () => this.mota(true));
    this.semilla = 7;
    this.reducido = matchMedia("(prefers-reduced-motion: reduce)").matches;
    addEventListener("resize", () => this.medir());
    this.medir();
    requestAnimationFrame((t) => this.pintar(t));
  }

  azar() {  // siempre la misma ciudad
    this.semilla = (this.semilla * 16807) % 2147483647;
    return this.semilla / 2147483647;
  }

  mota(inicio = false) {
    return { x: Math.random() * 2 - 1, y: Math.random() * .9 - .55, z: inicio ? Math.random() : 1, v: .02 + Math.random() * .04 };
  }

  medir() {
    const escala = Math.min(1, 1600 / Math.max(innerWidth, 1));  // como mucho 1600 px de ancho: es un fondo
    this.lienzo.width = Math.round(innerWidth * escala);
    this.lienzo.height = Math.round(innerHeight * escala);
    this.horizonte = this.lienzo.height * .62;
    this.ciudad = null;  // se vuelve a dibujar con el tamaño nuevo
    this.dibujarEstatico();
  }

  // La ciudad y el cielo no se mueven: se dibujan una vez y luego solo se copian
  ciudadDibujada() {
    const W = this.lienzo.width, H = this.lienzo.height, hz = this.horizonte;
    const c = document.createElement("canvas");
    c.width = W; c.height = H;
    const g = c.getContext("2d");
    const cielo = g.createLinearGradient(0, 0, 0, hz);
    cielo.addColorStop(0, "#01050b");
    cielo.addColorStop(1, "#06182a");
    g.fillStyle = cielo;
    g.fillRect(0, 0, W, hz);
    this.semilla = 7;
    // Tres filas de edificios: los de atrás más bajos y oscuros
    for (const [capa, alto, oscuro, luces] of [[0, .22, "#05121f", .25], [1, .32, "#040e19", .45], [2, .2, "#030a12", .6]]) {
      let x = -20;
      while (x < W + 20) {
        const ancho = (18 + this.azar() * 46) * (1 + capa * .35);
        const altura = hz * alto * (.35 + this.azar() * (this.azar() < .12 ? 1.6 : .9)) * (capa === 2 ? .8 : 1);
        const y = hz - altura + capa * 6;
        g.fillStyle = oscuro;
        g.fillRect(x, y, ancho, altura + 4);
        g.fillStyle = `rgba(120, 210, 255, ${.05 + capa * .03})`;  // el borde de arriba, iluminado
        g.fillRect(x, y, ancho, 1);
        for (let wy = y + 5; wy < hz - 4; wy += 6) {  // ventanas encendidas
          for (let wx = x + 4; wx < x + ancho - 4; wx += 5) {
            if (this.azar() < luces * .32) {
              const calida = this.azar() < .25;
              g.fillStyle = calida ? `rgba(255, 196, 120, ${.25 + this.azar() * .4})` : `rgba(140, 220, 255, ${.2 + this.azar() * .45})`;
              g.fillRect(wx, wy, 2, 2);
            }
          }
        }
        x += ancho + this.azar() * 6;
      }
    }
    // Niebla de luz sobre el horizonte
    const niebla = g.createLinearGradient(0, hz - 70, 0, hz + 10);
    niebla.addColorStop(0, "rgba(40, 140, 200, 0)");
    niebla.addColorStop(1, "rgba(40, 140, 200, .16)");
    g.fillStyle = niebla;
    g.fillRect(0, hz - 70, W, 80);
    return c;
  }

  dibujarEstatico() {
    if (!this.lienzo.width) return;
    this.ciudad = this.ciudadDibujada();
    this.pintarCuadro(0);
  }

  pintar(ahora) {
    requestAnimationFrame((t) => this.pintar(t));
    const dt = Math.min(.1, (ahora - this.anterior) / 1000);
    this.anterior = ahora;
    if (document.hidden || !this.movimiento || this.reducido) return;
    if (this.cuadro++ % 2) return;  // 30 por segundo
    this.t += dt * 2;
    this.pintarCuadro(dt * 2);
  }

  pintarCuadro(dt) {
    const g = this.g, W = this.lienzo.width, H = this.lienzo.height, hz = this.horizonte;
    if (!this.ciudad) return;
    g.globalCompositeOperation = "source-over";
    g.drawImage(this.ciudad, 0, 0);
    const suelo = g.createLinearGradient(0, hz, 0, H);
    suelo.addColorStop(0, "#04101c");
    suelo.addColorStop(1, "#010409");
    g.fillStyle = suelo;
    g.fillRect(0, hz, W, H - hz);

    const [r, v, a] = this.color.map(Math.round);
    const rgba = (o) => `rgba(${r},${v},${a},${o})`;
    g.globalCompositeOperation = "lighter";

    // El suelo: líneas que salen del punto de fuga y líneas que vienen hacia ti
    const cx = W / 2;
    g.lineWidth = 1;
    for (let i = -24; i <= 24; i++) {
      const xAbajo = cx + i * W * .09;
      const grad = g.createLinearGradient(0, hz, 0, H);
      grad.addColorStop(0, rgba(0));
      grad.addColorStop(1, rgba(.22));
      g.strokeStyle = grad;
      g.beginPath(); g.moveTo(cx + i * 6, hz); g.lineTo(xAbajo, H); g.stroke();
    }
    const avance = (this.t * .25) % 1;
    for (let k = 0; k < 14; k++) {
      const z = (k + 1 - avance) / 14;            // 1 lejos, 0 cerca
      const y = hz + (H - hz) * Math.pow(1 - z, 2.4);
      g.strokeStyle = rgba(.03 + .2 * Math.pow(1 - z, 2));
      g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke();
    }

    // Motas de luz que se acercan despacio
    for (const m of this.motas) {
      m.z -= m.v * dt;
      if (m.z <= .05) Object.assign(m, this.mota());
      const f = 1 / m.z;
      const x = cx + m.x * W * .5 * f * .35, y = hz * .7 + m.y * H * f * .3;
      if (x < 0 || x > W || y < 0 || y > H) { Object.assign(m, this.mota()); continue; }
      const tam = Math.min(3, .6 + (1 - m.z) * 2.2);
      g.fillStyle = rgba(.15 + (1 - m.z) * .45);
      g.fillRect(x, y, tam, tam);
    }
    g.globalCompositeOperation = "source-over";
  }

  ponerColor(rgb) {
    this.color = rgb;
    if (!this.movimiento || this.reducido) this.pintarCuadro(0);
  }
}
