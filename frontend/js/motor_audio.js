/**
 * Motor de Audio Reactivo Pro V4 (Web Audio API + DSP).
 * Correcciones y mejoras clave:
 * - CERO ACOPLE de micrófono: el nodo analizador NUNCA se conecta a las bocinas (destination).
 * - Contraste dinámico real: evita que canciones fuertes dejen los LEDs pegados al 100% en blanco.
 * - Puerta de Ruido (Noise Gate) con histéresis + Calibración automática de 2s.
 * - 6 bandas de frecuencia + soporte completo para Color Fijo por Tira (OUT 1..6) e Intercalados.
 */

const PALETAS_MUSICALES = {
  neon: [
    [255, 0, 85, 0],
    [0, 240, 170, 0],
    [0, 110, 255, 0],
    [200, 0, 255, 0],
    [255, 190, 0, 0],
  ],
  fuego: [
    [255, 20, 0, 0],
    [255, 95, 0, 15],
    [255, 185, 0, 30],
    [255, 45, 25, 0],
  ],
  oceano: [
    [0, 80, 255, 0],
    [0, 210, 255, 20],
    [0, 255, 160, 0],
    [70, 40, 255, 0],
  ],
  rave: [
    [180, 0, 255, 0],
    [0, 255, 80, 0],
    [255, 0, 180, 0],
    [0, 220, 255, 0],
  ],
  arcoiris: [
    [255, 0, 0, 0],
    [255, 150, 0, 0],
    [0, 255, 0, 0],
    [0, 255, 255, 0],
    [0, 60, 255, 0],
    [190, 0, 255, 0],
  ],
  vaporwave: [
    [255, 20, 145, 0],
    [0, 235, 255, 0],
    [150, 40, 255, 0],
    [255, 110, 199, 20],
  ],
  navidad: [
    [255, 0, 20, 0],
    [0, 220, 50, 0],
    [255, 175, 0, 40],
    [255, 200, 140, 200],
  ],
  tropical: [
    [255, 70, 50, 0],
    [0, 225, 185, 0],
    [160, 255, 0, 0],
    [255, 210, 0, 0],
  ],
  monocromo_blanco: [
    [0, 0, 0, 255],
    [200, 225, 255, 180],
    [255, 185, 100, 220],
    [255, 255, 255, 255],
  ],
};

function hsvARgb(h, s, v) {
  const hh = ((h % 1) + 1) % 1 * 6;
  const c = v * s;
  const x = c * (1 - Math.abs((hh % 2) - 1));
  const m = v - c;
  let r = 0, g = 0, b = 0;
  if (hh < 1) [r, g, b] = [c, x, 0];
  else if (hh < 2) [r, g, b] = [x, c, 0];
  else if (hh < 3) [r, g, b] = [0, c, x];
  else if (hh < 4) [r, g, b] = [0, x, c];
  else if (hh < 5) [r, g, b] = [x, 0, c];
  else [r, g, b] = [c, 0, x];
  return [(r + m) * 255, (g + m) * 255, (b + m) * 255];
}

function convertirHexARGBW(hex) {
  const limpio = String(hex || "#ff0055").replace("#", "");
  if (limpio.length !== 6) return [255, 0, 85, 0];
  return [
    parseInt(limpio.slice(0, 2), 16),
    parseInt(limpio.slice(2, 4), 16),
    parseInt(limpio.slice(4, 6), 16),
    0,
  ];
}

class MotorAudioReactivo {
  constructor(opciones) {
    this.elementoAudio = opciones.elementoAudio;
    this.canvas = opciones.canvas;
    this.ctxCanvas = this.canvas.getContext("2d");
    this.alGenerarTrama = opciones.alGenerarTrama;
    this.alActualizarMedidores = opciones.alActualizarMedidores;
    this.alTerminarCalibracion = opciones.alTerminarCalibracion;

    this.contextoAudio = null;
    this.analizador = null;
    this.fuenteElemento = null;
    this.fuenteStream = null;
    this.streamActivo = null;

    this.activo = false;
    this.modoReactivo = "apagado_cambia";
    this.paletaActiva = "neon";
    this.coloresPersonalizados = ["#ff0055", "#00e5a0", "#0077ff"];
    this.distribucionSalidas = "uniforme";

    // Parámetros DSP anti-ruido y contraste musical
    this.puertaRuido = 0.22;        // 0.00 a 0.65
    this.umbralDisparo = 0.45;      // 0.10 a 0.90
    this.gananciaEntrada = 0.9;     // 0.3 a 3.0 (0.9 evita saturar canciones modernas)
    this.filtroFrecuencia = "solo_bajos"; // Por defecto enfocado a bajos/ritmo limpio
    this.velocidadCaida = 0.80;     // 0.45 (seco) a 0.95 (suave)
    this.cooldownCambioMs = 260;
    this.brilloMinimo = 0;
    this.agcActivo = false;
    this.criterioDisparo = "golpe_beat";
    this.curvaRespuesta = "dinamica";
    this.invertirReaccion = false;
    this.flashBlancoGolpe = false;
    this.autoDjActivo = false;
    this.autoMixAudioActivo = false;
    this.autoMixAudioSeg = 20;
    this.modoDemoActivo = false;
    this.bpmDemo = 124;

    // Estado interno DSP
    this._idAnimacion = null;
    this._ultimoEnvioMs = 0;
    this._historialEnergia = new Array(28).fill(0);
    this._indiceHistorial = 0;
    this._historialLargoEnergia = new Array(90).fill(0);
    this._indiceLargo = 0;
    this._historialFlujo = new Array(24).fill(0);
    this._indiceFlujo = 0;
    this._espectroPrevio = null;
    this._centroideSuavizado = 0.35;
    this._centroidePrevio = 0.35;
    this._flujoActual = 0;
    this._bpmEstimado = 120;
    this._tiemposGolpesMs = [];
    this._ultimoEvalAutoDjMs = 0;
    this._ultimoCambioAutoMixMs = 0;
    this.autoDjPerfil = "Manual";
    this.autoDjDetalle = "";
    this._autoDjPaso = 0;
    this.autoDjRevision = 0;
    this.reglasAutoDj = null;
    this._ventanaDj = { bajos: [], medios: [], agudos: [], centroide: [], energia: [], flujo: [] };
    this._ultimoGolpeMs = 0;
    this._contadorGolpes = 0;
    this._puertaAbiertaPrevia = false;
    this._faseArcoiris = 0;
    this._envolvente = 0;
    this._pulsoGolpe = 0;
    this._puertaAbierta = false;
    this._indiceColor = 0;
    this._indiceSalidaBeat = 0;
    this._tiraAleatoriaActual = 0;
    this._estadoSwitchAplauso = false;
    this._picoAgc = 0.45;
    this._colorSuavizado = { r: 0, g: 0, b: 0, w: 0 };
    this._envPorTira = [0, 0, 0, 0, 0, 0];
    this._pulsoPorTira = [0, 0, 0, 0, 0, 0];
    this._picoRetenidoTira = [0, 0, 0, 0, 0, 0];
    this._faseTira = [0, 0.16, 0.33, 0.5, 0.66, 0.83];
    this._colorIdxPorTira = [0, 1, 2, 3, 4, 0];
    this._ultimoGolpeTiraMs = [0, 0, 0, 0, 0, 0];
    this._tiraEncendidaPrevia = [false, false, false, false, false, false];

    // Calibración 2s
    this._calibrando = false;
    this._muestrasCalibracion = [];
    this._finCalibracionMs = 0;
  }

  _obtenerPaletaActual() {
    if (this.paletaActiva === "personalizada") {
      return this.coloresPersonalizados.map(convertirHexARGBW);
    }
    return PALETAS_MUSICALES[this.paletaActiva] || PALETAS_MUSICALES.neon;
  }

  _asegurarContexto() {
    if (!this.contextoAudio) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      this.contextoAudio = new AudioCtx();
      this.analizador = this.contextoAudio.createAnalyser();
      this.analizador.fftSize = 512;
      this.analizador.smoothingTimeConstant = 0.58;
      // IMPORTANTE: this.analizador NUNCA se conecta a destination para evitar acople de micrófono.
    }
    if (this.contextoAudio.state === "suspended") {
      this.contextoAudio.resume();
    }
  }

  iniciarCalibracionRuido(duracionMs = 2000) {
    if (!this.activo) return false;
    this._calibrando = true;
    this._muestrasCalibracion = [];
    this._finCalibracionMs = performance.now() + duracionMs;
    return true;
  }

  iniciarDesdeReproductor() {
    this._detenerStreamExterno();
    this._asegurarContexto();
    if (!this.fuenteElemento) {
      this.fuenteElemento = this.contextoAudio.createMediaElementSource(this.elementoAudio);
      // Solo la pista local va a las bocinas, en paralelo al analizador
      this.fuenteElemento.connect(this.contextoAudio.destination);
      this.fuenteElemento.connect(this.analizador);
    }
    this.activo = true;
    this._iniciarBucle();
  }

  async iniciarDesdeMicrofono() {
    this.elementoAudio.pause();
    this._detenerStreamExterno();
    this._asegurarContexto();

    const flujo = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: false,
      },
      video: false,
    });

    this.streamActivo = flujo;
    this.fuenteStream = this.contextoAudio.createMediaStreamSource(flujo);
    // SOLO conectado al analizador, NUNCA a las bocinas (cero acople / cero pitido)
    this.fuenteStream.connect(this.analizador);

    this.activo = true;
    this._iniciarBucle();
  }

  async iniciarDesdeAudioSistema() {
    this.elementoAudio.pause();
    this._detenerStreamExterno();
    this._asegurarContexto();

    const flujo = await navigator.mediaDevices.getDisplayMedia({
      video: true,
      audio: {
        echoCancellation: false,
        noiseSuppression: false,
        autoGainControl: false,
      },
    });

    const pistasAudio = flujo.getAudioTracks();
    if (!pistasAudio.length) {
      flujo.getTracks().forEach((t) => t.stop());
      throw new Error(
        "No se seleccionó audio. Marca la casilla 'Compartir audio del sistema' al elegir pantalla o pestaña."
      );
    }

    flujo.getVideoTracks().forEach((t) => t.stop());

    this.streamActivo = flujo;
    this.fuenteStream = this.contextoAudio.createMediaStreamSource(flujo);
    this.fuenteStream.connect(this.analizador);

    this.activo = true;
    this._iniciarBucle();
  }

  _detenerStreamExterno() {
    if (this.fuenteStream) {
      try {
        this.fuenteStream.disconnect();
      } catch (_) {}
      this.fuenteStream = null;
    }
    if (this.streamActivo) {
      this.streamActivo.getTracks().forEach((pista) => pista.stop());
      this.streamActivo = null;
    }
  }

  iniciarDemoSintetica(bpm = 124) {
    this.elementoAudio.pause();
    this._detenerStreamExterno();
    this.bpmDemo = Math.max(60, Math.min(180, Number(bpm) || 124));
    this.modoDemoActivo = true;
    this.activo = true;
    this._iniciarBucle();
  }

  detener() {
    this.activo = false;
    this.modoDemoActivo = false;
    this._calibrando = false;
    if (this._idAnimacion) {
      cancelAnimationFrame(this._idAnimacion);
      this._idAnimacion = null;
    }
    this._detenerStreamExterno();
    this.elementoAudio.pause();
    this._limpiarCanvas();
  }

  _llenarEspectroDemo(datos, marcaTiempo) {
    const t = marcaTiempo / 1000;
    const periodo = 60 / this.bpmDemo;
    const faseBeat = (t % periodo) / periodo;
    const compas = Math.floor(t / (periodo * 4)) % 8;
    // Simula seccion calmada en compas 3 y drop explosivo en compas 4-5
    const esCalma = compas === 3;
    const esDrop = compas === 4 || compas === 5;
    const kick = Math.pow(Math.max(0, 1 - faseBeat * 4.2), 2.4) * (esCalma ? 0.25 : esDrop ? 1.0 : 0.85);
    const snareFase = ((t + periodo * 0.5) % (periodo * 2)) / (periodo * 2);
    const snare = Math.pow(Math.max(0, 1 - snareFase * 9.0), 2.0) * (esCalma ? 0.15 : 0.78);
    const hihatFase = (t % (periodo * 0.5)) / (periodo * 0.5);
    const hihat = Math.pow(Math.max(0, 1 - hihatFase * 7.0), 2.2) * (esDrop ? 0.85 : 0.45);
    const melodia = 0.28 + 0.35 * ((Math.sin(t * 2.1) + 1) / 2) + (esDrop ? 0.25 : 0);

    for (let i = 0; i < datos.length; i++) {
      let v = 0;
      if (i < 11) v = kick * (1 - i / 14);
      else if (i < 52) v = melodia * (0.65 + 0.35 * Math.sin(i * 0.35 + t * 4)) + snare * 0.55;
      else if (i < 165) v = hihat * (0.7 + 0.3 * Math.cos(i * 0.2 - t * 6)) + snare * 0.35;
      else v = hihat * 0.25;
      datos[i] = Math.max(0, Math.min(255, Math.round(v * 245)));
    }
  }

  _iniciarBucle() {
    if (this._idAnimacion) cancelAnimationFrame(this._idAnimacion);
    const tamBins = this.analizador ? this.analizador.frequencyBinCount : 256;
    const datosFrecuencia = new Uint8Array(tamBins);

    const procesarCuadro = (marcaTiempo) => {
      if (!this.activo) return;

      if (this.modoDemoActivo || !this.analizador) {
        this._llenarEspectroDemo(datosFrecuencia, marcaTiempo);
      } else {
        this.analizador.getByteFrequencyData(datosFrecuencia);
      }

      // 1. Extraer 6 bandas para ecualizador multi-tira y 3 bandas principales
      const b1 = this._promedioRango(datosFrecuencia, 1, 4) / 255;    // Sub-graves
      const b2 = this._promedioRango(datosFrecuencia, 5, 10) / 255;   // Bajos / Bombo
      const b3 = this._promedioRango(datosFrecuencia, 11, 24) / 255;  // Medios-bajos
      const b4 = this._promedioRango(datosFrecuencia, 25, 50) / 255;  // Medios / Voz
      const b5 = this._promedioRango(datosFrecuencia, 51, 95) / 255;  // Medios-agudos
      const b6 = this._promedioRango(datosFrecuencia, 96, 160) / 255; // Agudos / Platillos

      const bajosCrudo = (b1 * 0.6 + b2 * 0.4);
      const mediosCrudo = (b3 * 0.5 + b4 * 0.5);
      const agudosCrudo = (b5 * 0.5 + b6 * 0.5);

      // 2. Energía según filtro seleccionado
      let energiaBase = 0;
      if (this.filtroFrecuencia === "solo_bajos") {
        energiaBase = bajosCrudo;
      } else if (this.filtroFrecuencia === "musical") {
        energiaBase = bajosCrudo * 0.55 + mediosCrudo * 0.32 + agudosCrudo * 0.13;
      } else if (this.filtroFrecuencia === "voz_agudos") {
        energiaBase = mediosCrudo * 0.55 + agudosCrudo * 0.45;
      } else {
        energiaBase = Math.max(bajosCrudo, mediosCrudo * 0.88, agudosCrudo * 0.82);
      }

      // 3. Ganancia manual o AGC
      let factorGanancia = this.gananciaEntrada;
      if (this.agcActivo) {
        this._picoAgc = Math.max(energiaBase, this._picoAgc * 0.992, 0.15);
        factorGanancia = Math.min(2.8, (0.72 / this._picoAgc) * (this.gananciaEntrada * 0.8));
      }

      const nivelProcesado = Math.min(1, energiaBase * factorGanancia);
      const bajosEsc = Math.min(1, bajosCrudo * factorGanancia);
      const mediosEsc = Math.min(1, mediosCrudo * factorGanancia);
      const agudosEsc = Math.min(1, agudosCrudo * factorGanancia);
      const bandas6 = [b1, b2, b3, b4, b5, b6].map((v) => {
        const esc = Math.min(1, v * factorGanancia);
        if (esc < this.puertaRuido) return 0;
        const norm = (esc - this.puertaRuido) / Math.max(0.15, 1 - this.puertaRuido);
        return Math.pow(Math.min(1, norm), 1.85);
      });

      // 4. Calibración de ruido ambiente (2s)
      if (this._calibrando) {
        this._muestrasCalibracion.push(nivelProcesado);
        if (marcaTiempo >= this._finCalibracionMs) {
          this._calibrando = false;
          const maxRuido = Math.max(...this._muestrasCalibracion, 0.03);
          this.puertaRuido = Math.min(0.62, Math.max(0.06, Number((maxRuido + 0.08).toFixed(2))));
          this.umbralDisparo = Math.min(0.88, Number(Math.max(this.puertaRuido + 0.16, 0.28).toFixed(2)));
          if (this.alTerminarCalibracion) {
            this.alTerminarCalibracion(this.puertaRuido, this.umbralDisparo);
          }
        }
      }

      // 5. Puerta de Ruido con histéresis
      const umbralCierre = Math.max(0, this.puertaRuido - 0.03);
      if (nivelProcesado >= this.puertaRuido) {
        this._puertaAbierta = true;
      } else if (nivelProcesado < umbralCierre) {
        this._puertaAbierta = false;
      }

      // Energía útil con curva de contraste seleccionable
      const energiaLineal = this._puertaAbierta
        ? Math.min(1, Math.max(0, (nivelProcesado - this.puertaRuido) / Math.max(0.15, 1 - this.puertaRuido)))
        : 0;
      let energiaContraste = Math.pow(energiaLineal, 2.0);
      if (this.curvaRespuesta === "lineal") energiaContraste = energiaLineal;
      else if (this.curvaRespuesta === "agresiva") energiaContraste = Math.pow(energiaLineal, 3.0);
      else if (this.curvaRespuesta === "logaritmica") energiaContraste = Math.sqrt(energiaLineal);

      // Nuevas métricas espectrales: flujo (ataque/onset) y centroide (timbre/brillo)
      let flujoCrudo = 0;
      if (this._espectroPrevio && this._espectroPrevio.length === datosFrecuencia.length) {
        let sumaPos = 0;
        for (let i = 1; i < 160; i++) {
          const d = (datosFrecuencia[i] - this._espectroPrevio[i]) / 255;
          if (d > 0) sumaPos += d;
        }
        flujoCrudo = (sumaPos / 160) * 8.5 * factorGanancia;
      }
      if (!this._espectroPrevio || this._espectroPrevio.length !== datosFrecuencia.length) {
        this._espectroPrevio = new Uint8Array(datosFrecuencia.length);
      }
      this._espectroPrevio.set(datosFrecuencia);
      const flujo = Math.max(0, Math.min(1, flujoCrudo));
      this._flujoActual = flujo;

      let sumaPond = 0;
      let sumaMag = 0;
      for (let i = 1; i < 160; i++) {
        const mag = datosFrecuencia[i] / 255;
        sumaPond += i * mag;
        sumaMag += mag;
      }
      const centroideCrudo = sumaMag > 0.01 ? Math.min(1, Math.log10(1 + (sumaPond / sumaMag)) / 2.15) : this._centroideSuavizado;
      this._centroidePrevio = this._centroideSuavizado;
      this._centroideSuavizado = this._centroideSuavizado * 0.72 + centroideCrudo * 0.28;
      const saltoCentroide = Math.abs(this._centroideSuavizado - this._centroidePrevio);

      const presenciaVocal = Math.min(1, b4 * factorGanancia);
      const brilloAgudo = Math.min(1, (b5 * 0.45 + b6 * 0.55) * factorGanancia);

      const promedioLargo =
        this._historialLargoEnergia.reduce((a, b) => a + b, 0) / this._historialLargoEnergia.length;
      this._historialLargoEnergia[this._indiceLargo] = nivelProcesado;
      this._indiceLargo = (this._indiceLargo + 1) % this._historialLargoEnergia.length;
      const esDrop = Boolean(
        this._puertaAbierta &&
          nivelProcesado > Math.max(0.45, promedioLargo * 1.55) &&
          flujo > 0.35
      );

      const promedioFlujo =
        this._historialFlujo.reduce((a, b) => a + b, 0) / this._historialFlujo.length;
      this._historialFlujo[this._indiceFlujo] = flujo;
      this._indiceFlujo = (this._indiceFlujo + 1) % this._historialFlujo.length;

      // 6. Detector de Golpe / Transiente y criterios espectrales configurables
      const promedioReciente =
        this._historialEnergia.reduce((a, b) => a + b, 0) / this._historialEnergia.length;
      this._historialEnergia[this._indiceHistorial] = nivelProcesado;
      this._indiceHistorial = (this._indiceHistorial + 1) % this._historialEnergia.length;

      let esGolpe = false;
      let dispararCambioColor = false;
      const pasoCooldown = marcaTiempo - this._ultimoGolpeMs >= this.cooldownCambioMs;
      const superaUmbral = nivelProcesado >= this.umbralDisparo;
      const saltoReal = nivelProcesado > promedioReciente * 1.12 || nivelProcesado > this.umbralDisparo + 0.18;

      if (this.criterioDisparo === "silencio_a_sonido") {
        if (this._puertaAbierta && !this._puertaAbiertaPrevia && pasoCooldown) {
          esGolpe = true;
          dispararCambioColor = true;
        }
      } else if (this.criterioDisparo === "flujo_espectral") {
        if (this._puertaAbierta && flujo > Math.max(0.24, promedioFlujo * 1.45) && pasoCooldown) {
          esGolpe = true;
          dispararCambioColor = true;
        }
      } else if (this.criterioDisparo === "cambio_brillo") {
        if (this._puertaAbierta && saltoCentroide > 0.055 && pasoCooldown) {
          esGolpe = true;
          dispararCambioColor = true;
        }
      } else if (this.criterioDisparo === "pico_vocal") {
        if (this._puertaAbierta && presenciaVocal >= Math.max(0.30, this.umbralDisparo * 0.9) && pasoCooldown) {
          esGolpe = true;
          dispararCambioColor = true;
        }
      } else if (this.criterioDisparo === "pico_agudos") {
        if (this._puertaAbierta && brilloAgudo >= Math.max(0.26, this.umbralDisparo * 0.85) && pasoCooldown) {
          esGolpe = true;
          dispararCambioColor = true;
        }
      } else if (this.criterioDisparo === "drop_musical") {
        if (esDrop && pasoCooldown) {
          esGolpe = true;
          dispararCambioColor = true;
        } else if (this._puertaAbierta && superaUmbral && saltoReal && pasoCooldown) {
          esGolpe = true;
          dispararCambioColor = false;
        }
      } else if (this._puertaAbierta && superaUmbral && saltoReal && pasoCooldown) {
        esGolpe = true;
        this._contadorGolpes += 1;
        if (this.criterioDisparo === "cada_2_golpes") {
          dispararCambioColor = this._contadorGolpes % 2 === 0;
        } else if (this.criterioDisparo === "cada_4_golpes") {
          dispararCambioColor = this._contadorGolpes % 4 === 0;
        } else if (this.criterioDisparo === "cambio_energia") {
          dispararCambioColor = nivelProcesado > Math.max(promedioReciente * 1.35, this.umbralDisparo + 0.15);
        } else {
          dispararCambioColor = true;
        }
      }

      this._puertaAbiertaPrevia = this._puertaAbierta;

      if (esGolpe) {
        if (this._ultimoGolpeMs > 0) {
          const deltaBeat = marcaTiempo - this._ultimoGolpeMs;
          if (deltaBeat >= 260 && deltaBeat <= 1250) {
            this._tiemposGolpesMs.push(deltaBeat);
            if (this._tiemposGolpesMs.length > 8) this._tiemposGolpesMs.shift();
            if (this._tiemposGolpesMs.length >= 3) {
              const ord = [...this._tiemposGolpesMs].sort((a, b) => a - b);
              const med = ord[Math.floor(ord.length / 2)];
              const bpmNuevo = Math.max(55, Math.min(195, 60000 / med));
              this._bpmEstimado = this._bpmEstimado * 0.7 + bpmNuevo * 0.3;
            }
          }
        }
        this._ultimoGolpeMs = marcaTiempo;
        this._pulsoGolpe = 1.0;
        if (dispararCambioColor) {
          const paleta = this._obtenerPaletaActual();
          this._indiceColor = (this._indiceColor + 1) % paleta.length;
          this._indiceSalidaBeat += 1;
          this._tiraAleatoriaActual = Math.floor(Math.random() * 6);
          this._estadoSwitchAplauso = !this._estadoSwitchAplauso;
        }
      } else {
        this._pulsoGolpe = Math.max(0, this._pulsoGolpe * this.velocidadCaida);
        if (this._pulsoGolpe < 0.02) this._pulsoGolpe = 0;
      }

      if (this.autoDjActivo) {
        this._evaluarAutoDj(marcaTiempo, bajosEsc, mediosEsc, agudosEsc, this._centroideSuavizado, nivelProcesado, flujo, esDrop);
      } else if (this.autoMixAudioActivo && marcaTiempo - this._ultimoCambioAutoMixMs >= this.autoMixAudioSeg * 1000) {
        this._ultimoCambioAutoMixMs = marcaTiempo;
        const modosMix = [
          "apagado_cambia", "espectro", "club", "pulso_doble", "sidechain_inverso",
          "fuego_musical", "arcoiris_ritmo", "aurora_musical", "psicodelico",
          "timbre_color", "ataque_espectral", "onda_chill",
        ];
        const iAct = modosMix.indexOf(this.modoReactivo);
        this.modoReactivo = modosMix[(iAct + 1) % modosMix.length];
      }

      // 7. Envolvente dinámica (ataque rápido, caída limpia según slider)
      const objetivoEnv = esGolpe ? 1.0 : energiaContraste;
      if (objetivoEnv > this._envolvente) {
        this._envolvente = this._envolvente * 0.2 + objetivoEnv * 0.8;
      } else {
        this._envolvente = this._envolvente * this.velocidadCaida;
        if (this._envolvente < 0.015) this._envolvente = 0;
      }

      // 8. Dibujar espectro + líneas de Puerta y Golpe
      this._dibujarEspectro(datosFrecuencia, nivelProcesado, esGolpe);

      // 9. Actualizar medidores de UI
      if (this.alActualizarMedidores) {
        this.alActualizarMedidores(
          this._puertaAbierta ? bajosEsc : 0,
          this._puertaAbierta ? mediosEsc : 0,
          this._puertaAbierta ? agudosEsc : 0,
          esGolpe,
          this._puertaAbierta,
          nivelProcesado,
          {
            flujo: this._puertaAbierta ? flujo : 0,
            centroide: this._centroideSuavizado,
            bpmEstimado: Math.round(this._bpmEstimado),
            esDrop,
            autoDjActivo: this.autoDjActivo,
            autoDjPerfil: this.autoDjPerfil,
            autoDjDetalle: this.autoDjDetalle,
            autoDjRevision: this.autoDjRevision,
            autoDjEstado: this.autoDjActivo
              ? {
                  modo_reactivo: this.modoReactivo,
                  paleta_activa: this.paletaActiva,
                  filtro_frecuencia: this.filtroFrecuencia,
                  criterio_disparo: this.criterioDisparo,
                  curva_respuesta: this.curvaRespuesta,
                  distribucion_salidas: this.distribucionSalidas,
                  velocidad_caida: Number(this.velocidadCaida.toFixed(2)),
                  cooldown_cambio_ms: Math.round(this.cooldownCambioMs),
                  brillo_minimo: Math.round(this.brilloMinimo),
                  agc_activo: this.agcActivo,
                  invertir_reaccion: this.invertirReaccion,
                  flash_blanco_golpe: this.flashBlancoGolpe,
                  reglas_salidas: this.reglasAutoDj,
                }
              : null,
            modoActual: this.modoReactivo,
            paletaActual: this.paletaActiva,
          }
        );
      }

      // 10. Emitir trama DMX a ~38 FPS
      if (marcaTiempo - this._ultimoEnvioMs >= 26) {
        this._ultimoEnvioMs = marcaTiempo;
        const color = this._calcularColorModo(
          bajosEsc,
          mediosEsc,
          agudosEsc,
          energiaContraste,
          esGolpe,
          marcaTiempo
        );
        if (this.alGenerarTrama) {
          const bandasPorNombre = {
            sub_bajos: Math.min(1, b1 * factorGanancia),
            bajos: bajosEsc,
            medios_bajos: Math.min(1, b3 * factorGanancia),
            medios: mediosEsc,
            agudos: agudosEsc,
            todo: nivelProcesado,
            flujo,
            centroide: this._centroideSuavizado,
          };
          this.alGenerarTrama({
            color,
            envolvente: this._envolvente,
            pulsoGolpe: this._pulsoGolpe,
            bajos: this._puertaAbierta ? bajosEsc : 0,
            medios: this._puertaAbierta ? mediosEsc : 0,
            agudos: this._puertaAbierta ? agudosEsc : 0,
            bandas6,
            bandasPorNombre,
            marcaTiempo,
            esBeat: esGolpe,
            puertaAbierta: this._puertaAbierta,
            indiceSalidaBeat: this._indiceSalidaBeat,
            tiraAleatoria: this._tiraAleatoriaActual,
            distribucion: this.distribucionSalidas,
            paleta: this._obtenerPaletaActual(),
            reglasAutoDj: this.autoDjActivo ? this.reglasAutoDj : null,
          });
        }
      }

      this._idAnimacion = requestAnimationFrame(procesarCuadro);
    };

    this._idAnimacion = requestAnimationFrame(procesarCuadro);
  }

  _limpiarCanvas() {
    this.ctxCanvas.fillStyle = "#0a0c13";
    this.ctxCanvas.fillRect(0, 0, this.canvas.width, this.canvas.height);
  }

  _construirReglasAutoDj(perfil) {
    const coloresEq = ["#ff0044", "#ff6a00", "#ffdd00", "#00e676", "#00ccff", "#7b2cff"];
    const r = (i, grupo, banda, modo_color, reaccion, color = null, blanco = 0, min_brillo = 0, max_brillo = 100) => ({
      salida: i + 1,
      activa: true,
      grupo,
      color: color || coloresEq[i],
      blanco,
      modo_color,
      banda,
      reaccion,
      min_brillo,
      max_brillo,
      ganancia: 1.0,
    });

    if (perfil === "Climax / Drop") {
      return [
        r(0, "A", "sub_bajos", "aleatorio_al_encender", "pulso_golpe", "#ff0055", 40),
        r(1, "A", "bajos", "aleatorio_al_encender", "doble_destello", "#ff2288", 60),
        r(2, "B", "medios", "cambia_golpe", "flujo_ataque", "#00ff88", 0),
        r(3, "B", "medios", "cambia_golpe", "doble_destello", "#00ccff", 0),
        r(4, "C", "agudos", "aleatorio_al_encender", "estrobo_golpe", "#ffffff", 220),
        r(5, "C", "agudos", "aleatorio_al_encender", "estrobo_golpe", "#ffffff", 220),
      ];
    }
    if (perfil === "Electronica / Club") {
      return [
        r(0, "A", "bajos", "cambia_al_encender", "pulso_golpe", "#ff0055"),
        r(1, "A", "bajos", "cambia_al_encender", "pulso_golpe", "#ff00aa"),
        r(2, "B", "bajos", "timbre_brillo", "invertido", "#2244ff", 0, 12, 92),
        r(3, "B", "bajos", "timbre_brillo", "invertido", "#00ccff", 0, 12, 92),
        r(4, "C", "agudos", "cambia_golpe", "flujo_ataque", "#ffffff", 180),
        r(5, "C", "agudos", "cambia_golpe", "estrobo_golpe", "#ffffff", 200),
      ];
    }
    if (perfil === "Urbano / Bass") {
      return [
        r(0, "A", "sub_bajos", "cambia_al_encender", "pico_retenido", "#ff1100"),
        r(1, "A", "bajos", "cambia_al_encender", "pulso_golpe", "#ff5500"),
        r(2, "A", "bajos", "calido_frio", "pico_retenido", "#ff9900"),
        r(3, "B", "medios_bajos", "cambia_al_encender", "apagado_enciende", "#ff0066"),
        r(4, "C", "medios", "cambia_golpe", "flujo_ataque", "#cc00ff"),
        r(5, "C", "agudos", "aleatorio_al_encender", "doble_destello", "#00d4ff"),
      ];
    }
    if (perfil === "Vocal / Brillante") {
      const bandas = ["bajos", "medios_bajos", "medios", "medios", "agudos", "agudos"];
      return bandas.map((b, i) =>
        r(
          i,
          i < 2 ? "A" : i < 4 ? "B" : "C",
          b,
          i % 2 === 0 ? "timbre_brillo" : "arcoiris_banda",
          i < 2 ? "respiracion_banda" : "apagado_enciende",
          coloresEq[i],
          0,
          8,
          95
        )
      );
    }
    if (perfil === "Chill / Acustica") {
      return [
        r(0, "A", "todo", "calido_frio", "respiracion_banda", "#0088ff", 40, 18, 70),
        r(1, "A", "todo", "calido_frio", "respiracion_banda", "#00ccaa", 40, 18, 70),
        r(2, "B", "bajos", "timbre_brillo", "respiracion_banda", "#2266ff", 0, 12, 80),
        r(3, "B", "medios", "timbre_brillo", "respiracion_banda", "#00e5ff", 0, 12, 80),
        r(4, "C", "medios", "arcoiris_banda", "pico_retenido", "#7b2cff", 0, 10, 75),
        r(5, "C", "agudos", "calido_frio", "pico_retenido", "#ff88cc", 20, 10, 75),
      ];
    }
    const bandas = ["sub_bajos", "bajos", "medios_bajos", "medios", "agudos", "agudos"];
    return bandas.map((b, i) =>
      r(
        i,
        i < 2 ? "A" : i < 4 ? "B" : "C",
        b,
        i < 4 ? "cambia_al_encender" : "timbre_brillo",
        i < 2 ? "pulso_golpe" : i < 4 ? "apagado_enciende" : "flujo_ataque",
        coloresEq[i]
      )
    );
  }

  _evaluarAutoDj(ahoraMs, bajos, medios, agudos, centroide, nivel, flujo, esDrop) {
    const v = this._ventanaDj;
    v.bajos.push(bajos); v.medios.push(medios); v.agudos.push(agudos);
    v.centroide.push(centroide); v.energia.push(nivel); v.flujo.push(flujo);
    if (v.energia.length > 140) {
      v.bajos.shift(); v.medios.shift(); v.agudos.shift();
      v.centroide.shift(); v.energia.shift(); v.flujo.shift();
    }
    if (!esDrop && ahoraMs - this._ultimoEvalAutoDjMs < 3500) return;
    if (v.energia.length < 20) return;

    this._ultimoEvalAutoDjMs = ahoraMs;
    this._autoDjPaso += 1;
    const paso = this._autoDjPaso;
    const prom = (arr) => arr.reduce((a, b) => a + b, 0) / arr.length;
    const mEn = prom(v.energia);
    const mB = prom(v.bajos);
    const mM = prom(v.medios);
    const mA = prom(v.agudos);
    const mC = prom(v.centroide);
    const mF = prom(v.flujo);
    const bpm = this._bpmEstimado;

    this.agcActivo = true;
    this.invertirReaccion = false;
    let perfil = "Pop / Rock / Melodico";

    if (esDrop || (mEn > 0.60 && mF > 0.28)) {
      perfil = "Climax / Drop";
      this.modoReactivo = esDrop ? ["pulso_doble", "club", "estrobo_beat"][paso % 3] : ["club", "pulso_doble"][paso % 2];
      this.paletaActiva = ["rave", "neon"][paso % 2];
      this.filtroFrecuencia = "todas";
      this.criterioDisparo = paso % 3 === 0 ? "drop_musical" : "golpe_beat";
      this.curvaRespuesta = "agresiva";
      this.distribucionSalidas = ["personalizado_por_tira", "pares_impares", "aleatorio_tira"][paso % 3];
      this.flashBlancoGolpe = true;
      this.velocidadCaida = 0.72;
      this.cooldownCambioMs = 180;
      this.brilloMinimo = 0;
    } else if (bpm >= 116 && mB >= 0.34) {
      perfil = "Electronica / Club";
      this.modoReactivo = ["sidechain_inverso", "apagado_cambia", "psicodelico"][paso % 3];
      this.paletaActiva = mC > 0.45 ? "neon" : "vaporwave";
      this.filtroFrecuencia = "solo_bajos";
      this.criterioDisparo = paso % 2 === 0 ? "cada_2_golpes" : "golpe_beat";
      this.curvaRespuesta = "dinamica";
      this.distribucionSalidas = ["personalizado_por_tira", "ping_pong", "pares_impares"][paso % 3];
      this.flashBlancoGolpe = true;
      this.velocidadCaida = 0.78;
      this.cooldownCambioMs = 220;
      this.brilloMinimo = 0;
    } else if (mB > mM * 1.12 && mEn >= 0.32) {
      perfil = "Urbano / Bass";
      this.modoReactivo = ["solo_bombo", "fuego_musical", "apagado_cambia"][paso % 3];
      this.paletaActiva = paso % 2 === 0 ? "fuego" : "neon";
      this.filtroFrecuencia = "solo_bajos";
      this.criterioDisparo = paso % 2 === 0 ? "golpe_beat" : "cambio_energia";
      this.curvaRespuesta = "agresiva";
      this.distribucionSalidas = paso % 3 !== 2 ? "personalizado_por_tira" : "vu_6_tiras";
      this.flashBlancoGolpe = false;
      this.velocidadCaida = 0.75;
      this.cooldownCambioMs = 240;
      this.brilloMinimo = 0;
    } else if (mM + mA > mB * 1.55 && mEn >= 0.30) {
      perfil = "Vocal / Brillante";
      this.modoReactivo = ["timbre_color", "dual_bajo_agudo", "arcoiris_ritmo"][paso % 3];
      this.paletaActiva = mC > 0.50 ? "tropical" : "arcoiris";
      this.filtroFrecuencia = "voz_agudos";
      this.criterioDisparo = mM >= mA ? "pico_vocal" : "pico_agudos";
      this.curvaRespuesta = "dinamica";
      this.distribucionSalidas = paso % 2 === 0 ? "personalizado_por_tira" : "bandas_6";
      this.flashBlancoGolpe = false;
      this.velocidadCaida = 0.84;
      this.cooldownCambioMs = 280;
      this.brilloMinimo = 10;
    } else if (mEn < 0.32 || bpm < 92) {
      perfil = "Chill / Acustica";
      this.modoReactivo = ["aurora_musical", "onda_chill", "vela_ambiente"][paso % 3];
      this.paletaActiva = mC > 0.45 ? "oceano" : "vaporwave";
      this.filtroFrecuencia = "musical";
      this.criterioDisparo = paso % 2 === 0 ? "cambio_brillo" : "silencio_a_sonido";
      this.curvaRespuesta = "logaritmica";
      this.distribucionSalidas = paso % 2 === 0 ? "personalizado_por_tira" : "uniforme";
      this.flashBlancoGolpe = false;
      this.velocidadCaida = 0.90;
      this.cooldownCambioMs = 420;
      this.brilloMinimo = 20;
    } else {
      perfil = "Pop / Rock / Melodico";
      this.modoReactivo = ["ataque_espectral", "espectro", "fijo_cambia_golpe"][paso % 3];
      this.paletaActiva = paso % 2 === 0 ? "arcoiris" : "tropical";
      this.filtroFrecuencia = "musical";
      this.criterioDisparo = mF > 0.20 ? "flujo_espectral" : "cada_4_golpes";
      this.curvaRespuesta = "dinamica";
      this.distribucionSalidas = ["personalizado_por_tira", "intercalado_1a1", "bandas_6"][paso % 3];
      this.flashBlancoGolpe = false;
      this.velocidadCaida = 0.81;
      this.cooldownCambioMs = 250;
      this.brilloMinimo = 5;
    }

    this.autoDjPerfil = perfil;
    this.reglasAutoDj = this._construirReglasAutoDj(perfil);
    this.autoDjRevision += 1;
    this.autoDjDetalle = `${this.modoReactivo} | ${this.filtroFrecuencia} | ${this.criterioDisparo} | ${this.distribucionSalidas} | ${Math.round(bpm)} BPM`;
  }

  calcularMapaPorReglas(reglas, trama) {
    const mapa = {};
    const paleta = trama.paleta || this._obtenerPaletaActual();
    const ahora = trama.marcaTiempo || performance.now();
    const bandas = trama.bandasPorNombre || {};

    for (let idx = 0; idx < 6; idx++) {
      const numS = idx + 1;
      const regla = reglas[idx] || {};
      if (regla.activa === false) {
        mapa[numS] = [0, 0, 0, 0];
        continue;
      }

      const gan = Number(regla.ganancia || 1.0);
      const valCrudo = Math.min(1, (bandas[regla.banda || "bajos"] || 0) * gan);
      const abierta = valCrudo >= this.puertaRuido;
      const enTira = abierta
        ? Math.pow(Math.max(0, (valCrudo - this.puertaRuido) / Math.max(0.15, 1 - this.puertaRuido)), 1.9)
        : 0;

      if (abierta && valCrudo >= this.umbralDisparo && ahora - this._ultimoGolpeTiraMs[idx] >= this.cooldownCambioMs) {
        this._ultimoGolpeTiraMs[idx] = ahora;
        this._pulsoPorTira[idx] = 1.0;
        this._colorIdxPorTira[idx] = (this._colorIdxPorTira[idx] + 1) % paleta.length;
      } else {
        this._pulsoPorTira[idx] = Math.max(0, this._pulsoPorTira[idx] * this.velocidadCaida);
        if (this._pulsoPorTira[idx] < 0.02) this._pulsoPorTira[idx] = 0;
      }

      if (enTira > this._envPorTira[idx]) {
        this._envPorTira[idx] = this._envPorTira[idx] * 0.25 + enTira * 0.75;
      } else {
        this._envPorTira[idx] = this._envPorTira[idx] * this.velocidadCaida;
        if (this._envPorTira[idx] < 0.015) this._envPorTira[idx] = 0;
      }

      if (enTira > this._picoRetenidoTira[idx]) {
        this._picoRetenidoTira[idx] = enTira;
      } else {
        this._picoRetenidoTira[idx] = Math.max(0, this._picoRetenidoTira[idx] * 0.94 - 0.004);
      }

      const reaccion = regla.reaccion || "apagado_enciende";
      let intens = 0;
      if (reaccion === "fijo_brillo") intens = 1.0;
      else if (reaccion === "pulso_golpe") intens = this._pulsoPorTira[idx];
      else if (reaccion === "invertido") intens = Math.max(0, 1 - Math.max(this._pulsoPorTira[idx], this._envPorTira[idx]));
      else if (reaccion === "estrobo_golpe") intens = this._pulsoPorTira[idx] > 0.55 ? 1.0 : 0.0;
      else if (reaccion === "pico_retenido") intens = this._picoRetenidoTira[idx];
      else if (reaccion === "respiracion_banda") {
        const ondaR = 0.25 + 0.75 * ((Math.sin(ahora * 0.003 + idx * 0.9) + 1) / 2);
        intens = Math.min(1, ondaR * (0.35 + this._envPorTira[idx] * 0.9));
      } else if (reaccion === "doble_destello") {
        const dtT = ahora - this._ultimoGolpeTiraMs[idx];
        intens = (dtT < 65 || (dtT >= 115 && dtT < 180)) ? 1.0 : 0.0;
      } else if (reaccion === "flujo_ataque") {
        intens = Math.min(1, (bandas.flujo || 0) * 1.35 * gan);
      } else intens = Math.max(this._pulsoPorTira[idx] * 0.9, this._envPorTira[idx]);

      const minB = Number(regla.min_brillo || 0) / 100;
      const maxB = Number(regla.max_brillo ?? 100) / 100;
      let escala = minB + intens * Math.max(0, maxB - minB);
      if (escala < 0.015) escala = 0;

      // Detectar transicion APAGADO -> ENCENDIDO para asignar nuevo color en cada encendido
      const encendidaAhora = escala > 0.03;
      if (encendidaAhora && !this._tiraEncendidaPrevia[idx]) {
        if (regla.modo_color === "cambia_al_encender") {
          this._colorIdxPorTira[idx] = (this._colorIdxPorTira[idx] + 1) % paleta.length;
        } else if (regla.modo_color === "aleatorio_al_encender" && paleta.length > 1) {
          const actualC = this._colorIdxPorTira[idx] % paleta.length;
          const opciones = paleta.map((_, i) => i).filter((i) => i !== actualC);
          this._colorIdxPorTira[idx] = opciones[Math.floor(Math.random() * opciones.length)];
        }
      }
      this._tiraEncendidaPrevia[idx] = encendidaAhora;

      let cr, cg, cb, cw;
      if (["cambia_golpe", "cambia_al_encender", "aleatorio_al_encender"].includes(regla.modo_color)) {
        [cr, cg, cb, cw] = paleta[this._colorIdxPorTira[idx] % paleta.length];
      } else if (regla.modo_color === "espectro") {
        ({ r: cr, g: cg, b: cb, w: cw } = trama.color);
        escala = maxB;
      } else if (regla.modo_color === "timbre_brillo") {
        [cr, cg, cb] = hsvARgb((bandas.centroide || 0.4) + idx * 0.08, 1, 1);
        cw = 0;
      } else if (regla.modo_color === "arcoiris_banda") {
        this._faseTira[idx] = (this._faseTira[idx] + 0.003 + enTira * 0.03) % 1;
        [cr, cg, cb] = hsvARgb(this._faseTira[idx], 1, 1);
        cw = 0;
      } else if (regla.modo_color === "calido_frio") {
        cr = 255 * enTira;
        cg = 120 * enTira + 80 * (1 - enTira);
        cb = 255 * (1 - enTira);
        cw = 90 * enTira;
      } else {
        [cr, cg, cb] = convertirHexARGBW(regla.color || "#ff0033");
        cw = Number(regla.blanco || 0);
      }

      mapa[numS] = [
        Math.round(cr * escala),
        Math.round(cg * escala),
        Math.round(cb * escala),
        Math.round(cw * escala),
      ];
    }
    return mapa;
  }

  _promedioRango(arreglo, inicio, fin) {
    let suma = 0;
    const limite = Math.min(fin, arreglo.length - 1);
    for (let i = inicio; i <= limite; i++) suma += arreglo[i];
    return suma / Math.max(1, limite - inicio + 1);
  }

  _calcularColorModo(bajos, medios, agudos, energiaContraste, esGolpe, marcaTiempo) {
    const paleta = this._obtenerPaletaActual();
    const colorActual = paleta[this._indiceColor % paleta.length];
    const colorAlt = paleta[(this._indiceColor + 1) % paleta.length];
    const env = this._envolvente;
    const pulso = this._pulsoGolpe;

    let r = 0,
      g = 0,
      b = 0,
      w = 0;

    if (this.modoReactivo === "apagado_enciende") {
      // Apagado en silencio -> enciende limpio solo al sonar (usando pulso/contraste)
      const baseColor = paleta[0];
      const nivel = Math.max(pulso, env * 0.85);
      r = baseColor[0] * nivel;
      g = baseColor[1] * nivel;
      b = baseColor[2] * nivel;
      w = baseColor[3] * nivel;
    } else if (this.modoReactivo === "apagado_cambia") {
      // Apagado en silencio -> cada golpe enciende fuerte en color NUEVO y se apaga al decaer
      const nivel = Math.max(pulso, env * 0.7);
      r = colorActual[0] * nivel;
      g = colorActual[1] * nivel;
      b = colorActual[2] * nivel;
      w = colorActual[3] * nivel;
    } else if (this.modoReactivo === "fijo_cambia_golpe") {
      // Siempre encendido sólido, cambia de color SOLO en cada golpe claro
      const boost = 0.65 + pulso * 0.35;
      r = colorActual[0] * boost;
      g = colorActual[1] * boost;
      b = colorActual[2] * boost;
      w = colorActual[3] * boost;
    } else if (this.modoReactivo === "solo_bombo") {
      // Solo reacciona a golpes de bombo (pulso puro: apaga entre bombos)
      r = colorActual[0] * pulso;
      g = colorActual[1] * pulso;
      b = colorActual[2] * pulso;
      w = esGolpe ? 120 : 0;
    } else if (this.modoReactivo === "espectro") {
      // Espectro con saturación dominante (evita que R+G+B al mismo tiempo se vea blanco lavado)
      if (this._puertaAbierta) {
        const rb = Math.pow(bajos, 2.2);
        const mg = Math.pow(medios, 2.2);
        const ab = Math.pow(agudos, 2.2);
        const maxBanda = Math.max(rb, mg, ab, 0.01);
        // Atenúa las bandas secundarias para mantener colores vivos y diferenciables
        r = (rb / maxBanda > 0.6 ? rb : rb * 0.25) * 255;
        g = (mg / maxBanda > 0.6 ? mg : mg * 0.25) * 255;
        b = (ab / maxBanda > 0.6 ? ab : ab * 0.25) * 255;
        w = esGolpe ? 140 : 0;
      }
    } else if (this.modoReactivo === "club") {
      const intensidad = 0.1 + Math.max(pulso, env) * 0.9;
      r = colorActual[0] * intensidad;
      g = colorActual[1] * intensidad;
      b = colorActual[2] * intensidad;
      w = esGolpe ? 200 : 0;
    } else if (this.modoReactivo === "estrobo_beat") {
      if (pulso > 0.55) {
        r = 255;
        g = 255;
        b = 255;
        w = 255;
      }
    } else if (this.modoReactivo === "semaforo_volumen") {
      if (env > 0.02) {
        if (env < 0.4) {
          r = 0;
          g = env * 2.5 * 255;
          b = (1 - env) * 160;
        } else if (env < 0.75) {
          r = 255 * env;
          g = 190 * env;
          b = 0;
        } else {
          r = 255;
          g = 20;
          b = 10;
          w = Math.round((env - 0.72) * 3.5 * 255);
        }
      }
    } else if (this.modoReactivo === "energia") {
      r = env * 255;
      g = env * 120;
      b = env * 15;
      w = Math.pow(env, 1.8) * 255;
    } else if (this.modoReactivo === "dual_bajo_agudo") {
      if (this._puertaAbierta) {
        const kb = Math.pow(bajos, 2.0);
        const ka = Math.pow(agudos, 2.0);
        r = colorActual[0] * kb + colorAlt[0] * ka;
        g = colorActual[1] * kb + colorAlt[1] * ka;
        b = colorActual[2] * kb + colorAlt[2] * ka;
      }
    } else if (this.modoReactivo === "aplauso_switch") {
      if (this._estadoSwitchAplauso) {
        r = colorActual[0];
        g = colorActual[1];
        b = colorActual[2];
        w = colorActual[3];
      }
    } else if (this.modoReactivo === "onda_chill") {
      const pulsoSuave = 0.2 + env * 0.8;
      const mezcla = (Math.sin(marcaTiempo * 0.0012) + 1) / 2;
      r = (colorActual[0] * mezcla + colorAlt[0] * (1 - mezcla)) * pulsoSuave;
      g = (colorActual[1] * mezcla + colorAlt[1] * (1 - mezcla)) * pulsoSuave;
      b = (colorActual[2] * mezcla + colorAlt[2] * (1 - mezcla)) * pulsoSuave;
    } else if (this.modoReactivo === "fuego_musical") {
      const llama = Math.min(1, 0.15 + env * 0.85 + (esGolpe ? 0.25 : 0));
      const titileo = 0.82 + 0.18 * Math.sin(marcaTiempo * 0.021);
      r = 255 * llama * titileo;
      g = (45 + 105 * Math.pow(llama, 1.5)) * titileo;
      b = 10 * llama;
      w = esGolpe ? 180 * pulso : 25 * llama;
    } else if (this.modoReactivo === "arcoiris_ritmo") {
      this._faseArcoiris = (this._faseArcoiris + 0.004 + env * 0.032 + (esGolpe ? 0.14 : 0)) % 1;
      const br = Math.max(0.12, Math.max(env, pulso));
      const h = this._faseArcoiris * 6;
      const x = br * (1 - Math.abs((h % 2) - 1));
      let rf = 0, gf = 0, bf = 0;
      if (h < 1) [rf, gf, bf] = [br, x, 0];
      else if (h < 2) [rf, gf, bf] = [x, br, 0];
      else if (h < 3) [rf, gf, bf] = [0, br, x];
      else if (h < 4) [rf, gf, bf] = [0, x, br];
      else if (h < 5) [rf, gf, bf] = [x, 0, br];
      else [rf, gf, bf] = [br, 0, x];
      r = rf * 255; g = gf * 255; b = bf * 255;
    } else if (this.modoReactivo === "aurora_musical") {
      const o1 = (Math.sin(marcaTiempo * 0.0018 + medios * 2.0) + 1) / 2;
      const br = 0.12 + Math.max(env, agudos * 0.8) * 0.88;
      r = 120 * (1 - o1) * br;
      g = (80 + 175 * o1) * br;
      b = (110 + 145 * (1 - o1)) * br;
    } else if (this.modoReactivo === "tormenta_musical") {
      if (pulso > 0.35) {
        r = 220 * pulso; g = 235 * pulso; b = 255 * pulso; w = 255 * pulso;
      } else {
        r = 4; g = 12; b = 38 + env * 35; w = 0;
      }
    } else if (this.modoReactivo === "sidechain_inverso") {
      const inv = Math.max(0.05, 1 - Math.max(pulso, env * 0.9));
      r = colorActual[0] * inv; g = colorActual[1] * inv; b = colorActual[2] * inv; w = colorActual[3] * inv;
    } else if (this.modoReactivo === "pulso_doble") {
      const delta = marcaTiempo - this._ultimoGolpeMs;
      if (delta < 75 || (delta >= 120 && delta < 195)) {
        r = colorActual[0]; g = colorActual[1]; b = colorActual[2]; w = 140;
      }
    } else if (this.modoReactivo === "psicodelico") {
      const f1 = (Math.sin(marcaTiempo * 0.008 + bajos * 4.0) + 1) / 2;
      const f2 = (Math.cos(marcaTiempo * 0.011 + agudos * 4.0) + 1) / 2;
      const br = Math.max(0.1, env);
      r = (colorActual[0] * f1 + colorAlt[0] * (1 - f1)) * br;
      g = (colorActual[1] * f2 + colorAlt[1] * (1 - f2)) * br;
      b = (colorActual[2] * (1 - f1) + colorAlt[2] * f2) * br;
    } else if (this.modoReactivo === "vela_ambiente") {
      const baseV = 0.25 + env * 0.75;
      const ondaV = 0.88 + 0.12 * Math.sin(marcaTiempo * 0.013) * Math.cos(marcaTiempo * 0.007);
      r = 255 * baseV * ondaV; g = 115 * baseV * ondaV; b = 12 * baseV; w = 110 * baseV * ondaV;
    } else if (this.modoReactivo === "timbre_color") {
      const br = Math.max(0.08, Math.min(1, Math.max(env, this._flujoActual * 0.9)));
      [r, g, b] = hsvARgb(this._centroideSuavizado * 0.85, 0.95, br);
      w = this._centroideSuavizado > 0.72 ? 140 * this._flujoActual : 0;
    } else if (this.modoReactivo === "ataque_espectral") {
      const imp = Math.min(1, Math.max(this._flujoActual * 1.35, pulso * 0.9));
      r = colorActual[0] * imp; g = colorActual[1] * imp; b = colorActual[2] * imp; w = colorActual[3] * imp;
    }

    if (this.invertirReaccion && !["sidechain_inverso", "aplauso_switch"].includes(this.modoReactivo)) {
      r = Math.max(0, 255 - r);
      g = Math.max(0, 255 - g);
      b = Math.max(0, 255 - b);
      w = Math.max(0, 120 - w);
    }

    if (this.flashBlancoGolpe && pulso > 0.55) {
      w = Math.max(w, 255 * pulso);
    }

    if (this.brilloMinimo > 0 && this.modoReactivo !== "aplauso_switch") {
      const factorPiso = this.brilloMinimo / 255;
      r = Math.max(r, colorActual[0] * factorPiso);
      g = Math.max(g, colorActual[1] * factorPiso);
      b = Math.max(b, colorActual[2] * factorPiso);
    }

    const modoDirecto = [
      "apagado_enciende",
      "apagado_cambia",
      "solo_bombo",
      "estrobo_beat",
      "aplauso_switch",
    ].includes(this.modoReactivo);
    const suav = modoDirecto ? 0.12 : 0.30;
    this._colorSuavizado.r = this._colorSuavizado.r * suav + r * (1 - suav);
    this._colorSuavizado.g = this._colorSuavizado.g * suav + g * (1 - suav);
    this._colorSuavizado.b = this._colorSuavizado.b * suav + b * (1 - suav);
    this._colorSuavizado.w = this._colorSuavizado.w * suav + w * (1 - suav);

    const limpiar = (v) => (v < 3 ? 0 : Math.min(255, Math.round(v)));
    return {
      r: limpiar(this._colorSuavizado.r),
      g: limpiar(this._colorSuavizado.g),
      b: limpiar(this._colorSuavizado.b),
      w: limpiar(this._colorSuavizado.w),
    };
  }

  _dibujarEspectro(datos, nivelProcesado, esGolpe) {
    const { width: ancho, height: alto } = this.canvas;
    const ctx = this.ctxCanvas;

    ctx.fillStyle = esGolpe ? "rgba(26, 42, 62, 0.9)" : "rgba(10, 12, 19, 0.88)";
    ctx.fillRect(0, 0, ancho, alto);

    const cantidadBarras = 64;
    const anchoBarra = (ancho - 26) / cantidadBarras;

    for (let i = 0; i < cantidadBarras; i++) {
      const indiceDato = Math.floor(i * 2.2);
      const valor = datos[indiceDato] || 0;
      const alturaBarra = (valor / 255) * (alto - 10);

      let activoEnFiltro = true;
      if (this.filtroFrecuencia === "solo_bajos" && i >= 9) activoEnFiltro = false;
      else if (this.filtroFrecuencia === "voz_agudos" && i < 9) activoEnFiltro = false;

      let color = "#3b8eff";
      if (i < 8) color = "#ff4466";
      else if (i < 28) color = "#2be38a";

      ctx.fillStyle = activoEnFiltro ? color : "rgba(100, 110, 140, 0.22)";
      ctx.fillRect(i * anchoBarra + 1, alto - alturaBarra, anchoBarra - 2, alturaBarra);
    }

    const xNivel = ancho - 18;
    ctx.fillStyle = "#181d2e";
    ctx.fillRect(xNivel, 4, 14, alto - 8);
    const altoNivel = Math.min(1, nivelProcesado) * (alto - 8);
    ctx.fillStyle = this._puertaAbierta ? (esGolpe ? "#00ffaa" : "#4f7cff") : "#555e7a";
    ctx.fillRect(xNivel, alto - 4 - altoNivel, 14, altoNivel);

    const yPuerta = alto - Math.min(0.98, this.puertaRuido) * alto;
    ctx.save();
    ctx.setLineDash([5, 4]);
    ctx.strokeStyle = "#f59e0b";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(0, yPuerta);
    ctx.lineTo(ancho, yPuerta);
    ctx.stroke();

    const yDisparo = alto - Math.min(0.98, this.umbralDisparo) * alto;
    ctx.strokeStyle = "#00e5a0";
    ctx.beginPath();
    ctx.moveTo(0, yDisparo);
    ctx.lineTo(ancho, yDisparo);
    ctx.stroke();
    ctx.restore();

    ctx.font = "10px Consolas, monospace";
    ctx.fillStyle = "#f59e0b";
    ctx.fillText(`RUIDO ${Math.round(this.puertaRuido * 100)}%`, 6, Math.max(12, yPuerta - 3));
    ctx.fillStyle = "#00e5a0";
    ctx.fillText(`GOLPE ${Math.round(this.umbralDisparo * 100)}%`, 95, Math.max(12, yDisparo - 3));

    if (this._calibrando) {
      ctx.fillStyle = "rgba(245, 158, 11, 0.25)";
      ctx.fillRect(0, 0, ancho, alto);
      ctx.fillStyle = "#fff";
      ctx.font = "bold 14px Segoe UI, sans-serif";
      ctx.fillText("CALIBRANDO RUIDO AMBIENTE... (Guarda silencio 2s)", 110, alto / 2);
    }
  }
}
