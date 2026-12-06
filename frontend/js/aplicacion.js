/**
 * Aplicación principal LuminaDMX Studio Pro.
 * Gestiona WebSocket, Pads en vivo, Tap Tempo, Atajos de teclado,
 * Audio Reactivo Multi-Zona, Escenas, Secuencias (Chaser), 12 Efectos, Consola 24CH y Configuración.
 */

class AplicacionDMX {
  constructor() {
    this.socket = null;
    this.estadoActual = null;
    this.escenas = [];
    this.secuencias = [];
    this.pasosBorrador = [];

    this.salidaSeleccionadaRGBW = 1;
    this.salidasActivas = [1, 2, 3, 4, 5, 6];
    this.modoPruebaLocal = false;
    this.simuladorTirasDom = [];
    this._ultimoAutoDjRevision = 0;
    this._reglasAutoDjActivas = null;
    this.coloresSalidas = ["#ff0033", "#0066ff", "#00ff66", "#ffaa00", "#cc00ff", "#00ffff"];
    this.reglasSalidas = [
      { salida: 1, activa: true, grupo: "A", color: "#ff0033", blanco: 0, modo_color: "color_fijo", banda: "bajos", reaccion: "apagado_enciende", min_brillo: 0, max_brillo: 100, ganancia: 1.0 },
      { salida: 2, activa: true, grupo: "A", color: "#ff6a00", blanco: 0, modo_color: "color_fijo", banda: "bajos", reaccion: "pulso_golpe", min_brillo: 0, max_brillo: 100, ganancia: 1.0 },
      { salida: 3, activa: true, grupo: "B", color: "#00ff66", blanco: 0, modo_color: "color_fijo", banda: "medios", reaccion: "apagado_enciende", min_brillo: 0, max_brillo: 100, ganancia: 1.0 },
      { salida: 4, activa: true, grupo: "B", color: "#00ccff", blanco: 0, modo_color: "color_fijo", banda: "medios", reaccion: "apagado_enciende", min_brillo: 0, max_brillo: 100, ganancia: 1.0 },
      { salida: 5, activa: true, grupo: "C", color: "#3366ff", blanco: 0, modo_color: "color_fijo", banda: "agudos", reaccion: "apagado_enciende", min_brillo: 0, max_brillo: 100, ganancia: 1.0 },
      { salida: 6, activa: true, grupo: "C", color: "#cc00ff", blanco: 0, modo_color: "color_fijo", banda: "agudos", reaccion: "pulso_golpe", min_brillo: 0, max_brillo: 100, ganancia: 1.0 },
    ];
    this.audioSistemaActivo = false;
    this.listaPistas = [];
    this.indicePistaActual = -1;
    this.tiemposTap = [];
    this._configPintada = false;

    this._inicializarReferenciasDOM();
    this._construirComponentesDinamicos();
    this._configurarMotorAudio();
    this._registrarEventos();
    this._registrarAtajosTeclado();
    this._conectarWebSocket();
    this._cargarDatosIniciales();
  }

  _inicializarReferenciasDOM() {
    this.dom = {
      subtituloSistema: document.getElementById("subtituloSistema"),
      etiquetaPreviewOut1: document.getElementById("etiquetaPreviewOut1"),
      puntoHardware: document.getElementById("puntoHardware"),
      textoHardware: document.getElementById("textoHardware"),
      botonReconectar: document.getElementById("botonReconectar"),
      botonModoPrueba: document.getElementById("botonModoPrueba"),
      bannerDesconexion: document.getElementById("bannerDesconexion"),
      tituloBannerDesconexion: document.getElementById("tituloBannerDesconexion"),
      detalleBannerDesconexion: document.getElementById("detalleBannerDesconexion"),
      btnActivarPruebaBanner: document.getElementById("btnActivarPruebaBanner"),
      btnReintentarBanner: document.getElementById("btnReintentarBanner"),
      panelSimuladorPrueba: document.getElementById("panelSimuladorPrueba"),
      gridSimuladorTiras: document.getElementById("gridSimuladorTiras"),
      estadoSimuladorTexto: document.getElementById("estadoSimuladorTexto"),
      btnSimularMusicaDemo: document.getElementById("btnSimularMusicaDemo"),
      btnCerrarSimulador: document.getElementById("btnCerrarSimulador"),
      btnDefaultModoPrueba: document.getElementById("btnDefaultModoPrueba"),
      btnDefaultAudioPC: document.getElementById("btnDefaultAudioPC"),
      btnDefaultDemoMusica: document.getElementById("btnDefaultDemoMusica"),
      btnRestaurarDefault: document.getElementById("btnRestaurarDefault"),
      btnRestaurarDefaultAudio: document.getElementById("btnRestaurarDefaultAudio"),
      badgeAutoDjTiras: document.getElementById("badgeAutoDjTiras"),
      toastLuzRitmo: document.getElementById("toastLuzRitmo"),
      tirasPreview: [1, 2, 3, 4, 5, 6].map((i) => document.getElementById(`tiraLed${i}`)),
      valoresPreviewTexto: document.getElementById("valoresPreviewTexto"),
      sliderMaestro: document.getElementById("sliderMaestro"),
      textoMaestro: document.getElementById("textoMaestro"),
      botonBlackout: document.getElementById("botonBlackout"),
      botonApagarTodo: document.getElementById("botonApagarTodo"),
      badgeModo: document.getElementById("badgeModo"),
      // Pads en vivo y BPM
      padFlashBlanco: document.getElementById("padFlashBlanco"),
      padEstroboVivo: document.getElementById("padEstroboVivo"),
      botonTapTempo: document.getElementById("botonTapTempo"),
      inputBpm: document.getElementById("inputBpm"),
      // RGBW
      selectorSalidaRGBW: document.getElementById("selectorSalidaRGBW"),
      selectorColorHTML: document.getElementById("selectorColorHTML"),
      paletaColoresRapidos: document.getElementById("paletaColoresRapidos"),
      faderR: document.getElementById("faderR"),
      faderG: document.getElementById("faderG"),
      faderB: document.getElementById("faderB"),
      faderW: document.getElementById("faderW"),
      numR: document.getElementById("numR"),
      numG: document.getElementById("numG"),
      numB: document.getElementById("numB"),
      numW: document.getElementById("numW"),
      // Escenas
      inputNombreEscena: document.getElementById("inputNombreEscena"),
      botonGuardarEscena: document.getElementById("botonGuardarEscena"),
      gridEscenas: document.getElementById("gridEscenas"),
      // Efectos
      colorEfectoPrimario: document.getElementById("colorEfectoPrimario"),
      colorEfectoSecundario: document.getElementById("colorEfectoSecundario"),
      sliderVelocidadEfecto: document.getElementById("sliderVelocidadEfecto"),
      textoVelocidadEfecto: document.getElementById("textoVelocidadEfecto"),
      btnMixEfectos: document.getElementById("btnMixEfectos"),
      inputMixIntervalo: document.getElementById("inputMixIntervalo"),
      selectMixCategoria: document.getElementById("selectMixCategoria"),
      badgeMixEstado: document.getElementById("badgeMixEstado"),
      selectEfectoSecundario: document.getElementById("selectEfectoSecundario"),
      selectModoMezcla: document.getElementById("selectModoMezcla"),
      sliderIntensidadCapa2: document.getElementById("sliderIntensidadCapa2"),
      valIntensidadCapa2: document.getElementById("valIntensidadCapa2"),
      gridEfectos: document.getElementById("gridEfectos"),
      chipsSalidasEfectos: document.getElementById("chipsSalidasEfectos"),
      // Secuencias
      listaSecuencias: document.getElementById("listaSecuencias"),
      btnSiguientePaso: document.getElementById("btnSiguientePaso"),
      btnDetenerSecuencia: document.getElementById("btnDetenerSecuencia"),
      inputNombreSecuencia: document.getElementById("inputNombreSecuencia"),
      checkSincronizarBpm: document.getElementById("checkSincronizarBpm"),
      selectEscenaPaso: document.getElementById("selectEscenaPaso"),
      inputDuracionPaso: document.getElementById("inputDuracionPaso"),
      inputFadePaso: document.getElementById("inputFadePaso"),
      btnAgregarPaso: document.getElementById("btnAgregarPaso"),
      listaPasosBorrador: document.getElementById("listaPasosBorrador"),
      btnGuardarSecuencia: document.getElementById("btnGuardarSecuencia"),
      // Consola 24
      gridFaders24: document.getElementById("gridFaders24"),
      botonFull24: document.getElementById("botonFull24"),
      // Audio
      elementoAudio: document.getElementById("elementoAudio"),
      zonaDropAudio: document.getElementById("zonaDropAudio"),
      canvasEspectro: document.getElementById("canvasEspectro"),
      inputArchivosAudio: document.getElementById("inputArchivosAudio"),
      botonMicrofono: document.getElementById("botonMicrofono"),
      botonAudioSistema: document.getElementById("botonAudioSistema"),
      selectorDispositivoSistema: document.getElementById("selectorDispositivoSistema"),
      botonDetenerAudio: document.getElementById("botonDetenerAudio"),
      nombrePistaActual: document.getElementById("nombrePistaActual"),
      tiempoPista: document.getElementById("tiempoPista"),
      barraProgresoAudio: document.getElementById("barraProgresoAudio"),
      btnPlayPausa: document.getElementById("btnPlayPausa"),
      btnAnteriorPista: document.getElementById("btnAnteriorPista"),
      btnSiguientePista: document.getElementById("btnSiguientePista"),
      sliderVolumenAudio: document.getElementById("sliderVolumenAudio"),
      listaReproduccion: document.getElementById("listaReproduccion"),
      selectorPaletaAudio: document.getElementById("selectorPaletaAudio"),
      cajaColoresPersonalizados: document.getElementById("cajaColoresPersonalizados"),
      selectorDistribucionAudio: document.getElementById("selectorDistribucionAudio"),
      selectorFiltroFrecuencia: document.getElementById("selectorFiltroFrecuencia"),
      selectorCriterioDisparo: document.getElementById("selectorCriterioDisparo"),
      selectorCurvaRespuesta: document.getElementById("selectorCurvaRespuesta"),
      checkAgc: document.getElementById("checkAgc"),
      checkInvertirReaccion: document.getElementById("checkInvertirReaccion"),
      checkFlashBlancoGolpe: document.getElementById("checkFlashBlancoGolpe"),
      btnAutoDj: document.getElementById("btnAutoDj"),
      inputAutoDjCooldownSeg: document.getElementById("inputAutoDjCooldownSeg"),
      checkAutoMixAudio: document.getElementById("checkAutoMixAudio"),
      inputAutoMixAudioSeg: document.getElementById("inputAutoMixAudioSeg"),
      badgeBpmAudio: document.getElementById("badgeBpmAudio"),
      badgePerfilAutoDj: document.getElementById("badgePerfilAutoDj"),
      badgeRepartoAutoDj: document.getElementById("badgeRepartoAutoDj"),
      badgeLockAutoDj: document.getElementById("badgeLockAutoDj"),
      detalleAutoDj: document.getElementById("detalleAutoDj"),
      btnCalibrarRuido: document.getElementById("btnCalibrarRuido"),
      indicadorPuerta: document.getElementById("indicadorPuerta"),
      indicadorVoz: document.getElementById("indicadorVoz"),
      indicadorBeat: document.getElementById("indicadorBeat"),
      gridMatriz6Tiras: document.getElementById("gridMatriz6Tiras"),
      btnUsarMatrizTiras: document.getElementById("btnUsarMatrizTiras"),
      btnAplicarConjunto: document.getElementById("btnAplicarConjunto"),
      barraBajos: document.getElementById("barraBajos"),
      barraMedios: document.getElementById("barraMedios"),
      barraAgudos: document.getElementById("barraAgudos"),
      barraVoz: document.getElementById("barraVoz"),
      barraFlujo: document.getElementById("barraFlujo"),
      barraCentroide: document.getElementById("barraCentroide"),
      chipsSalidasAudio: document.getElementById("chipsSalidasAudio"),
      // Configuración
      selectTemaUI: document.getElementById("selectTemaUI"),
      sliderFrecuenciaDMX: document.getElementById("sliderFrecuenciaDMX"),
      valFrecuenciaDMX: document.getElementById("valFrecuenciaDMX"),
      checkCurvaGamma: document.getElementById("checkCurvaGamma"),
      textoUrlLan: document.getElementById("textoUrlLan"),
      btnCopiarLan: document.getElementById("btnCopiarLan"),
      tablaSalidasConfig: document.getElementById("tablaSalidasConfig"),
      btnGuardarConfig: document.getElementById("btnGuardarConfig"),
    };
  }

  _construirComponentesDinamicos() {
    // 1. Paleta rápida RGBW
    const coloresRapidos = [
      { nombre: "Rojo", hex: "#ff0000", rgbw: [255, 0, 0, 0] },
      { nombre: "Verde", hex: "#00ff00", rgbw: [0, 255, 0, 0] },
      { nombre: "Azul", hex: "#0044ff", rgbw: [0, 0, 255, 0] },
      { nombre: "Blanco", hex: "#ffffff", rgbw: [0, 0, 0, 255] },
      { nombre: "Cálido", hex: "#ffbb66", rgbw: [255, 130, 20, 200] },
      { nombre: "Cian", hex: "#00ffff", rgbw: [0, 255, 255, 0] },
      { nombre: "Magenta", hex: "#ff00dd", rgbw: [255, 0, 220, 0] },
      { nombre: "Amarillo", hex: "#ffee00", rgbw: [255, 210, 0, 0] },
      { nombre: "Naranja", hex: "#ff6600", rgbw: [255, 75, 0, 0] },
      { nombre: "Morado", hex: "#8800ff", rgbw: [130, 0, 255, 0] },
    ];

    coloresRapidos.forEach((c) => {
      const boton = document.createElement("button");
      boton.className = "swatch-color";
      boton.style.background = c.hex;
      boton.title = c.nombre;
      boton.addEventListener("click", () => {
        this._detenerAudioSiActivo();
        const [r, g, b, w] = c.rgbw;
        this._enviarWS({ accion: "rgbw", salida: this.salidaSeleccionadaRGBW, r, g, b, w });
      });
      this.dom.paletaColoresRapidos.appendChild(boton);
    });

    // 2. Chips salidas 1..6
    [this.dom.chipsSalidasAudio, this.dom.chipsSalidasEfectos].forEach((contenedor) => {
      for (let s = 1; s <= 6; s++) {
        const chip = document.createElement("button");
        chip.className = "chip-salida" + (this.salidasActivas.includes(s) ? " activa" : "");
        chip.dataset.salida = s;
        chip.textContent = `OUT ${s}`;
        chip.addEventListener("click", () => this._alternarSalidaActiva(s));
        contenedor.appendChild(chip);
      }
    });

    // 2b. Construir simulador visual de 6 tiras LED (12 diodos por tira)
    if (this.dom.gridSimuladorTiras) {
      this.dom.gridSimuladorTiras.innerHTML = "";
      this.simuladorTirasDom = [];
      for (let s = 1; s <= 6; s++) {
        const fila = document.createElement("div");
        fila.className = "sim-tira-fila";
        let diodosHtml = "";
        for (let d = 0; d < 12; d++) {
          diodosHtml += `<span class="sim-diodo"></span>`;
        }
        fila.innerHTML = `
          <div class="sim-tira-info">
            <strong class="sim-tira-nombre" id="simNombreTira${s}">OUT ${s}</strong>
            <span class="sim-tira-rgbw" id="simRgbwTira${s}">R:0 G:0 B:0 W:0</span>
          </div>
          <div class="sim-tira-tubo" id="simTuboTira${s}">${diodosHtml}</div>
        `;
        this.dom.gridSimuladorTiras.appendChild(fila);
        this.simuladorTirasDom.push({
          tubo: fila.querySelector(".sim-tira-tubo"),
          diodos: Array.from(fila.querySelectorAll(".sim-diodo")),
          textoRgbw: fila.querySelector(".sim-tira-rgbw"),
          nombre: fila.querySelector(".sim-tira-nombre"),
        });
      }
    }

    // 2c. Inyectar tiras mini de previsualizacion animada (flat design) en botones de efectos y modos
    document.querySelectorAll(".tarjeta-efecto").forEach((btn) => {
      if (btn.dataset.efecto === "ninguno") return;
      const barra = document.createElement("span");
      barra.className = `preview-leds preview-ef-${btn.dataset.efecto}`;
      barra.setAttribute("aria-hidden", "true");
      barra.innerHTML = "<i></i><i></i><i></i><i></i><i></i><i></i>";
      btn.insertBefore(barra, btn.firstChild);
    });
    document.querySelectorAll(".chip-modo").forEach((chip) => {
      const barra = document.createElement("span");
      barra.className = `preview-modo-led preview-am-${chip.dataset.modoAudio}`;
      barra.setAttribute("aria-hidden", "true");
      barra.innerHTML = "<i></i><i></i><i></i>";
      chip.insertBefore(barra, chip.firstChild);
    });
    document.querySelectorAll(".tarjeta-default").forEach((card) => {
      const prev = card.dataset.preview || "arcoiris";
      const barra = document.createElement("span");
      barra.className = `preview-leds preview-leds-ancho preview-ef-${prev}`;
      barra.setAttribute("aria-hidden", "true");
      barra.innerHTML = "<i></i><i></i><i></i><i></i><i></i><i></i>";
      card.insertBefore(barra, card.firstChild);
    });

    // 3. Consola 24 faders
    const letras = ["R", "G", "B", "W"];
    const clases = ["slider-r", "slider-g", "slider-b", "slider-w"];
    this.faders24 = [];
    this.valores24 = [];

    for (let ch = 1; ch <= 24; ch++) {
      const numSalida = Math.ceil(ch / 4);
      const letra = letras[(ch - 1) % 4];
      const caja = document.createElement("div");
      caja.className = "canal-vertical";
      caja.innerHTML = `
        <span class="etiqueta-out">OUT ${numSalida}</span>
        <span class="etiqueta-ch">CH${ch} (${letra})</span>
        <div class="fader-v-wrap">
          <input type="range" class="fader-vertical ${clases[(ch - 1) % 4]}" min="0" max="255" value="0" data-canal="${ch}" />
        </div>
        <span class="valor-v">0</span>
      `;
      const input = caja.querySelector("input");
      const spanVal = caja.querySelector(".valor-v");
      input.addEventListener("input", () => {
        this._detenerAudioSiActivo();
        spanVal.textContent = input.value;
        this._enviarWS({ accion: "canal", canal: ch, valor: Number(input.value) });
      });
      this.faders24.push(input);
      this.valores24.push(spanVal);
      this.dom.gridFaders24.appendChild(caja);
    }
  }

  _configurarMotorAudio() {
    this.motorAudio = new MotorAudioReactivo({
      elementoAudio: this.dom.elementoAudio,
      canvas: this.dom.canvasEspectro,
      alGenerarTrama: (trama) => {
        const { r, g, b, w } = trama.color;
        const salidas = this.salidasActivas.length ? this.salidasActivas : [1];
        const env = Math.max(trama.pulsoGolpe || 0, trama.envolvente || 0);
        const colorDeTira = (numS, escala = 1) => {
          const [cr, cg, cb, cw] = convertirHexARGBW(this.coloresSalidas[numS - 1]);
          return [
            Math.round(cr * escala),
            Math.round(cg * escala),
            Math.round(cb * escala),
            Math.round(cw * escala),
          ];
        };

        if (trama.distribucion === "personalizado_por_tira") {
          const reglasUso = trama.reglasAutoDj || this.reglasSalidas;
          const mapaReglas = this.motorAudio.calcularMapaPorReglas(reglasUso, trama);
          const arr = new Array(24).fill(0);
          Object.entries(mapaReglas).forEach(([s, rgbw]) => {
            const idx = (Number(s) - 1) * 4;
            arr[idx] = rgbw[0]; arr[idx + 1] = rgbw[1]; arr[idx + 2] = rgbw[2]; arr[idx + 3] = rgbw[3];
          });
          this._enviarWS({ accion: "trama_audio", canales_por_salida: mapaReglas });
          this._actualizarPreview6Tiras(arr);
          return;
        }

        if (trama.distribucion === "uniforme") {
          this._enviarWS({ accion: "trama_audio", r, g, b, w, salidas });
          const arr = new Array(24).fill(0);
          salidas.forEach((s) => {
            const idx = (s - 1) * 4;
            arr[idx] = r; arr[idx + 1] = g; arr[idx + 2] = b; arr[idx + 3] = w;
          });
          this._actualizarPreview6Tiras(arr);
          return;
        }

        const mapa = {};
        const arrPreview = new Array(24).fill(0);
        const poner = (s, rgbw) => {
          mapa[s] = rgbw;
          const idx = (s - 1) * 4;
          arrPreview[idx] = rgbw[0]; arrPreview[idx + 1] = rgbw[1];
          arrPreview[idx + 2] = rgbw[2]; arrPreview[idx + 3] = rgbw[3];
        };

        if (trama.distribucion === "color_propio") {
          salidas.forEach((s) => poner(s, colorDeTira(s, env)));
        } else if (trama.distribucion === "intercalado_1a1") {
          const activa = salidas[trama.indiceSalidaBeat % salidas.length];
          salidas.forEach((s) => poner(s, s === activa ? colorDeTira(s, env) : [0, 0, 0, 0]));
        } else if (trama.distribucion === "pares_impares") {
          const turnoPar = trama.indiceSalidaBeat % 2;
          salidas.forEach((s) => poner(s, s % 2 === turnoPar ? colorDeTira(s, env) : [0, 0, 0, 0]));
        } else if (trama.distribucion === "ping_pong") {
          const ciclo = salidas.length > 1 ? salidas.concat([...salidas.slice(1, -1)].reverse()) : salidas;
          const activa = ciclo[trama.indiceSalidaBeat % ciclo.length];
          salidas.forEach((s) => poner(s, s === activa ? colorDeTira(s, env) : [0, 0, 0, 0]));
        } else if (trama.distribucion === "aleatorio_tira") {
          const activa = salidas[trama.tiraAleatoria % salidas.length];
          salidas.forEach((s) => poner(s, s === activa ? colorDeTira(s, env) : [0, 0, 0, 0]));
        } else if (trama.distribucion === "bandas_6") {
          for (let s = 1; s <= 6; s++) {
            const nivelBanda = trama.bandas6 ? trama.bandas6[s - 1] : 0;
            poner(s, salidas.includes(s) ? colorDeTira(s, nivelBanda) : [0, 0, 0, 0]);
          }
        } else if (trama.distribucion === "vu_6_tiras") {
          const encendidas = Math.round(env * salidas.length);
          salidas.forEach((s, idx) => poner(s, idx < encendidas ? colorDeTira(s, 1) : [0, 0, 0, 0]));
        }

        this._enviarWS({ accion: "trama_audio", canales_por_salida: mapa });
        this._actualizarPreview6Tiras(arrPreview);
      },
      alActualizarMedidores: (bajos, medios, agudos, esBeat, puertaAbierta, _nivel, extra = {}) => {
        this.dom.barraBajos.style.width = `${Math.round(bajos * 100)}%`;
        this.dom.barraMedios.style.width = `${Math.round(medios * 100)}%`;
        this.dom.barraAgudos.style.width = `${Math.round(agudos * 100)}%`;
        if (this.dom.barraVoz) this.dom.barraVoz.style.width = `${Math.round((extra.presenciaVocal || 0) * 100)}%`;
        if (this.dom.indicadorVoz) {
          this.dom.indicadorVoz.classList.toggle("activa-voz", Boolean(extra.vozActiva));
        }
        if (this.dom.barraFlujo) this.dom.barraFlujo.style.width = `${Math.round((extra.flujo || 0) * 100)}%`;
        if (this.dom.barraCentroide) this.dom.barraCentroide.style.width = `${Math.round((extra.centroide || 0) * 100)}%`;
        if (this.dom.badgeBpmAudio && extra.bpmEstimado) {
          this.dom.badgeBpmAudio.textContent = `${extra.bpmEstimado} BPM`;
        }
        if (extra.autoDjActivo && this.dom.badgePerfilAutoDj) {
          this.dom.badgePerfilAutoDj.textContent = `Perfil: ${extra.autoDjPerfil || "Analizando..."}`;
          if (this.dom.badgeRepartoAutoDj && extra.autoDjReparto) {
            this.dom.badgeRepartoAutoDj.classList.remove("oculto");
            this.dom.badgeRepartoAutoDj.textContent = extra.autoDjReparto;
          }
          if (this.dom.detalleAutoDj) this.dom.detalleAutoDj.textContent = extra.autoDjDetalle || "";
          this._actualizarBadgeLockAutoDj(extra.autoDjCandidato, extra.autoDjVotos, extra.autoDjBloqueoSeg);
          if (extra.autoDjEstado && extra.autoDjRevision) {
            this._sincronizarUiDesdeAutoDj(extra.autoDjEstado, extra.autoDjRevision);
          } else {
            this._resaltarModoAudioActivo(extra.modoActual);
          }
        }
        this.dom.indicadorPuerta.textContent = puertaAbierta ? (extra.esDrop ? "DROP" : "SONIDO") : "SILENCIO";
        this.dom.indicadorPuerta.classList.toggle("abierta", Boolean(puertaAbierta));
        if (esBeat) {
          this.dom.indicadorBeat.classList.add("golpe");
          setTimeout(() => this.dom.indicadorBeat.classList.remove("golpe"), 110);
        }
      },
      alTerminarCalibracion: (puerta, disparo) => {
        const pPct = Math.round(puerta * 100);
        const dPct = Math.round(disparo * 100);
        document.getElementById("sliderPuertaRuido").value = pPct;
        document.getElementById("valPuertaRuido").textContent = `${pPct}%`;
        document.getElementById("sliderUmbralDisparo").value = dPct;
        document.getElementById("valUmbralDisparo").textContent = `${dPct}%`;
        this.dom.btnCalibrarRuido.textContent = "Calibrado";
        setTimeout(() => (this.dom.btnCalibrarRuido.textContent = "Calibrar Ruido (2s)"), 1800);
        this._mostrarToast(`Ruido calibrado: Puerta ${pPct}% | Golpe ${dPct}%`);
      },
    });
  }

  _registrarEventos() {
    // Pestañas
    document.querySelectorAll(".pestana").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".pestana").forEach((b) => b.classList.remove("activa"));
        document.querySelectorAll(".panel-pestana").forEach((p) => p.classList.remove("activo"));
        btn.classList.add("activa");
        document.getElementById(`pestana-${btn.dataset.pestana}`).classList.add("activo");
      });
    });

    // Globales
    const solicitarReconexion = () => {
      if (!this.socket || this.socket.readyState !== WebSocket.OPEN) {
        this._conectarWebSocket();
      } else {
        this._enviarWS({ accion: "reconectar" });
      }
    };
    this.dom.botonReconectar.addEventListener("click", solicitarReconexion);
    if (this.dom.btnReintentarBanner) {
      this.dom.btnReintentarBanner.addEventListener("click", solicitarReconexion);
    }

    const alternarModoPrueba = (nuevoEstado) => {
      this.modoPruebaLocal = typeof nuevoEstado === "boolean" ? nuevoEstado : !this.modoPruebaLocal;
      this._aplicarModoPruebaUI(this.modoPruebaLocal);
      this._enviarWS({ accion: "modo_prueba", activo: this.modoPruebaLocal });
    };
    if (this.dom.botonModoPrueba) {
      this.dom.botonModoPrueba.addEventListener("click", () => alternarModoPrueba());
    }
    if (this.dom.btnActivarPruebaBanner) {
      this.dom.btnActivarPruebaBanner.addEventListener("click", () => alternarModoPrueba(true));
    }
    if (this.dom.btnCerrarSimulador) {
      this.dom.btnCerrarSimulador.addEventListener("click", () => alternarModoPrueba(false));
    }
    if (this.dom.btnSimularMusicaDemo) {
      this.dom.btnSimularMusicaDemo.addEventListener("click", () => this._alternarMusicaDemo());
    }
    if (this.dom.btnDefaultModoPrueba) {
      this.dom.btnDefaultModoPrueba.addEventListener("click", () => alternarModoPrueba());
    }
    if (this.dom.btnDefaultAudioPC) {
      this.dom.btnDefaultAudioPC.addEventListener("click", () => {
        this.dom.botonAudioSistema.click();
        this._mostrarToast("Escuchando audio del sistema (Spotify / YouTube / PC)");
      });
    }
    if (this.dom.btnDefaultDemoMusica) {
      this.dom.btnDefaultDemoMusica.addEventListener("click", () => {
        if (!this.modoPruebaLocal) alternarModoPrueba(true);
        this._alternarMusicaDemo();
      });
    }
    if (this.dom.btnRestaurarDefault) {
      this.dom.btnRestaurarDefault.addEventListener("click", () => this._restaurarValoresDefault());
    }
    if (this.dom.btnRestaurarDefaultAudio) {
      this.dom.btnRestaurarDefaultAudio.addEventListener("click", () => this._restaurarValoresDefault());
    }

    // 12 Modos Default (1 Clic)
    document.querySelectorAll(".tarjeta-default").forEach((card) => {
      card.addEventListener("click", () => this._aplicarModoDefault(card.dataset.defaultModo));
    });

    // Filtros de categoria para Modos Musicales y Efectos
    document.querySelectorAll("#filtroModosAudio .pill-filtro").forEach((pill) => {
      pill.addEventListener("click", () => {
        document.querySelectorAll("#filtroModosAudio .pill-filtro").forEach((p) => p.classList.remove("activo"));
        pill.classList.add("activo");
        const cat = pill.dataset.filtroModo;
        document.querySelectorAll("#selectorModosAudio .chip-modo").forEach((chip) => {
          const mostrar = cat === "todos" || chip.dataset.cat === cat;
          chip.classList.toggle("oculto", !mostrar);
        });
      });
    });

    document.querySelectorAll("#filtroEfectos .pill-filtro").forEach((pill) => {
      pill.addEventListener("click", () => {
        document.querySelectorAll("#filtroEfectos .pill-filtro").forEach((p) => p.classList.remove("activo"));
        pill.classList.add("activo");
        const cat = pill.dataset.filtroEfecto;
        document.querySelectorAll("#gridEfectos .tarjeta-efecto").forEach((card) => {
          const mostrar = cat === "todos" || card.dataset.cat === cat || card.dataset.efecto === "ninguno";
          card.classList.toggle("oculto", !mostrar);
        });
      });
    });
    this.dom.sliderMaestro.addEventListener("input", (e) => {
      this.dom.textoMaestro.textContent = `${e.target.value}%`;
      this._enviarWS({ accion: "maestro", valor: Number(e.target.value) });
    });
    this.dom.botonBlackout.addEventListener("click", () => {
      this._enviarWS({ accion: "blackout", activo: !(this.estadoActual && this.estadoActual.blackout) });
    });
    this.dom.botonApagarTodo.addEventListener("click", () => {
      this._detenerAudioSiActivo();
      this._enviarWS({ accion: "apagar_todo" });
    });

    // Pads en vivo (Mouse y Touch)
    const enlazarPadHold = (boton, tipo) => {
      const activar = (e) => {
        e.preventDefault();
        boton.classList.add("activo");
        this._enviarWS({ accion: "override", tipo });
      };
      const soltar = () => {
        boton.classList.remove("activo");
        this._enviarWS({ accion: "override", tipo: "ninguno" });
      };
      boton.addEventListener("mousedown", activar);
      boton.addEventListener("mouseup", soltar);
      boton.addEventListener("mouseleave", soltar);
      boton.addEventListener("touchstart", activar, { passive: false });
      boton.addEventListener("touchend", soltar);
    };
    enlazarPadHold(this.dom.padFlashBlanco, "flash_blanco");
    enlazarPadHold(this.dom.padEstroboVivo, "estrobo_rapido");

    // Tap Tempo y BPM
    this.dom.botonTapTempo.addEventListener("click", () => this._registrarTapTempo());
    this.dom.inputBpm.addEventListener("change", (e) => {
      this._enviarWS({ accion: "bpm", valor: Number(e.target.value) || 120 });
    });

    // RGBW
    this.dom.selectorSalidaRGBW.addEventListener("change", (e) => {
      this.salidaSeleccionadaRGBW = Number(e.target.value);
      this._sincronizarFadersRGBW();
    });
    this.dom.selectorColorHTML.addEventListener("input", (e) => {
      this._detenerAudioSiActivo();
      const hex = e.target.value;
      this._enviarWS({
        accion: "rgbw",
        salida: this.salidaSeleccionadaRGBW,
        r: parseInt(hex.slice(1, 3), 16),
        g: parseInt(hex.slice(3, 5), 16),
        b: parseInt(hex.slice(5, 7), 16),
        w: Number(this.dom.faderW.value),
      });
    });
    [this.dom.faderR, this.dom.faderG, this.dom.faderB, this.dom.faderW].forEach((slider) => {
      slider.addEventListener("input", () => {
        this._detenerAudioSiActivo();
        this._enviarWS({
          accion: "rgbw",
          salida: this.salidaSeleccionadaRGBW,
          r: Number(this.dom.faderR.value),
          g: Number(this.dom.faderG.value),
          b: Number(this.dom.faderB.value),
          w: Number(this.dom.faderW.value),
        });
      });
    });

    // Escenas
    this.dom.botonGuardarEscena.addEventListener("click", () => this._guardarEscenaActual());

    // Efectos + Combinador + MIX
    const construirPayloadEfecto = (nombreEfecto) => ({
      accion: "efecto",
      nombre: nombreEfecto,
      velocidad: Number(this.dom.sliderVelocidadEfecto.value),
      salidas: this.salidasActivas,
      color_primario: this.dom.colorEfectoPrimario.value,
      color_secundario: this.dom.colorEfectoSecundario.value,
      efecto_secundario: this.dom.selectEfectoSecundario ? this.dom.selectEfectoSecundario.value : "ninguno",
      modo_mezcla: this.dom.selectModoMezcla ? this.dom.selectModoMezcla.value : "maximo",
      intensidad_secundario: this.dom.sliderIntensidadCapa2 ? Number(this.dom.sliderIntensidadCapa2.value) : 60,
    });

    const reenviarEfectoActivo = () => {
      if (this.estadoActual && this.estadoActual.modo === "efecto") {
        this._enviarWS(construirPayloadEfecto(this.estadoActual.efecto));
      }
    };

    this.dom.gridEfectos.querySelectorAll(".tarjeta-efecto").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._detenerAudioSiActivo();
        this._enviarWS(construirPayloadEfecto(btn.dataset.efecto));
      });
    });

    this.dom.sliderVelocidadEfecto.addEventListener("input", (e) => {
      this.dom.textoVelocidadEfecto.textContent = `${e.target.value}%`;
      reenviarEfectoActivo();
    });
    this.dom.colorEfectoPrimario.addEventListener("input", reenviarEfectoActivo);
    this.dom.colorEfectoSecundario.addEventListener("input", reenviarEfectoActivo);
    if (this.dom.selectEfectoSecundario) {
      this.dom.selectEfectoSecundario.addEventListener("change", reenviarEfectoActivo);
    }
    if (this.dom.selectModoMezcla) {
      this.dom.selectModoMezcla.addEventListener("change", reenviarEfectoActivo);
    }
    if (this.dom.sliderIntensidadCapa2) {
      this.dom.sliderIntensidadCapa2.addEventListener("input", (e) => {
        if (this.dom.valIntensidadCapa2) this.dom.valIntensidadCapa2.textContent = `${e.target.value}%`;
        reenviarEfectoActivo();
      });
    }
    const enviarMixEfectos = (forzarEstado = null) => {
      const activoAhora = Boolean(this.estadoActual && this.estadoActual.mix_efectos_activo);
      const nuevoActivo = forzarEstado !== null ? forzarEstado : !activoAhora;
      if (nuevoActivo) this._detenerAudioSiActivo();
      this._enviarWS({
        accion: "mix_efectos",
        activo: nuevoActivo,
        intervalo_seg: Number(this.dom.inputMixIntervalo?.value) || 15,
        categoria: this.dom.selectMixCategoria?.value || "todos",
      });
    };
    if (this.dom.btnMixEfectos) {
      this.dom.btnMixEfectos.addEventListener("click", () => enviarMixEfectos());
    }
    if (this.dom.inputMixIntervalo) {
      this.dom.inputMixIntervalo.addEventListener("change", () => {
        if (this.estadoActual && this.estadoActual.mix_efectos_activo) enviarMixEfectos(true);
      });
    }
    if (this.dom.selectMixCategoria) {
      this.dom.selectMixCategoria.addEventListener("change", () => {
        if (this.estadoActual && this.estadoActual.mix_efectos_activo) enviarMixEfectos(true);
      });
    }

    // Secuencias (Chaser)
    this.dom.btnSiguientePaso.addEventListener("click", () => this._enviarWS({ accion: "siguiente_paso" }));
    this.dom.btnDetenerSecuencia.addEventListener("click", () => this._enviarWS({ accion: "detener_secuencia" }));
    this.dom.btnAgregarPaso.addEventListener("click", () => {
      const escenaId = this.dom.selectEscenaPaso.value;
      if (!escenaId) return;
      this.pasosBorrador.push({
        escena_id: escenaId,
        duracion_seg: Number(this.dom.inputDuracionPaso.value) || 2.0,
        fade_seg: Number(this.dom.inputFadePaso.value) || 0.5,
      });
      this._renderizarPasosBorrador();
    });
    this.dom.btnGuardarSecuencia.addEventListener("click", () => this._guardarSecuenciaNueva());

    // Consola 24
    this.dom.botonFull24.addEventListener("click", () => {
      this._detenerAudioSiActivo();
      const todos = {};
      for (let i = 1; i <= 24; i++) todos[i] = 255;
      this._enviarWS({ accion: "canales_multiples", canales: todos });
    });

    // === AUDIO (Archivos, Drag&Drop, Mic, Sistema, Paletas) ===
    const cargarArchivos = (archivos) => {
      Array.from(archivos || []).forEach((archivo) => {
        if (archivo.type.startsWith("audio/") || /\.(mp3|wav|ogg|m4a|flac)$/i.test(archivo.name)) {
          this.listaPistas.push({ nombre: archivo.name, url: URL.createObjectURL(archivo) });
        }
      });
      this._renderizarListaPistas();
      if (this.indicePistaActual === -1 && this.listaPistas.length) this._reproducirPista(0);
    };

    this.dom.inputArchivosAudio.addEventListener("change", (e) => cargarArchivos(e.target.files));

    this.dom.zonaDropAudio.addEventListener("dragover", (e) => {
      e.preventDefault();
      this.dom.zonaDropAudio.classList.add("arrastrando");
    });
    this.dom.zonaDropAudio.addEventListener("dragleave", () => {
      this.dom.zonaDropAudio.classList.remove("arrastrando");
    });
    this.dom.zonaDropAudio.addEventListener("drop", (e) => {
      e.preventDefault();
      this.dom.zonaDropAudio.classList.remove("arrastrando");
      cargarArchivos(e.dataTransfer.files);
    });

    this.dom.btnPlayPausa.addEventListener("click", () => {
      if (!this.listaPistas.length) return;
      if (this.dom.elementoAudio.paused) {
        if (this.indicePistaActual === -1) this._reproducirPista(0);
        else {
          this.dom.elementoAudio.play();
          this.motorAudio.iniciarDesdeReproductor();
          this.dom.botonDetenerAudio.disabled = false;
          this.dom.btnPlayPausa.textContent = "Pausar";
        }
      } else {
        this.dom.elementoAudio.pause();
        this.dom.btnPlayPausa.textContent = "Reproducir";
      }
    });
    this.dom.btnAnteriorPista.addEventListener("click", () => {
      if (!this.listaPistas.length) return;
      this._reproducirPista((this.indicePistaActual - 1 + this.listaPistas.length) % this.listaPistas.length);
    });
    this.dom.btnSiguientePista.addEventListener("click", () => {
      if (!this.listaPistas.length) return;
      this._reproducirPista((this.indicePistaActual + 1) % this.listaPistas.length);
    });
    this.dom.elementoAudio.addEventListener("ended", () => {
      if (this.listaPistas.length > 1) {
        this._reproducirPista((this.indicePistaActual + 1) % this.listaPistas.length);
      }
    });
    this.dom.elementoAudio.addEventListener("timeupdate", () => {
      const actual = this.dom.elementoAudio.currentTime || 0;
      const total = this.dom.elementoAudio.duration || 0;
      if (total > 0) this.dom.barraProgresoAudio.value = (actual / total) * 100;
      this.dom.tiempoPista.textContent = `${this._formatearTiempo(actual)} / ${this._formatearTiempo(total)}`;
    });
    this.dom.barraProgresoAudio.addEventListener("input", (e) => {
      const total = this.dom.elementoAudio.duration || 0;
      if (total > 0) this.dom.elementoAudio.currentTime = (Number(e.target.value) / 100) * total;
    });
    this.dom.sliderVolumenAudio.addEventListener("input", (e) => {
      this.dom.elementoAudio.volume = Number(e.target.value) / 100;
    });

    this.dom.botonMicrofono.addEventListener("click", async () => {
      try {
        if (this.audioSistemaActivo) this._enviarWS({ accion: "audio_sistema_detener" });
        await this.motorAudio.iniciarDesdeMicrofono();
        this.dom.botonDetenerAudio.disabled = false;
      } catch (err) {
        alert("No se pudo acceder al micrófono: " + err.message);
      }
    });
    this.dom.botonAudioSistema.addEventListener("click", () => {
      this._detenerAudioSiActivo();
      const indiceSel = this.dom.selectorDispositivoSistema.value;
      this._enviarWS({
        accion: "audio_sistema_iniciar",
        indice_dispositivo: indiceSel !== "" ? Number(indiceSel) : null,
        params: this._obtenerParametrosAudioActuales(),
      });
      this.audioSistemaActivo = true;
      this.dom.botonDetenerAudio.disabled = false;
    });
    this.dom.selectorDispositivoSistema.addEventListener("change", () => {
      if (this.audioSistemaActivo) {
        const indiceSel = this.dom.selectorDispositivoSistema.value;
        this._enviarWS({
          accion: "audio_sistema_iniciar",
          indice_dispositivo: indiceSel !== "" ? Number(indiceSel) : null,
          params: this._obtenerParametrosAudioActuales(),
        });
      }
    });
    this.dom.botonDetenerAudio.addEventListener("click", () => {
      this._detenerAudioSiActivo();
      if (this.audioSistemaActivo) {
        this._enviarWS({ accion: "audio_sistema_detener" });
        this.audioSistemaActivo = false;
      } else {
        this._enviarWS({ accion: "apagar_todo" });
      }
      this.dom.botonDetenerAudio.disabled = true;
    });

    this.dom.selectorPaletaAudio.addEventListener("change", (e) => {
      this.motorAudio.paletaActiva = e.target.value;
      this.dom.cajaColoresPersonalizados.classList.toggle("oculto", e.target.value !== "personalizada");
      this._sincronizarParamsAudioSistema();
    });

    ["colorAudio1", "colorAudio2", "colorAudio3"].forEach((id, idx) => {
      document.getElementById(id).addEventListener("input", (e) => {
        this.motorAudio.coloresPersonalizados[idx] = e.target.value;
        this._sincronizarParamsAudioSistema();
      });
    });

    this.dom.selectorDistribucionAudio.addEventListener("change", (e) => {
      this.motorAudio.distribucionSalidas = e.target.value;
      this._sincronizarParamsAudioSistema();
    });

    document.querySelectorAll(".chip-modo").forEach((chip) => {
      chip.addEventListener("click", () => {
        document.querySelectorAll(".chip-modo").forEach((c) => c.classList.remove("activo"));
        chip.classList.add("activo");
        this.motorAudio.modoReactivo = chip.dataset.modoAudio;
        this._sincronizarParamsAudioSistema();
      });
    });

    const enlazarAjuste = (idInput, idTexto, callbackValor, formateador) => {
      const el = document.getElementById(idInput);
      const txt = document.getElementById(idTexto);
      el.addEventListener("input", () => {
        const v = Number(el.value);
        callbackValor(v);
        txt.textContent = formateador(v);
        this._sincronizarParamsAudioSistema();
      });
    };
    enlazarAjuste("sliderPuertaRuido", "valPuertaRuido", (v) => (this.motorAudio.puertaRuido = v / 100), (v) => `${v}%`);
    enlazarAjuste("sliderUmbralDisparo", "valUmbralDisparo", (v) => (this.motorAudio.umbralDisparo = v / 100), (v) => `${v}%`);
    enlazarAjuste("sliderGananciaEntrada", "valGananciaEntrada", (v) => (this.motorAudio.gananciaEntrada = v), (v) => `${v.toFixed(1)}x`);
    enlazarAjuste("sliderCaida", "valCaida", (v) => (this.motorAudio.velocidadCaida = v / 100), (v) => `${v}%`);
    enlazarAjuste("sliderCooldown", "valCooldown", (v) => (this.motorAudio.cooldownCambioMs = v), (v) => `${v} ms`);
    enlazarAjuste("sliderBrilloMin", "valBrilloMin", (v) => (this.motorAudio.brilloMinimo = v), (v) => `${v}`);

    this.dom.selectorFiltroFrecuencia.addEventListener("change", (e) => {
      this.motorAudio.filtroFrecuencia = e.target.value;
      this._sincronizarParamsAudioSistema();
    });
    this.dom.selectorCriterioDisparo.addEventListener("change", (e) => {
      this.motorAudio.criterioDisparo = e.target.value;
      this._sincronizarParamsAudioSistema();
    });
    this.dom.selectorCurvaRespuesta.addEventListener("change", (e) => {
      this.motorAudio.curvaRespuesta = e.target.value;
      this._sincronizarParamsAudioSistema();
    });
    this.dom.checkAgc.addEventListener("change", (e) => {
      this.motorAudio.agcActivo = e.target.checked;
      this._sincronizarParamsAudioSistema();
    });
    this.dom.checkInvertirReaccion.addEventListener("change", (e) => {
      this.motorAudio.invertirReaccion = e.target.checked;
      this._sincronizarParamsAudioSistema();
    });
    this.dom.checkFlashBlancoGolpe.addEventListener("change", (e) => {
      this.motorAudio.flashBlancoGolpe = e.target.checked;
      this._sincronizarParamsAudioSistema();
    });
    if (this.dom.btnAutoDj) {
      this.dom.btnAutoDj.addEventListener("click", () => {
        this.motorAudio.autoDjActivo = !this.motorAudio.autoDjActivo;
        const on = this.motorAudio.autoDjActivo;
        this.dom.btnAutoDj.classList.toggle("activo", on);
        this.dom.btnAutoDj.textContent = on ? "Auto-DJ Inteligente (14 Generos): ON" : "Auto-DJ Inteligente (14 Generos): OFF";
        if (this.dom.badgeAutoDjTiras) this.dom.badgeAutoDjTiras.classList.toggle("oculto", !on);
        if (this.dom.badgeLockAutoDj) this.dom.badgeLockAutoDj.classList.toggle("oculto", !on);
        if (this.dom.badgeRepartoAutoDj) this.dom.badgeRepartoAutoDj.classList.toggle("oculto", !on);
        if (!on) {
          this._reglasAutoDjActivas = null;
          this._ultimoAutoDjRevision = 0;
          this.motorAudio.reglasAutoDj = null;
          this.dom.badgePerfilAutoDj.textContent = "Perfil: Manual";
          this.dom.detalleAutoDj.textContent = "Control manual de modo, filtros, disparo y 6 tiras";
          this._renderizarMatriz6Tiras();
        } else {
          this.motorAudio._ultimoEvalAutoDjMs = 0;
          this.motorAudio._ultimoCambioPerfilMs = 0;
          this.motorAudio._cambioCancionPendiente = true;
          this._ultimoAutoDjRevision = 0;
          this.dom.badgePerfilAutoDj.textContent = "Perfil: Analizando...";
          if (this.dom.badgeLockAutoDj) this.dom.badgeLockAutoDj.textContent = "Escuchando...";
          this.dom.detalleAutoDj.textContent = "Detectando genero (14 perfiles) y ajustando todos los controles y las 6 tiras...";
        }
        this._sincronizarParamsAudioSistema();
      });
    }
    if (this.dom.inputAutoDjCooldownSeg) {
      this.dom.inputAutoDjCooldownSeg.addEventListener("change", (e) => {
        const seg = Math.max(6, Math.min(60, Number(e.target.value) || 18));
        e.target.value = seg;
        this.motorAudio.autoDjCooldownSeg = seg;
        this._sincronizarParamsAudioSistema();
      });
    }
    if (this.dom.checkAutoMixAudio) {
      this.dom.checkAutoMixAudio.addEventListener("change", (e) => {
        this.motorAudio.autoMixAudioActivo = e.target.checked;
        this.motorAudio._ultimoCambioAutoMixMs = performance.now();
        this._sincronizarParamsAudioSistema();
      });
    }
    if (this.dom.inputAutoMixAudioSeg) {
      this.dom.inputAutoMixAudioSeg.addEventListener("change", (e) => {
        this.motorAudio.autoMixAudioSeg = Math.max(5, Math.min(120, Number(e.target.value) || 20));
        this._sincronizarParamsAudioSistema();
      });
    }
    this.dom.btnCalibrarRuido.addEventListener("click", () => {
      if (this.audioSistemaActivo) {
        this.dom.btnCalibrarRuido.textContent = "Calibrando...";
        this._enviarWS({ accion: "audio_sistema_calibrar" });
        setTimeout(() => (this.dom.btnCalibrarRuido.textContent = "Calibrar Ruido (2s)"), 2200);
        return;
      }
      if (!this.motorAudio.activo) {
        this._mostrarToast("Activa Spotify/PC, Microfono, una pista o Musica Demo para calibrar.");
        return;
      }
      this.dom.btnCalibrarRuido.textContent = "Calibrando...";
      this.motorAudio.iniciarCalibracionRuido(2000);
    });

    // Por defecto iniciar distribución en modo personalizado por tira
    this.motorAudio.distribucionSalidas = this.dom.selectorDistribucionAudio.value || "personalizado_por_tira";

    // Botón activar matriz por tira
    this.dom.btnUsarMatrizTiras.addEventListener("click", () => {
      this.dom.selectorDistribucionAudio.value = "personalizado_por_tira";
      this.motorAudio.distribucionSalidas = "personalizado_por_tira";
      this._sincronizarParamsAudioSistema();
    });

    // Presets de combinaciones de 6 tiras (1 clic)
    document.querySelectorAll(".btn-combo-tira").forEach((btn) => {
      btn.addEventListener("click", () => this._aplicarCombo6Tiras(btn.dataset.combo));
    });

    // Edición masiva por conjunto/grupo
    this.dom.btnAplicarConjunto.addEventListener("click", () => {
      const grupoSel = document.getElementById("selectGrupoMasivo").value;
      const bandaSel = document.getElementById("selectBandaMasivo").value;
      const modoColorSel = document.getElementById("selectColorModoMasivo").value;
      const reaccionSel = document.getElementById("selectReaccionMasivo").value;

      this.reglasSalidas.forEach((r, idx) => {
        const num = idx + 1;
        const coincide =
          grupoSel === "TODAS" ||
          (grupoSel === "IMPARES" && num % 2 === 1) ||
          (grupoSel === "PARES" && num % 2 === 0) ||
          r.grupo === grupoSel;
        if (!coincide) return;
        if (bandaSel) r.banda = bandaSel;
        if (modoColorSel) r.modo_color = modoColorSel;
        if (reaccionSel) r.reaccion = reaccionSel;
      });
      this._renderizarMatriz6Tiras();
      this._persistirReglasSalidas();
    });

    // Color propio por tira (OUT 1..6) guardado en configuración al cambiar
    document.querySelectorAll(".picker-color-tira").forEach((picker) => {
      picker.addEventListener("input", (e) => {
        const idx = Number(picker.dataset.tira);
        this.coloresSalidas[idx] = e.target.value;
        if (this.reglasSalidas[idx]) this.reglasSalidas[idx].color = e.target.value;
        this._renderizarMatriz6Tiras();
      });
      picker.addEventListener("change", () => this._persistirReglasSalidas());
    });

    // Presets rápidos de audio
    const presetsAudio = {
      microfono: { puerta: 26, disparo: 48, ganancia: 1.2, caida: 78, cooldown: 320, filtro: "solo_bajos", agc: false, modo: "apagado_cambia" },
      directo: { puerta: 18, disparo: 42, ganancia: 0.9, caida: 80, cooldown: 240, filtro: "solo_bajos", agc: false, modo: "apagado_cambia" },
      fiesta: { puerta: 30, disparo: 55, ganancia: 0.85, caida: 76, cooldown: 240, filtro: "solo_bajos", agc: true, modo: "club" },
      aplausos: { puerta: 30, disparo: 52, ganancia: 1.4, caida: 75, cooldown: 450, filtro: "voz_agudos", agc: false, modo: "aplauso_switch" },
    };

    document.querySelectorAll(".btn-preset-audio").forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = presetsAudio[btn.dataset.presetAudio];
        if (!p) return;
        this.motorAudio.puertaRuido = p.puerta / 100;
        this.motorAudio.umbralDisparo = p.disparo / 100;
        this.motorAudio.gananciaEntrada = p.ganancia;
        this.motorAudio.velocidadCaida = p.caida / 100;
        this.motorAudio.cooldownCambioMs = p.cooldown;
        this.motorAudio.filtroFrecuencia = p.filtro;
        this.motorAudio.agcActivo = p.agc;
        this.motorAudio.modoReactivo = p.modo;

        document.getElementById("sliderPuertaRuido").value = p.puerta;
        document.getElementById("valPuertaRuido").textContent = `${p.puerta}%`;
        document.getElementById("sliderUmbralDisparo").value = p.disparo;
        document.getElementById("valUmbralDisparo").textContent = `${p.disparo}%`;
        document.getElementById("sliderGananciaEntrada").value = p.ganancia;
        document.getElementById("valGananciaEntrada").textContent = `${p.ganancia.toFixed(1)}x`;
        document.getElementById("sliderCaida").value = p.caida;
        document.getElementById("valCaida").textContent = `${p.caida}%`;
        document.getElementById("sliderCooldown").value = p.cooldown;
        document.getElementById("valCooldown").textContent = `${p.cooldown} ms`;
        this.dom.selectorFiltroFrecuencia.value = p.filtro;
        this.dom.checkAgc.checked = p.agc;

        document.querySelectorAll(".chip-modo").forEach((c) => {
          c.classList.toggle("activo", c.dataset.modoAudio === p.modo);
        });
        this._sincronizarParamsAudioSistema();
      });
    });

    // Configuración
    this.dom.selectTemaUI.addEventListener("change", (e) => {
      document.documentElement.setAttribute("data-tema", e.target.value);
    });
    this.dom.sliderFrecuenciaDMX.addEventListener("input", (e) => {
      this.dom.valFrecuenciaDMX.textContent = `${e.target.value} Hz`;
    });
    this.dom.btnGuardarConfig.addEventListener("click", () => this._guardarConfiguracion());
    this.dom.btnCopiarLan.addEventListener("click", () => {
      navigator.clipboard?.writeText(this.dom.textoUrlLan.textContent);
      this.dom.btnCopiarLan.textContent = "Copiado";
      setTimeout(() => (this.dom.btnCopiarLan.textContent = "Copiar URL"), 1500);
      this._mostrarToast("URL de red local copiada al portapapeles");
    });
  }

  _registrarAtajosTeclado() {
    window.addEventListener("keydown", (e) => {
      if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
      if (e.repeat) return;

      const tecla = e.key.toLowerCase();
      if (e.code === "Space") {
        e.preventDefault();
        this._enviarWS({ accion: "blackout", activo: !(this.estadoActual && this.estadoActual.blackout) });
      } else if (tecla === "f") {
        this.dom.padFlashBlanco.classList.add("activo");
        this._enviarWS({ accion: "override", tipo: "flash_blanco" });
      } else if (tecla === "s") {
        this.dom.padEstroboVivo.classList.add("activo");
        this._enviarWS({ accion: "override", tipo: "estrobo_rapido" });
      } else if (tecla === "t") {
        this._registrarTapTempo();
      } else if (["1", "2", "3", "4", "5"].includes(tecla)) {
        const escena = this.escenas[Number(tecla) - 1];
        if (escena) {
          this._detenerAudioSiActivo();
          this._enviarWS({ accion: "aplicar_escena", id: escena.id });
        }
      }
    });

    window.addEventListener("keyup", (e) => {
      const tecla = e.key.toLowerCase();
      if (tecla === "f" || tecla === "s") {
        this.dom.padFlashBlanco.classList.remove("activo");
        this.dom.padEstroboVivo.classList.remove("activo");
        this._enviarWS({ accion: "override", tipo: "ninguno" });
      }
    });
  }

  _registrarTapTempo() {
    const ahora = performance.now();
    this.dom.botonTapTempo.classList.add("pulso");
    setTimeout(() => this.dom.botonTapTempo.classList.remove("pulso"), 110);

    if (this.tiemposTap.length && ahora - this.tiemposTap[this.tiemposTap.length - 1] > 2000) {
      this.tiemposTap = [];
    }
    this.tiemposTap.push(ahora);
    if (this.tiemposTap.length > 6) this.tiemposTap.shift();

    if (this.tiemposTap.length >= 2) {
      let suma = 0;
      for (let i = 1; i < this.tiemposTap.length; i++) {
        suma += this.tiemposTap[i] - this.tiemposTap[i - 1];
      }
      const promedioMs = suma / (this.tiemposTap.length - 1);
      const bpmCalc = Math.round(Math.max(40, Math.min(220, 60000 / promedioMs)));
      this.dom.inputBpm.value = bpmCalc;
      this._enviarWS({ accion: "bpm", valor: bpmCalc });
    }
  }

  _reproducirPista(indice) {
    this.indicePistaActual = indice;
    const pista = this.listaPistas[indice];
    this.dom.elementoAudio.src = pista.url;
    this.dom.elementoAudio.volume = Number(this.dom.sliderVolumenAudio.value) / 100;
    this.dom.elementoAudio.play();
    this.motorAudio.iniciarDesdeReproductor();
    this.dom.nombrePistaActual.textContent = pista.nombre;
    this.dom.btnPlayPausa.textContent = "Pausar";
    this.dom.botonDetenerAudio.disabled = false;
    this._renderizarListaPistas();
  }

  _renderizarListaPistas() {
    this.dom.listaReproduccion.innerHTML = "";
    this.listaPistas.forEach((p, idx) => {
      const li = document.createElement("li");
      li.className = idx === this.indicePistaActual ? "activa" : "";
      li.textContent = `${idx + 1}. ${p.nombre}`;
      li.addEventListener("click", () => this._reproducirPista(idx));
      this.dom.listaReproduccion.appendChild(li);
    });
  }

  _detenerAudioSiActivo() {
    if (this.motorAudio && this.motorAudio.activo) {
      this.motorAudio.detener();
      this.dom.btnPlayPausa.textContent = "Reproducir";
      this.dom.botonDetenerAudio.disabled = true;
      if (this.dom.btnSimularMusicaDemo) {
        this.dom.btnSimularMusicaDemo.textContent = "Simular Musica Demo";
        this.dom.btnSimularMusicaDemo.classList.remove("activo");
      }
      if (this.dom.btnDefaultDemoMusica) {
        this.dom.btnDefaultDemoMusica.textContent = "Probar con Musica Demo";
        this.dom.btnDefaultDemoMusica.classList.remove("activo");
      }
    }
  }

  _alternarMusicaDemo() {
    if (this.motorAudio.modoDemoActivo) {
      this._detenerAudioSiActivo();
      this._mostrarToast("Musica Demo detenida");
    } else {
      if (this.audioSistemaActivo) {
        this._enviarWS({ accion: "audio_sistema_detener" });
        this.audioSistemaActivo = false;
      }
      const bpmActual = Number(this.dom.inputBpm.value) || 124;
      this.motorAudio.iniciarDemoSintetica(bpmActual);
      this.dom.botonDetenerAudio.disabled = false;
      if (this.dom.btnSimularMusicaDemo) {
        this.dom.btnSimularMusicaDemo.textContent = "Detener Musica Demo";
        this.dom.btnSimularMusicaDemo.classList.add("activo");
      }
      if (this.dom.btnDefaultDemoMusica) {
        this.dom.btnDefaultDemoMusica.textContent = "Detener Musica Demo";
        this.dom.btnDefaultDemoMusica.classList.add("activo");
      }
      this._mostrarToast(`Musica Demo activa (${bpmActual} BPM)`);
    }
  }

  _mostrarToast(texto) {
    if (!this.dom.toastLuzRitmo) return;
    this.dom.toastLuzRitmo.textContent = texto;
    this.dom.toastLuzRitmo.classList.remove("oculto");
    this.dom.toastLuzRitmo.classList.add("visible");
    clearTimeout(this._timerToast);
    this._timerToast = setTimeout(() => {
      this.dom.toastLuzRitmo.classList.remove("visible");
      setTimeout(() => this.dom.toastLuzRitmo.classList.add("oculto"), 220);
    }, 2600);
  }

  _activarTodasLasSalidas() {
    this.salidasActivas = [1, 2, 3, 4, 5, 6];
    document.querySelectorAll(".chip-salida").forEach((chip) => chip.classList.add("activa"));
    this._actualizarSalidasDisponiblesAutoDj();
    this._enviarWS({ accion: "salidas_activas", salidas: this.salidasActivas });
  }

  _actualizarBadgeLockAutoDj(candidato, votos, bloqueoSeg) {
    if (!this.dom.badgeLockAutoDj) return;
    this.dom.badgeLockAutoDj.classList.remove("oculto");
    if (candidato && votos > 0) {
      this.dom.badgeLockAutoDj.textContent = `Confirmando: ${candidato} (${votos}/3)`;
    } else if (bloqueoSeg > 0) {
      this.dom.badgeLockAutoDj.textContent = `Estable (${bloqueoSeg}s)`;
    } else {
      this.dom.badgeLockAutoDj.textContent = "Listo para cambio";
    }
  }

  _sincronizarUiDesdeAutoDj(est, revision) {
    if (!est || revision === this._ultimoAutoDjRevision) return;
    this._ultimoAutoDjRevision = revision;

    if (est.modo_reactivo) {
      this.motorAudio.modoReactivo = est.modo_reactivo;
      this._resaltarModoAudioActivo(est.modo_reactivo);
    }
    if (est.paleta_activa) {
      this.motorAudio.paletaActiva = est.paleta_activa;
      this.dom.selectorPaletaAudio.value = est.paleta_activa;
    }
    if (est.filtro_frecuencia) {
      this.motorAudio.filtroFrecuencia = est.filtro_frecuencia;
      this.dom.selectorFiltroFrecuencia.value = est.filtro_frecuencia;
    }
    if (est.criterio_disparo) {
      this.motorAudio.criterioDisparo = est.criterio_disparo;
      this.dom.selectorCriterioDisparo.value = est.criterio_disparo;
    }
    if (est.curva_respuesta) {
      this.motorAudio.curvaRespuesta = est.curva_respuesta;
      this.dom.selectorCurvaRespuesta.value = est.curva_respuesta;
    }
    if (est.distribucion_salidas) {
      this.motorAudio.distribucionSalidas = est.distribucion_salidas;
      this.dom.selectorDistribucionAudio.value = est.distribucion_salidas;
    }
    if (typeof est.umbral_disparo === "number") {
      const pct = Math.round(est.umbral_disparo * 100);
      this.motorAudio.umbralDisparo = est.umbral_disparo;
      const el = document.getElementById("sliderUmbralDisparo");
      const txt = document.getElementById("valUmbralDisparo");
      if (el) el.value = pct;
      if (txt) txt.textContent = `${pct}%`;
    }
    if (typeof est.velocidad_caida === "number") {
      const pct = Math.round(est.velocidad_caida * 100);
      this.motorAudio.velocidadCaida = est.velocidad_caida;
      const el = document.getElementById("sliderCaida");
      const txt = document.getElementById("valCaida");
      if (el) el.value = pct;
      if (txt) txt.textContent = `${pct}%`;
    }
    if (typeof est.cooldown_cambio_ms === "number") {
      this.motorAudio.cooldownCambioMs = est.cooldown_cambio_ms;
      const el = document.getElementById("sliderCooldown");
      const txt = document.getElementById("valCooldown");
      if (el) el.value = est.cooldown_cambio_ms;
      if (txt) txt.textContent = `${est.cooldown_cambio_ms} ms`;
    }
    if (typeof est.brillo_minimo === "number") {
      this.motorAudio.brilloMinimo = est.brillo_minimo;
      const el = document.getElementById("sliderBrilloMin");
      const txt = document.getElementById("valBrilloMin");
      if (el) el.value = est.brillo_minimo;
      if (txt) txt.textContent = `${est.brillo_minimo}`;
    }
    if (typeof est.agc_activo === "boolean") {
      this.motorAudio.agcActivo = est.agc_activo;
      this.dom.checkAgc.checked = est.agc_activo;
    }
    if (typeof est.invertir_reaccion === "boolean") {
      this.motorAudio.invertirReaccion = est.invertir_reaccion;
      this.dom.checkInvertirReaccion.checked = est.invertir_reaccion;
    }
    if (typeof est.flash_blanco_golpe === "boolean") {
      this.motorAudio.flashBlancoGolpe = est.flash_blanco_golpe;
      this.dom.checkFlashBlancoGolpe.checked = est.flash_blanco_golpe;
    }
    if (Array.isArray(est.reglas_salidas) && est.reglas_salidas.length === 6) {
      this._reglasAutoDjActivas = est.reglas_salidas;
      if (this.dom.badgeAutoDjTiras) this.dom.badgeAutoDjTiras.classList.remove("oculto");
      this._renderizarMatriz6Tiras();
    }
  }

  _restaurarValoresDefault() {
    document.querySelectorAll(".tarjeta-default").forEach((c) => c.classList.remove("activo"));
    this._activarTodasLasSalidas();

    // Globales, efectos, MIX y combinador
    this.dom.sliderMaestro.value = 100;
    this.dom.textoMaestro.textContent = "100%";
    this.dom.inputBpm.value = 120;
    this.dom.sliderVelocidadEfecto.value = 50;
    this.dom.textoVelocidadEfecto.textContent = "50%";
    this.dom.colorEfectoPrimario.value = "#ff0066";
    this.dom.colorEfectoSecundario.value = "#0088ff";
    if (this.dom.selectEfectoSecundario) this.dom.selectEfectoSecundario.value = "ninguno";
    if (this.dom.selectModoMezcla) this.dom.selectModoMezcla.value = "maximo";
    if (this.dom.sliderIntensidadCapa2) {
      this.dom.sliderIntensidadCapa2.value = 60;
      if (this.dom.valIntensidadCapa2) this.dom.valIntensidadCapa2.textContent = "60%";
    }
    if (this.dom.inputMixIntervalo) this.dom.inputMixIntervalo.value = 15;
    if (this.dom.selectMixCategoria) this.dom.selectMixCategoria.value = "todos";

    this._enviarWS({ accion: "blackout", activo: false });
    this._enviarWS({ accion: "maestro", valor: 100 });
    this._enviarWS({ accion: "bpm", valor: 120 });
    this._enviarWS({ accion: "mix_efectos", activo: false, intervalo_seg: 15, categoria: "todos" });
    this._enviarWS({
      accion: "efecto",
      nombre: "ninguno",
      velocidad: 50,
      salidas: [1, 2, 3, 4, 5, 6],
      color_primario: "#ff0066",
      color_secundario: "#0088ff",
      efecto_secundario: "ninguno",
      modo_mezcla: "maximo",
      intensidad_secundario: 60,
    });

    // Audio DSP y modos a valores de fabrica equilibrados
    this._reglasAutoDjActivas = null;
    this._ultimoAutoDjRevision = 0;
    this.motorAudio.reglasAutoDj = null;
    this.motorAudio.autoDjActivo = false;
    this.motorAudio.autoMixAudioActivo = false;
    this.motorAudio.autoMixAudioSeg = 20;
    this.motorAudio.modoReactivo = "apagado_cambia";
    this.motorAudio.paletaActiva = "neon";
    this.motorAudio.coloresPersonalizados = ["#ff0055", "#00e5a0", "#0077ff"];
    this.motorAudio.distribucionSalidas = "personalizado_por_tira";
    this.motorAudio.puertaRuido = 0.22;
    this.motorAudio.umbralDisparo = 0.45;
    this.motorAudio.gananciaEntrada = 0.9;
    this.motorAudio.filtroFrecuencia = "solo_bajos";
    this.motorAudio.velocidadCaida = 0.80;
    this.motorAudio.cooldownCambioMs = 260;
    this.motorAudio.brilloMinimo = 0;
    this.motorAudio.agcActivo = false;
    this.motorAudio.criterioDisparo = "golpe_beat";
    this.motorAudio.curvaRespuesta = "dinamica";
    this.motorAudio.invertirReaccion = false;
    this.motorAudio.flashBlancoGolpe = false;

    this._resaltarModoAudioActivo("apagado_cambia");
    this.dom.selectorPaletaAudio.value = "neon";
    this.dom.cajaColoresPersonalizados.classList.add("oculto");
    this.dom.selectorFiltroFrecuencia.value = "solo_bajos";
    this.dom.selectorCriterioDisparo.value = "golpe_beat";
    this.dom.selectorCurvaRespuesta.value = "dinamica";
    this.dom.selectorDistribucionAudio.value = "personalizado_por_tira";
    this.dom.checkAgc.checked = false;
    this.dom.checkInvertirReaccion.checked = false;
    this.dom.checkFlashBlancoGolpe.checked = false;
    if (this.dom.checkAutoMixAudio) this.dom.checkAutoMixAudio.checked = false;
    if (this.dom.inputAutoMixAudioSeg) this.dom.inputAutoMixAudioSeg.value = 20;
    if (this.dom.btnAutoDj) {
      this.dom.btnAutoDj.classList.remove("activo");
      this.dom.btnAutoDj.textContent = "Auto-DJ Inteligente (14 Generos): OFF";
    }
    if (this.dom.inputAutoDjCooldownSeg) {
      this.dom.inputAutoDjCooldownSeg.value = 18;
      this.motorAudio.autoDjCooldownSeg = 18;
    }
    if (this.dom.badgeLockAutoDj) this.dom.badgeLockAutoDj.classList.add("oculto");
    if (this.dom.badgeRepartoAutoDj) this.dom.badgeRepartoAutoDj.classList.add("oculto");
    if (this.dom.badgePerfilAutoDj) this.dom.badgePerfilAutoDj.textContent = "Perfil: Manual";
    if (this.dom.detalleAutoDj) this.dom.detalleAutoDj.textContent = "Valores default de fabrica restaurados";
    if (this.dom.badgeAutoDjTiras) this.dom.badgeAutoDjTiras.classList.add("oculto");

    const setS = (idIn, idTxt, v, t) => {
      const e = document.getElementById(idIn);
      const tx = document.getElementById(idTxt);
      if (e) e.value = v;
      if (tx) tx.textContent = t;
    };
    setS("sliderPuertaRuido", "valPuertaRuido", 22, "22%");
    setS("sliderUmbralDisparo", "valUmbralDisparo", 45, "45%");
    setS("sliderGananciaEntrada", "valGananciaEntrada", 0.9, "0.9x");
    setS("sliderCaida", "valCaida", 80, "80%");
    setS("sliderCooldown", "valCooldown", 260, "260 ms");
    setS("sliderBrilloMin", "valBrilloMin", 0, "0");

    // Restaurar las 6 tiras individuales a su configuracion base limpia
    this.coloresSalidas = ["#ff0033", "#0066ff", "#00ff66", "#ffaa00", "#cc00ff", "#00ffff"];
    this.reglasSalidas = [
      { salida: 1, activa: true, grupo: "A", color: "#ff0033", blanco: 0, modo_color: "color_fijo", banda: "bajos", reaccion: "apagado_enciende", min_brillo: 0, max_brillo: 100, ganancia: 1.0 },
      { salida: 2, activa: true, grupo: "A", color: "#0066ff", blanco: 0, modo_color: "color_fijo", banda: "bajos", reaccion: "pulso_golpe", min_brillo: 0, max_brillo: 100, ganancia: 1.0 },
      { salida: 3, activa: true, grupo: "B", color: "#00ff66", blanco: 0, modo_color: "color_fijo", banda: "medios", reaccion: "apagado_enciende", min_brillo: 0, max_brillo: 100, ganancia: 1.0 },
      { salida: 4, activa: true, grupo: "B", color: "#ffaa00", blanco: 0, modo_color: "color_fijo", banda: "medios", reaccion: "apagado_enciende", min_brillo: 0, max_brillo: 100, ganancia: 1.0 },
      { salida: 5, activa: true, grupo: "C", color: "#cc00ff", blanco: 0, modo_color: "color_fijo", banda: "agudos", reaccion: "apagado_enciende", min_brillo: 0, max_brillo: 100, ganancia: 1.0 },
      { salida: 6, activa: true, grupo: "C", color: "#00ffff", blanco: 0, modo_color: "color_fijo", banda: "agudos", reaccion: "pulso_golpe", min_brillo: 0, max_brillo: 100, ganancia: 1.0 },
    ];
    this._renderizarMatriz6Tiras();
    this._persistirReglasSalidas();
    this._sincronizarParamsAudioSistema();
    this._mostrarToast("Todo restaurado a valores Default de fabrica");
  }

  _aplicarModoDefault(idModo) {
    document.querySelectorAll(".tarjeta-default").forEach((c) => {
      c.classList.toggle("activo", c.dataset.defaultModo === idModo);
    });
    this._activarTodasLasSalidas();

    const aplicarSinMusica = (cfg) => {
      this._detenerAudioSiActivo();
      if (this.audioSistemaActivo) {
        this._enviarWS({ accion: "audio_sistema_detener" });
        this.audioSistemaActivo = false;
      }
      this._enviarWS({ accion: "blackout", activo: false });
      if (cfg.maestro !== undefined) {
        this.dom.sliderMaestro.value = cfg.maestro;
        this.dom.textoMaestro.textContent = `${cfg.maestro}%`;
        this._enviarWS({ accion: "maestro", valor: cfg.maestro });
      }
      if (cfg.canalesUniformes) {
        const [r, g, b, w] = cfg.canalesUniformes;
        const mapa = {};
        for (let s = 0; s < 6; s++) {
          mapa[s * 4 + 1] = r;
          mapa[s * 4 + 2] = g;
          mapa[s * 4 + 3] = b;
          mapa[s * 4 + 4] = w;
        }
        this._enviarWS({ accion: "mix_efectos", activo: false });
        this._enviarWS({ accion: "canales_multiples", canales: mapa });
      } else {
        this.dom.sliderVelocidadEfecto.value = cfg.velocidad;
        this.dom.textoVelocidadEfecto.textContent = `${cfg.velocidad}%`;
        if (cfg.primario) this.dom.colorEfectoPrimario.value = cfg.primario;
        if (cfg.secundario) this.dom.colorEfectoSecundario.value = cfg.secundario;
        if (this.dom.selectEfectoSecundario) this.dom.selectEfectoSecundario.value = cfg.capa2 || "ninguno";
        if (this.dom.selectModoMezcla) this.dom.selectModoMezcla.value = cfg.mezcla || "maximo";
        if (this.dom.sliderIntensidadCapa2) {
          this.dom.sliderIntensidadCapa2.value = cfg.intensidad2 ?? 55;
          if (this.dom.valIntensidadCapa2) this.dom.valIntensidadCapa2.textContent = `${cfg.intensidad2 ?? 55}%`;
        }
        this._enviarWS({
          accion: "efecto",
          nombre: cfg.efecto,
          velocidad: cfg.velocidad,
          salidas: [1, 2, 3, 4, 5, 6],
          color_primario: cfg.primario || this.dom.colorEfectoPrimario.value,
          color_secundario: cfg.secundario || this.dom.colorEfectoSecundario.value,
          efecto_secundario: cfg.capa2 || "ninguno",
          modo_mezcla: cfg.mezcla || "maximo",
          intensidad_secundario: cfg.intensidad2 ?? 55,
        });
        this._enviarWS({
          accion: "mix_efectos",
          activo: Boolean(cfg.mix),
          intervalo_seg: cfg.mixSeg || 12,
          categoria: cfg.mixCat || "fiesta",
        });
      }
      this._mostrarToast(`Modo aplicado: ${cfg.titulo}`);
    };

    const aplicarConMusica = (cfg) => {
      this._enviarWS({ accion: "blackout", activo: false });
      this._enviarWS({ accion: "maestro", valor: cfg.maestro ?? 100 });
      this._enviarWS({ accion: "mix_efectos", activo: false });

      this.motorAudio.modoReactivo = cfg.modo;
      this.motorAudio.paletaActiva = cfg.paleta;
      this.motorAudio.filtroFrecuencia = cfg.filtro || "solo_bajos";
      this.motorAudio.criterioDisparo = cfg.criterio || "golpe_beat";
      this.motorAudio.curvaRespuesta = cfg.curva || "dinamica";
      this.motorAudio.velocidadCaida = (cfg.caida ?? 80) / 100;
      this.motorAudio.brilloMinimo = cfg.brilloMin ?? 0;
      this.motorAudio.gananciaEntrada = cfg.ganancia ?? 0.95;
      this.motorAudio.puertaRuido = (cfg.puerta ?? 18) / 100;
      this.motorAudio.umbralDisparo = (cfg.umbral ?? 42) / 100;
      this.motorAudio.agcActivo = Boolean(cfg.agc);
      this.motorAudio.invertirReaccion = Boolean(cfg.invertir);
      this.motorAudio.flashBlancoGolpe = Boolean(cfg.flashBlanco);
      this.motorAudio.autoDjActivo = Boolean(cfg.autoDj);
      this.motorAudio.distribucionSalidas = cfg.distribucion || "uniforme";
      this._ultimoAutoDjRevision = 0;
      if (this.motorAudio.autoDjActivo) {
        this.motorAudio._ultimoEvalAutoDjMs = 0;
        if (this.dom.badgeAutoDjTiras) this.dom.badgeAutoDjTiras.classList.remove("oculto");
      } else {
        this._reglasAutoDjActivas = null;
        this.motorAudio.reglasAutoDj = null;
        if (this.dom.badgeAutoDjTiras) this.dom.badgeAutoDjTiras.classList.add("oculto");
      }

      this._resaltarModoAudioActivo(cfg.modo);
      this.dom.selectorPaletaAudio.value = cfg.paleta;
      this.dom.selectorFiltroFrecuencia.value = this.motorAudio.filtroFrecuencia;
      this.dom.selectorCriterioDisparo.value = this.motorAudio.criterioDisparo;
      this.dom.selectorCurvaRespuesta.value = this.motorAudio.curvaRespuesta;
      this.dom.selectorDistribucionAudio.value = this.motorAudio.distribucionSalidas;
      this.dom.checkAgc.checked = this.motorAudio.agcActivo;
      this.dom.checkInvertirReaccion.checked = this.motorAudio.invertirReaccion;
      this.dom.checkFlashBlancoGolpe.checked = this.motorAudio.flashBlancoGolpe;
      if (this.dom.btnAutoDj) {
        this.dom.btnAutoDj.classList.toggle("activo", this.motorAudio.autoDjActivo);
        this.dom.btnAutoDj.textContent = this.motorAudio.autoDjActivo
          ? "Auto-DJ Inteligente (14 Generos): ON"
          : "Auto-DJ Inteligente (14 Generos): OFF";
      }
      if (this.dom.badgeLockAutoDj) {
        this.dom.badgeLockAutoDj.classList.toggle("oculto", !this.motorAudio.autoDjActivo);
        if (this.motorAudio.autoDjActivo) this.dom.badgeLockAutoDj.textContent = "Escuchando...";
      }
      const syncSlider = (idIn, idTxt, val, txt) => {
        const el = document.getElementById(idIn);
        const t = document.getElementById(idTxt);
        if (el) el.value = val;
        if (t) t.textContent = txt;
      };
      syncSlider("sliderCaida", "valCaida", cfg.caida ?? 80, `${cfg.caida ?? 80}%`);
      syncSlider("sliderBrilloMin", "valBrilloMin", cfg.brilloMin ?? 0, `${cfg.brilloMin ?? 0}`);
      syncSlider("sliderGananciaEntrada", "valGananciaEntrada", cfg.ganancia ?? 0.95, `${(cfg.ganancia ?? 0.95).toFixed(1)}x`);
      syncSlider("sliderPuertaRuido", "valPuertaRuido", cfg.puerta ?? 18, `${cfg.puerta ?? 18}%`);
      syncSlider("sliderUmbralDisparo", "valUmbralDisparo", cfg.umbral ?? 42, `${cfg.umbral ?? 42}%`);

      if (cfg.comboTiras) {
        this._aplicarCombo6Tiras(cfg.comboTiras);
      } else {
        this._sincronizarParamsAudioSistema();
      }

      if (!this.audioSistemaActivo && !this.motorAudio.activo) {
        if (this.modoPruebaLocal) {
          this._alternarMusicaDemo();
          this._mostrarToast(`${cfg.titulo} listo con Musica Demo`);
        } else {
          this._mostrarToast(`${cfg.titulo} configurado — pulsa Escuchar Spotify/PC o Musica Demo`);
        }
      } else {
        this._mostrarToast(`Perfil musical aplicado: ${cfg.titulo}`);
      }
    };

    const sinMusica = {
      gamer_cyberpunk: { titulo: "Gamer / Cyberpunk RGB", efecto: "cascada_colores", capa2: "estrella_centelleo", mezcla: "maximo", intensidad2: 65, velocidad: 52, primario: "#ff0088", secundario: "#00d4ff", maestro: 95 },
      cine_relax: { titulo: "Cine / Relax Calido", efecto: "vela_calida", capa2: "ninguno", velocidad: 28, maestro: 70 },
      trabajo_blanco: { titulo: "Lectura / Estudio Blanco", canalesUniformes: [40, 30, 10, 235], maestro: 90 },
      aurora_nocturna: { titulo: "Aurora / Chill Nocturno", efecto: "aurora", capa2: "respiracion_desfasada", mezcla: "promedio", intensidad2: 50, velocidad: 34, maestro: 80 },
      atardecer_lounge: { titulo: "Atardecer / Lounge", efecto: "ola_calida_fria", capa2: "ninguno", velocidad: 36, primario: "#ff4d00", secundario: "#7b2cff", maestro: 85 },
      fiesta_auto_mix: { titulo: "Fiesta Automatica (MIX)", efecto: "discoteca", capa2: "estrella_centelleo", mezcla: "maximo", intensidad2: 55, velocidad: 68, maestro: 100, mix: true, mixSeg: 12, mixCat: "fiesta" },
    };

    const conMusica = {
      musica_auto_dj: { titulo: "Auto-DJ Inteligente Total", modo: "apagado_cambia", paleta: "neon", filtro: "musical", criterio: "golpe_beat", curva: "dinamica", agc: true, autoDj: true, distribucion: "uniforme", caida: 80 },
      musica_fiesta_antro: { titulo: "Fiesta / Antro Multibanda", modo: "club", paleta: "neon", filtro: "solo_bajos", criterio: "golpe_beat", curva: "agresiva", flashBlanco: true, agc: true, distribucion: "personalizado_por_tira", comboTiras: "fiesta_multibanda", caida: 75 },
      musica_ecualizador_6: { titulo: "Ecualizador 6 Tiras", modo: "apagado_cambia", paleta: "arcoiris", filtro: "musical", criterio: "flujo_espectral", curva: "dinamica", distribucion: "personalizado_por_tira", comboTiras: "ecualizador6_dinamico", caida: 78 },
      musica_electronica_club: { titulo: "Electronica / Sidechain", modo: "sidechain_inverso", paleta: "vaporwave", filtro: "solo_bajos", criterio: "cada_2_golpes", curva: "dinamica", flashBlanco: true, distribucion: "personalizado_por_tira", comboTiras: "club_sidechain", caida: 78 },
      musica_chill_lofi: { titulo: "Chill / Lo-Fi Suave", modo: "aurora_musical", paleta: "oceano", filtro: "musical", criterio: "cambio_brillo", curva: "logaritmica", brilloMin: 20, caida: 90, distribucion: "uniforme" },
      musica_timbre_espectral: { titulo: "Melodico / Timbre y Notas", modo: "timbre_color", paleta: "tropical", filtro: "musical", criterio: "flujo_espectral", curva: "dinamica", distribucion: "personalizado_por_tira", comboTiras: "timbre_arcoiris_6", caida: 82 },
    };

    if (sinMusica[idModo]) aplicarSinMusica(sinMusica[idModo]);
    else if (conMusica[idModo]) aplicarConMusica(conMusica[idModo]);
  }

  _actualizarSalidasDisponiblesAutoDj() {
    if (!this.motorAudio) return;
    const disp = [];
    for (let i = 0; i < 6; i++) {
      const s = i + 1;
      const r = this.reglasSalidas[i];
      if (this.salidasActivas.includes(s) && (!r || r.activa !== false)) {
        disp.push(s);
      }
    }
    this.motorAudio.salidasDisponibles = disp.length ? disp : [1];
  }

  _alternarSalidaActiva(numeroSalida) {
    if (this.salidasActivas.includes(numeroSalida)) {
      if (this.salidasActivas.length > 1) {
        this.salidasActivas = this.salidasActivas.filter((s) => s !== numeroSalida);
      }
    } else {
      this.salidasActivas.push(numeroSalida);
      this.salidasActivas.sort((a, b) => a - b);
    }

    document.querySelectorAll(".chip-salida").forEach((chip) => {
      chip.classList.toggle("activa", this.salidasActivas.includes(Number(chip.dataset.salida)));
    });
    this._actualizarSalidasDisponiblesAutoDj();
    this._enviarWS({ accion: "salidas_activas", salidas: this.salidasActivas });
  }

  _conectarWebSocket() {
    const protocolo = location.protocol === "https:" ? "wss:" : "ws:";
    this.socket = new WebSocket(`${protocolo}//${location.host}/ws/dmx`);

    this.socket.onmessage = (evento) => {
      const msg = JSON.parse(evento.data);
      if (msg.tipo === "trama_vivo") {
        this._actualizarPreview6Tiras(msg.c);
      } else if (msg.tipo === "estado") {
        this._aplicarEstadoServidor(msg.datos);
      } else if (msg.tipo === "telemetria_audio") {
        this._pintarTelemetriaAudioSistema(msg.datos);
      }
    };

    this.socket.onclose = () => {
      this.dom.puntoHardware.className = "punto-estado error";
      this.dom.textoHardware.textContent = "Servidor desconectado";
      if (this.dom.bannerDesconexion) {
        this.dom.bannerDesconexion.classList.remove("oculto");
        this.dom.tituloBannerDesconexion.textContent = "Servidor local desconectado";
        this.dom.detalleBannerDesconexion.textContent =
          "Verifica que LuzRitmo siga abierto. Reintentando conexion automaticamente...";
      }
      setTimeout(() => this._conectarWebSocket(), 2000);
    };
  }

  _enviarWS(objeto) {
    if (this.socket && this.socket.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify(objeto));
    }
  }

  _obtenerParametrosAudioActuales() {
    return {
      modo_reactivo: this.motorAudio.modoReactivo,
      paleta_activa: this.motorAudio.paletaActiva,
      colores_personalizados: this.motorAudio.coloresPersonalizados,
      distribucion_salidas: this.motorAudio.distribucionSalidas,
      puerta_ruido: this.motorAudio.puertaRuido,
      umbral_disparo: this.motorAudio.umbralDisparo,
      ganancia_entrada: this.motorAudio.gananciaEntrada,
      filtro_frecuencia: this.motorAudio.filtroFrecuencia,
      velocidad_caida: this.motorAudio.velocidadCaida,
      cooldown_cambio_ms: this.motorAudio.cooldownCambioMs,
      brillo_minimo: this.motorAudio.brilloMinimo,
      agc_activo: this.motorAudio.agcActivo,
      criterio_disparo: this.motorAudio.criterioDisparo,
      curva_respuesta: this.motorAudio.curvaRespuesta,
      invertir_reaccion: this.motorAudio.invertirReaccion,
      flash_blanco_golpe: this.motorAudio.flashBlancoGolpe,
      auto_dj_activo: this.motorAudio.autoDjActivo,
      auto_dj_cooldown_seg: this.motorAudio.autoDjCooldownSeg,
      auto_mix_audio_activo: this.motorAudio.autoMixAudioActivo,
      auto_mix_audio_seg: this.motorAudio.autoMixAudioSeg,
    };
  }

  _sincronizarParamsAudioSistema() {
    if (this.audioSistemaActivo) {
      this._enviarWS({
        accion: "audio_sistema_params",
        params: this._obtenerParametrosAudioActuales(),
      });
    }
  }

  _pintarTelemetriaAudioSistema(t) {
    if (!t || !t.activo) return;
    this.dom.barraBajos.style.width = `${Math.round((t.bajos || 0) * 100)}%`;
    this.dom.barraMedios.style.width = `${Math.round((t.medios || 0) * 100)}%`;
    this.dom.barraAgudos.style.width = `${Math.round((t.agudos || 0) * 100)}%`;
    if (this.dom.barraVoz) this.dom.barraVoz.style.width = `${Math.round((t.presencia_vocal || 0) * 100)}%`;
    if (this.dom.indicadorVoz) {
      this.dom.indicadorVoz.classList.toggle("activa-voz", Boolean(t.voz_activa));
    }
    if (this.dom.barraFlujo) this.dom.barraFlujo.style.width = `${Math.round((t.flujo_espectral || 0) * 100)}%`;
    if (this.dom.barraCentroide) this.dom.barraCentroide.style.width = `${Math.round((t.centroide_espectral || 0) * 100)}%`;
    if (this.dom.badgeBpmAudio && t.bpm_estimado) {
      this.dom.badgeBpmAudio.textContent = `${Math.round(t.bpm_estimado)} BPM`;
    }
    if (t.auto_dj_activo && this.dom.badgePerfilAutoDj) {
      this.dom.badgePerfilAutoDj.textContent = `Perfil: ${t.auto_dj_perfil || "Analizando..."}`;
      if (this.dom.badgeRepartoAutoDj && t.auto_dj_reparto) {
        this.dom.badgeRepartoAutoDj.classList.remove("oculto");
        this.dom.badgeRepartoAutoDj.textContent = t.auto_dj_reparto;
      }
      if (this.dom.detalleAutoDj) this.dom.detalleAutoDj.textContent = t.auto_dj_detalle || "";
      this._actualizarBadgeLockAutoDj(t.auto_dj_candidato, t.auto_dj_votos, t.auto_dj_bloqueo_seg);
      if (t.auto_dj_estado && t.auto_dj_revision) {
        this._sincronizarUiDesdeAutoDj(t.auto_dj_estado, t.auto_dj_revision);
      } else {
        this._resaltarModoAudioActivo(t.modo_actual);
      }
    } else if (t.modo_actual && this.motorAudio.autoMixAudioActivo) {
      this._resaltarModoAudioActivo(t.modo_actual);
    }
    this.dom.indicadorPuerta.textContent = t.puerta_abierta ? (t.es_drop ? "DROP" : "SONIDO") : "SILENCIO";
    this.dom.indicadorPuerta.classList.toggle("abierta", Boolean(t.puerta_abierta));
    if (t.es_golpe) {
      this.dom.indicadorBeat.classList.add("golpe");
      setTimeout(() => this.dom.indicadorBeat.classList.remove("golpe"), 100);
    }

    // Dibujar las 64 barras WASAPI en el canvas
    const canvas = this.dom.canvasEspectro;
    const ctx = canvas.getContext("2d");
    const ancho = canvas.width;
    const alto = canvas.height;
    ctx.fillStyle = t.es_golpe ? "rgba(26, 42, 62, 0.9)" : "rgba(10, 12, 19, 0.88)";
    ctx.fillRect(0, 0, ancho, alto);

    const barras = t.barras || [];
    const anchoBarra = (ancho - 26) / 64;
    for (let i = 0; i < 64; i++) {
      const val = barras[i] || 0;
      const h = (val / 255) * (alto - 10);
      let color = "#3b8eff";
      if (i < 10) color = "#ff4466";
      else if (i < 30) color = "#2be38a";
      ctx.fillStyle = color;
      ctx.fillRect(i * anchoBarra + 1, alto - h, anchoBarra - 2, h);
    }

    const xNivel = ancho - 18;
    ctx.fillStyle = "#181d2e";
    ctx.fillRect(xNivel, 4, 14, alto - 8);
    const altoNivel = Math.min(1, t.nivel || 0) * (alto - 8);
    ctx.fillStyle = t.puerta_abierta ? (t.es_golpe ? "#00ffaa" : "#4f7cff") : "#555e7a";
    ctx.fillRect(xNivel, alto - 4 - altoNivel, 14, altoNivel);

    const yPuerta = alto - Math.min(0.98, t.puerta_ruido || 0) * alto;
    const yDisparo = alto - Math.min(0.98, t.umbral_disparo || 0) * alto;
    ctx.save();
    ctx.setLineDash([5, 4]);
    ctx.strokeStyle = "#f59e0b";
    ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(0, yPuerta); ctx.lineTo(ancho, yPuerta); ctx.stroke();
    ctx.strokeStyle = "#00e5a0";
    ctx.beginPath(); ctx.moveTo(0, yDisparo); ctx.lineTo(ancho, yDisparo); ctx.stroke();
    ctx.restore();
    ctx.font = "10px Consolas, monospace";
    ctx.fillStyle = "#f59e0b";
    ctx.fillText(`RUIDO ${Math.round((t.puerta_ruido || 0) * 100)}%`, 6, Math.max(12, yPuerta - 3));
    ctx.fillStyle = "#00e5a0";
    ctx.fillText(`GOLPE ${Math.round((t.umbral_disparo || 0) * 100)}%`, 95, Math.max(12, yDisparo - 3));
  }

  _aplicarEstadoServidor(estado) {
    this.estadoActual = estado;
    this.audioSistemaActivo = Boolean(estado.audio_sistema_activo);
    if (this.audioSistemaActivo) {
      this.dom.botonDetenerAudio.disabled = false;
      this.dom.botonAudioSistema.textContent = "Escuchando Spotify / PC (Activo)";
      this.dom.botonAudioSistema.classList.add("activo-audio");
    } else {
      this.dom.botonAudioSistema.textContent = "Spotify / YouTube / PC (1 Clic)";
      this.dom.botonAudioSistema.classList.remove("activo-audio");
    }

    this.modoPruebaLocal = Boolean(estado.modo_prueba);
    this._aplicarModoPruebaUI(this.modoPruebaLocal);

    if (estado.hardware.conectado) {
      this.dom.puntoHardware.className = "punto-estado conectado";
      this.dom.textoHardware.textContent = "uDMX Conectado";
      if (this.dom.bannerDesconexion) this.dom.bannerDesconexion.classList.add("oculto");
    } else if (this.modoPruebaLocal) {
      this.dom.puntoHardware.className = "punto-estado prueba";
      this.dom.textoHardware.textContent = "Modo Prueba (Simulador)";
      if (this.dom.bannerDesconexion) this.dom.bannerDesconexion.classList.add("oculto");
    } else {
      this.dom.puntoHardware.className = "punto-estado error";
      this.dom.textoHardware.textContent = "uDMX Sin conexion";
      if (this.dom.bannerDesconexion) {
        this.dom.bannerDesconexion.classList.remove("oculto");
        this.dom.tituloBannerDesconexion.textContent = "Adaptador uDMX sin conexion";
        this.dom.detalleBannerDesconexion.textContent =
          estado.hardware.ultimo_error ||
          "Conecta el adaptador USB uDMX y presiona Reintentar. Puedes activar el Modo Prueba para ver las luces simuladas en vivo.";
      }
    }

    if (this.dom.btnMixEfectos) {
      const mixOn = Boolean(estado.mix_efectos_activo);
      this.dom.btnMixEfectos.classList.toggle("activo", mixOn);
      this.dom.btnMixEfectos.textContent = mixOn ? "MIX Automatico: ON" : "MIX Automatico: OFF";
      if (this.dom.badgeMixEstado) {
        this.dom.badgeMixEstado.textContent = mixOn
          ? `Activo: ${estado.efecto} (${estado.mix_segundos_restantes || 0}s)`
          : "En espera";
      }
    }
    if (this.dom.selectEfectoSecundario && document.activeElement !== this.dom.selectEfectoSecundario && estado.efecto_secundario) {
      this.dom.selectEfectoSecundario.value = estado.efecto_secundario;
    }
    if (this.dom.selectModoMezcla && document.activeElement !== this.dom.selectModoMezcla && estado.modo_mezcla_efectos) {
      this.dom.selectModoMezcla.value = estado.modo_mezcla_efectos;
    }

    this.dom.subtituloSistema.textContent = `Decodificador 24CH (A001) • uDMX ${estado.frecuencia_hz}Hz`;
    this.dom.sliderMaestro.value = estado.atenuador_maestro;
    this.dom.textoMaestro.textContent = `${estado.atenuador_maestro}%`;
    this.dom.botonBlackout.classList.toggle("activo", estado.blackout);
    if (document.activeElement !== this.dom.inputBpm) {
      this.dom.inputBpm.value = Math.round(estado.bpm || 120);
    }

    let etiquetaModo = `MODO: ${estado.modo.toUpperCase()}`;
    if (estado.modo === "efecto") {
      etiquetaModo += ` (${estado.efecto.toUpperCase()}`;
      if (estado.efecto_secundario && estado.efecto_secundario !== "ninguno") {
        etiquetaModo += ` + ${estado.efecto_secundario.toUpperCase()}`;
      }
      if (estado.mix_efectos_activo) etiquetaModo += " | MIX";
      etiquetaModo += ")";
    }
    if (estado.modo === "secuencia") etiquetaModo += ` (PASO ${estado.indice_paso_secuencia + 1})`;
    this.dom.badgeModo.textContent = etiquetaModo;
    if (this.dom.estadoSimuladorTexto) {
      this.dom.estadoSimuladorTexto.textContent = `${etiquetaModo} | Maestro ${estado.atenuador_maestro}%`;
    }

    this.dom.gridEfectos.querySelectorAll(".tarjeta-efecto").forEach((b) => {
      b.classList.toggle("activo", b.dataset.efecto === estado.efecto && estado.modo === "efecto");
    });

    this.dom.listaSecuencias.querySelectorAll(".tarjeta-secuencia").forEach((card) => {
      card.classList.toggle("activa", card.dataset.id === estado.secuencia_activa_id && estado.modo === "secuencia");
    });

    estado.canales_manuales.forEach((val, idx) => {
      if (this.faders24[idx]) {
        this.faders24[idx].value = val;
        this.valores24[idx].textContent = val;
      }
    });

    if (estado.configuracion && !this._configPintada) {
      this._aplicarConfiguracionUI(estado.configuracion);
      this._configPintada = true;
    }

    this._sincronizarFadersRGBW();
    this._actualizarPreview6Tiras(estado.canales_salida);
  }

  _sincronizarFadersRGBW() {
    if (!this.estadoActual) return;
    const base = (this.salidaSeleccionadaRGBW - 1) * 4;
    const ch = this.estadoActual.canales_manuales;
    this.dom.faderR.value = ch[base] || 0;
    this.dom.faderG.value = ch[base + 1] || 0;
    this.dom.faderB.value = ch[base + 2] || 0;
    this.dom.faderW.value = ch[base + 3] || 0;
    this.dom.numR.textContent = ch[base] || 0;
    this.dom.numG.textContent = ch[base + 1] || 0;
    this.dom.numB.textContent = ch[base + 2] || 0;
    this.dom.numW.textContent = ch[base + 3] || 0;
  }

  _aplicarModoPruebaUI(activo) {
    if (this.dom.botonModoPrueba) {
      this.dom.botonModoPrueba.classList.toggle("activo", activo);
      this.dom.botonModoPrueba.textContent = activo ? "Modo Prueba: ON" : "Modo Prueba";
    }
    if (this.dom.btnDefaultModoPrueba) {
      this.dom.btnDefaultModoPrueba.classList.toggle("activo", activo);
      this.dom.btnDefaultModoPrueba.textContent = activo ? "Simulador 6 Tiras: ON" : "Ver Simulador 6 Tiras";
    }
    if (this.dom.panelSimuladorPrueba) {
      this.dom.panelSimuladorPrueba.classList.toggle("oculto", !activo);
    }
  }

  _resaltarModoAudioActivo(nombreModo) {
    if (!nombreModo) return;
    document.querySelectorAll(".chip-modo").forEach((c) => {
      c.classList.toggle("activo", c.dataset.modoAudio === nombreModo);
    });
  }

  _actualizarPreview6Tiras(canales24) {
    if (!canales24 || canales24.length < 4) return;
    const nombres = this.estadoActual?.configuracion?.nombres_salidas || ["OUT 1", "OUT 2", "OUT 3", "OUT 4", "OUT 5", "OUT 6"];
    for (let s = 0; s < 6; s++) {
      const base = s * 4;
      const r = canales24[base] || 0;
      const g = canales24[base + 1] || 0;
      const b = canales24[base + 2] || 0;
      const w = canales24[base + 3] || 0;
      const rVis = Math.min(255, r + Math.round(w * 0.85));
      const gVis = Math.min(255, g + Math.round(w * 0.85));
      const bVis = Math.min(255, b + Math.round(w * 0.85));
      const brillo = Math.max(rVis, gVis, bVis);
      const colorCSS = brillo > 4 ? `rgb(${rVis}, ${gVis}, ${bVis})` : "#181d2b";

      const el = this.dom.tirasPreview[s];
      if (el) {
        el.style.backgroundColor = colorCSS;
        el.style.boxShadow = brillo > 10 ? `0 0 ${Math.round(brillo / 12)}px ${colorCSS}` : "none";
      }

      const sim = this.simuladorTirasDom[s];
      if (sim && this.modoPruebaLocal) {
        sim.textoRgbw.textContent = `R:${r} G:${g} B:${b} W:${w}`;
        if (nombres[s]) sim.nombre.textContent = `OUT ${s + 1} · ${nombres[s].slice(0, 12)}`;
        const sombra = brillo > 12 ? `0 0 ${Math.round(brillo / 14)}px ${colorCSS}` : "none";
        sim.tubo.style.borderColor = brillo > 20 ? colorCSS : "var(--borde)";
        for (let d = 0; d < sim.diodos.length; d++) {
          sim.diodos[d].style.backgroundColor = colorCSS;
          sim.diodos[d].style.boxShadow = sombra;
        }
      }
    }
    this.dom.valoresPreviewTexto.textContent = `OUT1 -> R:${canales24[0] || 0} G:${canales24[1] || 0} B:${canales24[2] || 0} W:${canales24[3] || 0}`;
  }

  // ==================== API REST: ESCENAS, SECUENCIAS Y CONFIG ====================

  async _cargarDatosIniciales() {
    const [respEstado, respEscenas, respSecuencias, respDispositivos] = await Promise.all([
      fetch("/api/estado"),
      fetch("/api/escenas"),
      fetch("/api/secuencias"),
      fetch("/api/audio-sistema/dispositivos"),
    ]);
    const estado = await respEstado.json();
    const dataEscenas = await respEscenas.json();
    const dataSecuencias = await respSecuencias.json();
    const dataDisp = await respDispositivos.json();

    if (dataDisp && Array.isArray(dataDisp.dispositivos)) {
      this.dom.selectorDispositivoSistema.innerHTML =
        '<option value="">Automático (Bocinas activas de Windows)</option>';
      dataDisp.dispositivos.forEach((d) => {
        const opt = document.createElement("option");
        opt.value = d.indice;
        opt.textContent = `${d.por_defecto ? "★ " : ""}${d.nombre}`;
        this.dom.selectorDispositivoSistema.appendChild(opt);
      });
    }

    if (estado.red && estado.red.url_lan) {
      this.dom.textoUrlLan.textContent = estado.red.url_lan;
    }
    if (estado.configuracion) {
      this._aplicarConfiguracionUI(estado.configuracion);
      this._configPintada = true;
    }

    this.escenas = dataEscenas.escenas || [];
    this.secuencias = dataSecuencias.secuencias || [];
    this._renderizarEscenas();
    this._renderizarSecuencias();
  }

  async _guardarEscenaActual() {
    const nombre = this.dom.inputNombreEscena.value.trim() || "Escena Personalizada";
    const resp = await fetch("/api/escenas", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ nombre }),
    });
    const data = await resp.json();
    this.dom.inputNombreEscena.value = "";
    this.escenas = data.escenas || [];
    this._renderizarEscenas();
  }

  async _eliminarEscena(id) {
    const resp = await fetch(`/api/escenas/${encodeURIComponent(id)}`, { method: "DELETE" });
    const data = await resp.json();
    this.escenas = data.escenas || [];
    this._renderizarEscenas();
  }

  _renderizarEscenas() {
    this.dom.gridEscenas.innerHTML = "";
    this.dom.selectEscenaPaso.innerHTML = "";

    this.escenas.forEach((escena, idx) => {
      const opt = document.createElement("option");
      opt.value = escena.id;
      opt.textContent = escena.nombre;
      this.dom.selectEscenaPaso.appendChild(opt);

      const card = document.createElement("div");
      card.className = "tarjeta-escena";
      const badgeTecla = idx < 5 ? `<kbd>${idx + 1}</kbd> ` : "";
      card.innerHTML = `
        <div class="barra-color-escena" style="background: ${escena.color_preview}"></div>
        <div class="pie-escena">
          <span>${badgeTecla}${escena.nombre}</span>
          <button class="btn-borrar-escena" title="Eliminar escena">✕</button>
        </div>
      `;
      card.addEventListener("click", (e) => {
        if (e.target.classList.contains("btn-borrar-escena")) {
          e.stopPropagation();
          this._eliminarEscena(escena.id);
          return;
        }
        this._detenerAudioSiActivo();
        this._enviarWS({ accion: "aplicar_escena", id: escena.id });
      });
      this.dom.gridEscenas.appendChild(card);
    });
  }

  _renderizarPasosBorrador() {
    this.dom.listaPasosBorrador.innerHTML = "";
    this.pasosBorrador.forEach((p, idx) => {
      const esc = this.escenas.find((e) => e.id === p.escena_id);
      const li = document.createElement("li");
      li.innerHTML = `
        <span><strong>${idx + 1}.</strong> ${esc ? esc.nombre : p.escena_id} — ${p.duracion_seg}s (Fade ${p.fade_seg}s)</span>
        <button class="btn-borrar-escena">✕</button>
      `;
      li.querySelector("button").addEventListener("click", () => {
        this.pasosBorrador.splice(idx, 1);
        this._renderizarPasosBorrador();
      });
      this.dom.listaPasosBorrador.appendChild(li);
    });
  }

  async _guardarSecuenciaNueva() {
    if (!this.pasosBorrador.length) {
      alert("Agrega al menos un paso a la secuencia.");
      return;
    }
    const nombre = this.dom.inputNombreSecuencia.value.trim() || "Mi Secuencia";
    const resp = await fetch("/api/secuencias", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        nombre,
        sincronizar_bpm: this.dom.checkSincronizarBpm.checked,
        pasos: this.pasosBorrador,
      }),
    });
    const data = await resp.json();
    this.secuencias = data.secuencias || [];
    this.pasosBorrador = [];
    this.dom.inputNombreSecuencia.value = "";
    this._renderizarPasosBorrador();
    this._renderizarSecuencias();
  }

  async _eliminarSecuencia(id) {
    const resp = await fetch(`/api/secuencias/${encodeURIComponent(id)}`, { method: "DELETE" });
    const data = await resp.json();
    this.secuencias = data.secuencias || [];
    this._renderizarSecuencias();
  }

  _renderizarSecuencias() {
    this.dom.listaSecuencias.innerHTML = "";
    this.secuencias.forEach((sec) => {
      const card = document.createElement("div");
      card.className = "tarjeta-secuencia";
      card.dataset.id = sec.id;
      const modoTxt = sec.sincronizar_bpm ? "Sincronizada a BPM" : "Por segundos";
      card.innerHTML = `
        <div>
          <strong>${sec.nombre}</strong>
          <div class="ayuda-mini">${sec.pasos.length} pasos • ${modoTxt}</div>
        </div>
        <div class="grupo-vivo">
          <button class="btn-acento btn-play-sec">▶ Iniciar</button>
          <button class="btn-borrar-escena btn-del-sec" title="Eliminar">✕</button>
        </div>
      `;
      card.querySelector(".btn-play-sec").addEventListener("click", () => {
        this._detenerAudioSiActivo();
        this._enviarWS({ accion: "iniciar_secuencia", id: sec.id });
      });
      card.querySelector(".btn-del-sec").addEventListener("click", () => this._eliminarSecuencia(sec.id));
      this.dom.listaSecuencias.appendChild(card);
    });
  }

  _aplicarConfiguracionUI(cfg) {
    document.documentElement.setAttribute("data-tema", cfg.tema_ui || "obsidiana");
    this.dom.selectTemaUI.value = cfg.tema_ui || "obsidiana";
    this.dom.sliderFrecuenciaDMX.value = cfg.frecuencia_hz || 40;
    this.dom.valFrecuenciaDMX.textContent = `${cfg.frecuencia_hz || 40} Hz`;
    this.dom.checkCurvaGamma.checked = Boolean(cfg.curva_gamma);

    const nombres = cfg.nombres_salidas || ["OUTPUT 1", "OUTPUT 2", "OUTPUT 3", "OUTPUT 4", "OUTPUT 5", "OUTPUT 6"];
    const ordenes = cfg.ordenes_salidas || ["RGBW", "RGBW", "RGBW", "RGBW", "RGBW", "RGBW"];
    if (Array.isArray(cfg.colores_salidas) && cfg.colores_salidas.length === 6) {
      this.coloresSalidas = [...cfg.colores_salidas];
      document.querySelectorAll(".picker-color-tira").forEach((p, idx) => {
        p.value = this.coloresSalidas[idx];
      });
    }

    if (Array.isArray(cfg.reglas_salidas) && cfg.reglas_salidas.length === 6) {
      this.reglasSalidas = cfg.reglas_salidas.map((r) => ({ ...r }));
    }
    this._renderizarMatriz6Tiras();

    this.dom.etiquetaPreviewOut1.textContent = `6 TIRAS EN VIVO (${nombres[0]} – OUT 6)`;

    // Actualizar dropdown RGBW
    this.dom.selectorSalidaRGBW.innerHTML = "";
    for (let i = 0; i < 6; i++) {
      const opt = document.createElement("option");
      opt.value = i + 1;
      opt.textContent = `${nombres[i]} (CH ${i * 4 + 1}-${i * 4 + 4})`;
      this.dom.selectorSalidaRGBW.appendChild(opt);
    }
    this.dom.selectorSalidaRGBW.value = this.salidaSeleccionadaRGBW;

    // Construir tabla de salidas
    this.dom.tablaSalidasConfig.innerHTML = "";
    const opcionesOrden = ["RGBW", "GRBW", "BRGW", "RBGW", "GBRW", "BGRW"];
    for (let i = 0; i < 6; i++) {
      const fila = document.createElement("div");
      fila.className = "fila-config-salida";
      const optsHTML = opcionesOrden
        .map((o) => `<option value="${o}" ${ordenes[i] === o ? "selected" : ""}>${o}</option>`)
        .join("");
      fila.innerHTML = `
        <span>OUT ${i + 1}</span>
        <input type="text" class="input-nombre-out" value="${nombres[i]}" />
        <select class="select-oscuro mini select-orden-out">${optsHTML}</select>
      `;
      this.dom.tablaSalidasConfig.appendChild(fila);
    }
  }

  async _guardarConfiguracion() {
    const nombres = Array.from(this.dom.tablaSalidasConfig.querySelectorAll(".input-nombre-out")).map(
      (i) => i.value.trim() || "OUTPUT"
    );
    const ordenes = Array.from(this.dom.tablaSalidasConfig.querySelectorAll(".select-orden-out")).map(
      (s) => s.value
    );

    const cuerpo = {
      tema_ui: this.dom.selectTemaUI.value,
      frecuencia_hz: Number(this.dom.sliderFrecuenciaDMX.value),
      curva_gamma: this.dom.checkCurvaGamma.checked,
      nombres_salidas: nombres,
      ordenes_salidas: ordenes,
    };

    const resp = await fetch("/api/configuracion", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cuerpo),
    });
    const data = await resp.json();
    if (data.configuracion) {
      this._aplicarConfiguracionUI(data.configuracion);
      this.dom.btnGuardarConfig.textContent = "Configuracion Guardada";
      setTimeout(() => (this.dom.btnGuardarConfig.textContent = "Guardar Configuracion"), 1600);
      this._mostrarToast("Configuracion guardada correctamente");
    }
  }

  _persistirReglasSalidas() {
    this.coloresSalidas = this.reglasSalidas.map((r) => r.color);
    document.querySelectorAll(".picker-color-tira").forEach((p, idx) => {
      if (this.coloresSalidas[idx]) p.value = this.coloresSalidas[idx];
    });
    fetch("/api/configuracion", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        colores_salidas: this.coloresSalidas,
        reglas_salidas: this.reglasSalidas,
      }),
    });
  }

  _aplicarCombo6Tiras(tipoCombo) {
    const coloresEq = ["#ff0033", "#ff7700", "#ffdd00", "#00e676", "#00ccff", "#4466ff"];
    const base = (i, extra) => ({
      salida: i + 1,
      activa: true,
      grupo: i < 2 ? "A" : i < 4 ? "B" : "C",
      color: this.reglasSalidas[i]?.color || coloresEq[i],
      blanco: 0,
      modo_color: "color_fijo",
      banda: "bajos",
      reaccion: "apagado_enciende",
      min_brillo: 0,
      max_brillo: 100,
      ganancia: 1.0,
      ...extra,
    });

    if (tipoCombo === "ecualizador6_dinamico") {
      const bandas = ["sub_bajos", "bajos", "medios_bajos", "medios", "agudos", "agudos"];
      this.reglasSalidas = bandas.map((b, i) => base(i, { color: coloresEq[i], banda: b, modo_color: "cambia_al_encender", reaccion: "apagado_enciende" }));
    } else if (tipoCombo === "ecualizador6_aleatorio") {
      const bandas = ["sub_bajos", "bajos", "medios_bajos", "medios", "agudos", "agudos"];
      this.reglasSalidas = bandas.map((b, i) => base(i, { color: coloresEq[i], banda: b, modo_color: "aleatorio_al_encender", reaccion: "apagado_enciende" }));
    } else if (tipoCombo === "bajos_agudos_dinamico") {
      this.reglasSalidas = [0, 1, 2, 3, 4, 5].map((i) =>
        base(i, { grupo: i < 3 ? "A" : "B", banda: i < 3 ? "bajos" : "agudos", modo_color: "cambia_al_encender", reaccion: i < 3 ? "pulso_golpe" : "apagado_enciende" })
      );
    } else if (tipoCombo === "fiesta_multibanda") {
      this.reglasSalidas = [0, 1, 2, 3, 4, 5].map((i) => {
        if (i < 2) return base(i, { grupo: "A", banda: "bajos", modo_color: "cambia_al_encender", reaccion: "pulso_golpe" });
        if (i < 4) return base(i, { grupo: "B", banda: "medios", modo_color: "aleatorio_al_encender", reaccion: "apagado_enciende" });
        return base(i, { grupo: "C", banda: "agudos", modo_color: "aleatorio_al_encender", reaccion: "estrobo_golpe" });
      });
    } else if (tipoCombo === "ecualizador6") {
      const bandas = ["sub_bajos", "bajos", "medios_bajos", "medios", "agudos", "agudos"];
      this.reglasSalidas = bandas.map((b, i) => base(i, { color: coloresEq[i], banda: b, modo_color: "color_fijo", reaccion: "apagado_enciende" }));
    } else if (tipoCombo === "bajos_vs_agudos") {
      const cols = ["#ff0033", "#ff2266", "#ff5500", "#00ccff", "#0077ff", "#9900ff"];
      this.reglasSalidas = cols.map((c, i) =>
        base(i, { grupo: i < 3 ? "A" : "B", color: c, banda: i < 3 ? "bajos" : "agudos", modo_color: "color_fijo", reaccion: i < 3 ? "pulso_golpe" : "apagado_enciende" })
      );
    } else if (tipoCombo === "impares_pares") {
      this.reglasSalidas = [0, 1, 2, 3, 4, 5].map((i) =>
        base(i, {
          grupo: i % 2 === 0 ? "A" : "B",
          color: i % 2 === 0 ? "#ff0044" : "#00d4ff",
          banda: i % 2 === 0 ? "bajos" : "medios",
          modo_color: "color_fijo",
          reaccion: i % 2 === 0 ? "pulso_golpe" : "apagado_enciende",
        })
      );
    } else if (tipoCombo === "club_sidechain") {
      this.reglasSalidas = [0, 1, 2, 3, 4, 5].map((i) => {
        if (i < 2) return base(i, { grupo: "A", color: "#ff0055", banda: "bajos", reaccion: "pulso_golpe" });
        if (i < 4) return base(i, { grupo: "B", color: "#2244ff", banda: "bajos", reaccion: "invertido", min_brillo: 15, max_brillo: 90 });
        return base(i, { grupo: "C", color: "#ffffff", blanco: 220, banda: "agudos", reaccion: "estrobo_golpe" });
      });
    } else if (tipoCombo === "ambiente_acento") {
      this.reglasSalidas = [0, 1, 2, 3, 4, 5].map((i) => {
        if (i < 2) return base(i, { grupo: "A", color: "#ff9933", blanco: 180, banda: "todo", reaccion: "fijo_brillo", min_brillo: 45, max_brillo: 45 });
        return base(i, { grupo: "B", color: coloresEq[i], banda: i < 4 ? "bajos" : "agudos", reaccion: "apagado_enciende" });
      });
    } else if (tipoCombo === "todas_cambia_golpe") {
      this.reglasSalidas = [0, 1, 2, 3, 4, 5].map((i) => base(i, { banda: "bajos", modo_color: "cambia_golpe", reaccion: "apagado_enciende" }));
    } else if (tipoCombo === "todas_un_color") {
      this.reglasSalidas = [0, 1, 2, 3, 4, 5].map((i) => base(i, { color: this.coloresSalidas[i] || coloresEq[i], banda: "bajos", modo_color: "color_fijo", reaccion: "apagado_enciende" }));
    } else if (tipoCombo === "timbre_arcoiris_6") {
      const bandas = ["sub_bajos", "bajos", "medios_bajos", "medios", "agudos", "todo"];
      this.reglasSalidas = bandas.map((b, i) => base(i, { banda: b, modo_color: i % 2 === 0 ? "timbre_brillo" : "arcoiris_banda", reaccion: "apagado_enciende" }));
    } else if (tipoCombo === "ataque_espectral_6") {
      const bandas = ["bajos", "bajos", "medios", "medios", "agudos", "agudos"];
      this.reglasSalidas = bandas.map((b, i) => base(i, { banda: b, modo_color: "cambia_al_encender", reaccion: i % 2 === 0 ? "flujo_ataque" : "doble_destello" }));
    } else if (tipoCombo === "pico_retenido_club") {
      const bandas = ["sub_bajos", "bajos", "medios_bajos", "medios", "agudos", "agudos"];
      this.reglasSalidas = bandas.map((b, i) => base(i, { banda: b, modo_color: i < 3 ? "calido_frio" : "cambia_golpe", reaccion: i < 3 ? "pico_retenido" : "respiracion_banda" }));
    }

    this.dom.selectorDistribucionAudio.value = "personalizado_por_tira";
    this.motorAudio.distribucionSalidas = "personalizado_por_tira";
    this._renderizarMatriz6Tiras();
    this._persistirReglasSalidas();
    this._sincronizarParamsAudioSistema();
  }

  _renderizarMatriz6Tiras() {
    if (!this.dom.gridMatriz6Tiras) return;
    const nombres = this.estadoActual?.configuracion?.nombres_salidas || ["OUT 1", "OUT 2", "OUT 3", "OUT 4", "OUT 5", "OUT 6"];
    this.dom.gridMatriz6Tiras.innerHTML = "";
    const reglasAMostrar =
      this.motorAudio && this.motorAudio.autoDjActivo && this._reglasAutoDjActivas
        ? this._reglasAutoDjActivas
        : this.reglasSalidas;

    reglasAMostrar.forEach((r, idx) => {
      const card = document.createElement("div");
      card.className = "tarjeta-tira" + (r.activa ? "" : " inactiva");
      card.innerHTML = `
        <div class="cabecera-tira">
          <div class="titulo-tira">
            <span class="muestra-color-tira" style="background:${r.color}"></span>
            <span>OUT ${idx + 1}</span>
            <span class="ayuda-mini" style="font-weight:400;">${nombres[idx] ? nombres[idx].slice(0, 14) : ""}</span>
          </div>
          <label class="check-inline">
            <input type="checkbox" class="t-activa" ${r.activa ? "checked" : ""} /> Activa
          </label>
        </div>

        <div class="fila-tira-2col">
          <div class="campo-tira">
            <span>Color Fijo</span>
            <input type="color" class="t-color" value="${r.color}" />
          </div>
          <div class="campo-tira">
            <span>Grupo</span>
            <select class="t-grupo">
              <option value="A" ${r.grupo === "A" ? "selected" : ""}>Grupo A</option>
              <option value="B" ${r.grupo === "B" ? "selected" : ""}>Grupo B</option>
              <option value="C" ${r.grupo === "C" ? "selected" : ""}>Grupo C</option>
            </select>
          </div>
        </div>

        <div class="fila-tira-2col">
          <div class="campo-tira">
            <span>Frecuencia</span>
            <select class="t-banda">
              <option value="sub_bajos" ${r.banda === "sub_bajos" ? "selected" : ""}>Sub-Bajos</option>
              <option value="bajos" ${r.banda === "bajos" ? "selected" : ""}>Bajos / Bombo</option>
              <option value="medios_bajos" ${r.banda === "medios_bajos" ? "selected" : ""}>Medios-Bajos</option>
              <option value="medios" ${r.banda === "medios" ? "selected" : ""}>Medios / Instrumentos</option>
              <option value="voz" ${r.banda === "voz" ? "selected" : ""}>Voz / Cantante</option>
              <option value="agudos" ${r.banda === "agudos" ? "selected" : ""}>Agudos / Brillo</option>
              <option value="todo" ${r.banda === "todo" ? "selected" : ""}>Todo el Audio</option>
            </select>
          </div>
          <div class="campo-tira">
            <span>Comportamiento Color</span>
            <select class="t-modo-color">
              <option value="color_fijo" ${r.modo_color === "color_fijo" ? "selected" : ""}>1 Color Fijo</option>
              <option value="cambia_al_encender" ${r.modo_color === "cambia_al_encender" ? "selected" : ""}>Cambia al Encender</option>
              <option value="aleatorio_al_encender" ${r.modo_color === "aleatorio_al_encender" ? "selected" : ""}>Aleatorio al Encender</option>
              <option value="cambia_golpe" ${r.modo_color === "cambia_golpe" ? "selected" : ""}>Cambia en Golpe</option>
              <option value="timbre_brillo" ${r.modo_color === "timbre_brillo" ? "selected" : ""}>Timbre / Brillo</option>
              <option value="arcoiris_banda" ${r.modo_color === "arcoiris_banda" ? "selected" : ""}>Arcoiris por Banda</option>
              <option value="calido_frio" ${r.modo_color === "calido_frio" ? "selected" : ""}>Frio -> Calido</option>
              <option value="espectro" ${r.modo_color === "espectro" ? "selected" : ""}>Espectro</option>
            </select>
          </div>
        </div>

        <div class="fila-tira-2col">
          <div class="campo-tira">
            <span>Reacción Intensidad</span>
            <select class="t-reaccion">
              <option value="apagado_enciende" ${r.reaccion === "apagado_enciende" ? "selected" : ""}>Apagado -> Enciende</option>
              <option value="pulso_golpe" ${r.reaccion === "pulso_golpe" ? "selected" : ""}>Pulso en Golpe</option>
              <option value="doble_destello" ${r.reaccion === "doble_destello" ? "selected" : ""}>Doble Destello (2x)</option>
              <option value="pico_retenido" ${r.reaccion === "pico_retenido" ? "selected" : ""}>Pico Retenido</option>
              <option value="respiracion_banda" ${r.reaccion === "respiracion_banda" ? "selected" : ""}>Respiracion Banda</option>
              <option value="flujo_ataque" ${r.reaccion === "flujo_ataque" ? "selected" : ""}>Ataque / Flujo</option>
              <option value="invertido" ${r.reaccion === "invertido" ? "selected" : ""}>Invertido (Bombeo)</option>
              <option value="estrobo_golpe" ${r.reaccion === "estrobo_golpe" ? "selected" : ""}>Estrobo Golpe</option>
              <option value="fijo_brillo" ${r.reaccion === "fijo_brillo" ? "selected" : ""}>Fijo Constante</option>
            </select>
          </div>
          <div class="campo-tira">
            <span>Brillo Mín / Máx (${r.min_brillo}% - ${r.max_brillo}%)</span>
            <input type="range" class="t-max" min="10" max="100" step="5" value="${r.max_brillo}" title="Brillo Máximo" />
          </div>
        </div>
      `;

      const guardarCambio = () => {
        this._persistirReglasSalidas();
        this._sincronizarParamsAudioSistema();
      };

      card.querySelector(".t-activa").addEventListener("change", (e) => {
        const estadoManual = e.target.checked;
        if (this.reglasSalidas[idx]) this.reglasSalidas[idx].activa = estadoManual;
        r.activa = estadoManual;
        card.classList.toggle("inactiva", !estadoManual);
        this._actualizarSalidasDisponiblesAutoDj();
        guardarCambio();
      });
      card.querySelector(".t-color").addEventListener("input", (e) => {
        r.color = e.target.value;
        card.querySelector(".muestra-color-tira").style.background = r.color;
      });
      card.querySelector(".t-color").addEventListener("change", guardarCambio);
      card.querySelector(".t-grupo").addEventListener("change", (e) => { r.grupo = e.target.value; guardarCambio(); });
      card.querySelector(".t-banda").addEventListener("change", (e) => { r.banda = e.target.value; guardarCambio(); });
      card.querySelector(".t-modo-color").addEventListener("change", (e) => { r.modo_color = e.target.value; guardarCambio(); });
      card.querySelector(".t-reaccion").addEventListener("change", (e) => { r.reaccion = e.target.value; guardarCambio(); });
      card.querySelector(".t-max").addEventListener("input", (e) => {
        r.max_brillo = Number(e.target.value);
        e.target.previousElementSibling.textContent = `Brillo Mín / Máx (${r.min_brillo}% - ${r.max_brillo}%)`;
      });
      card.querySelector(".t-max").addEventListener("change", guardarCambio);

      this.dom.gridMatriz6Tiras.appendChild(card);
    });
  }

  _formatearTiempo(segundos) {
    if (!isFinite(segundos)) return "00:00";
    const m = Math.floor(segundos / 60);
    const s = Math.floor(segundos % 60);
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }
}

window.addEventListener("DOMContentLoaded", () => {
  window.appDMX = new AplicacionDMX();
});
