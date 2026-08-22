/*
 * Capa de presentación. NO realiza ninguna conversión numérica:
 * todos los algoritmos viven en Python y se consultan vía la API.
 */

const elemento = (id) => document.getElementById(id);
let ultimaConversion = null;

// ------------------------------------------------------------------ API
async function pedir(ruta, cuerpo) {
  const respuesta = await fetch(ruta, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(cuerpo),
  });
  return respuesta.json();
}

// ------------------------------------------------------- tema (claro/oscuro)
function aplicarTema(tema) {
  document.documentElement.setAttribute('data-tema', tema);
  localStorage.setItem('tema', tema);
  const esClaro = tema === 'claro';
  elemento('icono-tema').textContent = esClaro ? '🌙' : '☀️';
  elemento('texto-tema').textContent = esClaro ? 'Modo oscuro' : 'Modo claro';
}

function alternarTema() {
  const actual = document.documentElement.getAttribute('data-tema');
  aplicarTema(actual === 'claro' ? 'oscuro' : 'claro');
}

aplicarTema(document.documentElement.getAttribute('data-tema') || 'oscuro');
elemento('boton-tema').addEventListener('click', alternarTema);

// ------------------------------------------------------------- pestañas
document.querySelectorAll('.pestana').forEach((boton) => {
  boton.addEventListener('click', () => {
    document.querySelectorAll('.pestana').forEach((b) => b.classList.remove('activa'));
    document.querySelectorAll('.panel').forEach((p) => p.classList.remove('activo'));
    boton.classList.add('activa');
    elemento(boton.dataset.panel).classList.add('activo');
  });
});

// ------------------------------------------------------- inicialización
async function cargarConfiguracion() {
  const configuracion = await (await fetch('/api/configuracion')).json();

  configuracion.bases.forEach((base) => {
    elemento('entrada-base').insertAdjacentHTML('beforeend',
      `<option value="${base.valor}">Base ${base.valor} · ${base.nombre}</option>`);
  });
  elemento('entrada-base').value = '10';

  configuracion.palabras.forEach((palabra) => {
    const texto = `${palabra.valor} bits · ${palabra.nombre} (máx ${palabra.maximo})`;
    elemento('entrada-bits').insertAdjacentHTML('beforeend',
      `<option value="${palabra.valor}">${texto}</option>`);
    elemento('alu-bits').insertAdjacentHTML('beforeend',
      `<option value="${palabra.valor}">${palabra.valor} bits · ${palabra.nombre}</option>`);
  });

  configuracion.compuertas.forEach((compuerta) => {
    elemento('alu-compuerta').insertAdjacentHTML('beforeend',
      `<option value="${compuerta}">${compuerta}</option>`);
  });

  elemento('entrada-numero').focus();
}

// ------------------------------------------------------------ conversor
function limpiarSalidas() {
  [2, 8, 10, 16].forEach((base) => { elemento('salida-' + base).value = ''; });
  elemento('mapa-bits').innerHTML = '';
  ['usados', 'libres', 'maximo', 'ocupacion'].forEach((clave) => {
    elemento('metrica-' + clave).textContent = '–';
  });
  elemento('proceso-posicional').innerHTML = '<p class="vacio">Realiza una conversión para ver el desglose.</p>';
  elemento('proceso-division').innerHTML = '<p class="vacio">Realiza una conversión para ver el desglose.</p>';
}

function mostrarError(idMensaje, tipo, texto) {
  const caja = elemento(idMensaje);
  caja.innerHTML = `<strong>${tipo}:</strong> ${texto}`;
  caja.classList.remove('oculto');
}

function ocultarError(idMensaje) {
  elemento(idMensaje).classList.add('oculto');
}

function pintarMapaBits(binario, bitsUsados) {
  const contenedor = elemento('mapa-bits');
  contenedor.innerHTML = '';
  const total = binario.length;

  for (let indice = 0; indice < total; indice += 1) {
    const bit = binario[indice];
    const esRelleno = (total - indice) > bitsUsados;
    contenedor.insertAdjacentHTML('beforeend',
      `<div class="bit ${bit === '1' ? 'encendido' : ''} ${esRelleno ? 'relleno' : ''}"
            title="Posición ${total - indice - 1}">${bit}</div>`);
    if ((total - indice - 1) % 4 === 0 && indice !== total - 1) {
      contenedor.insertAdjacentHTML('beforeend', '<div class="separador-nibble"></div>');
    }
  }
}

function pintarProceso(datos) {
  const filasPosicional = datos.pasos_posicional.map((paso) => `
    <tr>
      <td>${paso.simbolo}</td>
      <td>${paso.digito}</td>
      <td>${datos.base_origen}<sup>${paso.posicion}</sup> = ${paso.peso}</td>
      <td>${paso.aporte}</td>
    </tr>`).join('');

  const suma = datos.pasos_posicional.map((paso) =>
    `${paso.digito}×${datos.base_origen}^${paso.posicion}`).join(' + ');

  elemento('proceso-posicional').innerHTML = `
    <table>
      <tr><th>Símbolo</th><th>Valor</th><th>Peso posicional</th><th>Aporte</th></tr>
      ${filasPosicional}
    </table>
    <p class="formula">${suma} = ${datos.valor_decimal}</p>`;

  const filasDivision = datos.pasos_division.map((paso) => `
    <tr>
      <td>${paso.dividendo} ÷ 2</td>
      <td>${paso.cociente}</td>
      <td>${paso.residuo}</td>
      <td>${paso.simbolo}</td>
    </tr>`).join('');

  const residuos = datos.pasos_division.map((paso) => paso.simbolo).reverse().join('');

  elemento('proceso-division').innerHTML = `
    <table>
      <tr><th>División</th><th>Cociente</th><th>Residuo</th><th>Símbolo</th></tr>
      ${filasDivision}
    </table>
    <p class="formula">Residuos invertidos: ${residuos} → con padding: ${datos.binario}</p>`;
}

async function convertir() {
  const numero = elemento('entrada-numero').value;
  if (numero.trim() === '') {
    ocultarError('mensaje');
    limpiarSalidas();
    elemento('deteccion').textContent = '';
    return;
  }

  const respuesta = await pedir('/api/convertir', {
    numero,
    base: elemento('entrada-base').value,
    bits: elemento('entrada-bits').value,
  });

  if (!respuesta.ok) {
    limpiarSalidas();
    elemento('deteccion').textContent = '';
    mostrarError('mensaje', respuesta.tipo, respuesta.mensaje);
    return;
  }

  ocultarError('mensaje');
  const datos = respuesta.datos;
  ultimaConversion = datos;

  elemento('salida-2').value = datos.binario;
  elemento('salida-8').value = datos.octal;
  elemento('salida-10').value = datos.decimal;
  elemento('salida-16').value = datos.hexadecimal;

  elemento('metrica-usados').textContent = `${datos.bits_usados} / ${datos.bits}`;
  elemento('metrica-libres').textContent = datos.bits_libres;
  elemento('metrica-maximo').textContent = datos.valor_maximo;
  elemento('metrica-ocupacion').textContent = datos.ocupacion + '%';

  elemento('deteccion').textContent =
    'Compatible con: ' + datos.bases_detectadas.join(', ');

  pintarMapaBits(datos.binario, datos.bits_usados);
  pintarProceso(datos);
}

// ------------------------------------------------------------------ ALU
function filaFlujo(nombre, cadena, clase) {
  if (cadena === null) return '';
  const bits = [...cadena].map((bit) =>
    `<div class="bit ${bit === '1' ? 'encendido' : ''}">${bit}</div>`).join('');
  return `<div class="fila-flujo ${clase || ''}">
            <span class="nombre">${nombre}</span><div class="bits">${bits}</div>
          </div>`;
}

async function operar() {
  const respuesta = await pedir('/api/alu', {
    operando_a: elemento('alu-a').value,
    operando_b: elemento('alu-b').value,
    compuerta: elemento('alu-compuerta').value,
    bits: elemento('alu-bits').value,
  });

  if (!respuesta.ok) {
    elemento('alu-flujo').innerHTML = '';
    elemento('alu-resumen').innerHTML = '';
    elemento('alu-tabla').innerHTML = '';
    mostrarError('alu-mensaje', respuesta.tipo, respuesta.mensaje);
    return;
  }

  ocultarError('alu-mensaje');
  const datos = respuesta.datos;

  elemento('alu-flujo').innerHTML =
    filaFlujo('A', datos.operando_a) +
    filaFlujo('B', datos.operando_b) +
    filaFlujo(datos.compuerta, datos.resultado, 'resultado');

  elemento('alu-resumen').innerHTML = [
    ['Resultado binario', datos.resultado],
    ['Resultado decimal', datos.decimal_resultado],
    ['Resultado octal', datos.octal_resultado],
    ['Resultado hexadecimal', datos.hex_resultado],
  ].map(([etiqueta, valor]) => `
    <div class="registro">
      <span class="etiqueta">${etiqueta}</span>
      <input type="text" readonly value="${valor}">
    </div>`).join('');

  const unaria = datos.operando_b === null;
  const filas = datos.tabla.map((fila) => {
    const usada = unaria
      ? false
      : datos.operando_a.includes(fila.a) && datos.operando_b.includes(fila.b);
    return `<tr class="${usada ? 'usada' : ''}">
              <td>${fila.a}</td>${unaria ? '' : `<td>${fila.b}</td>`}
              <td>${fila.salida}</td>
            </tr>`;
  }).join('');

  elemento('alu-tabla').innerHTML = `
    <table>
      <tr><th>A</th>${unaria ? '' : '<th>B</th>'}<th>${datos.compuerta}</th></tr>
      ${filas}
    </table>`;
}

// -------------------------------------------------------------- eventos
elemento('boton-convertir').addEventListener('click', convertir);
elemento('boton-operar').addEventListener('click', operar);
elemento('boton-limpiar').addEventListener('click', () => {
  elemento('entrada-numero').value = '';
  elemento('deteccion').textContent = '';
  ocultarError('mensaje');
  limpiarSalidas();
  elemento('entrada-numero').focus();
});

let temporizador = null;
['entrada-numero', 'entrada-base', 'entrada-bits'].forEach((id) => {
  elemento(id).addEventListener('input', () => {
    clearTimeout(temporizador);
    temporizador = setTimeout(convertir, 180);   // conversión en tiempo real
  });
});

['alu-a', 'alu-b', 'alu-compuerta', 'alu-bits'].forEach((id) => {
  elemento(id).addEventListener('input', operar);
});

document.addEventListener('click', (evento) => {
  if (!evento.target.classList.contains('copiar')) return;
  const campo = elemento(evento.target.dataset.destino);
  navigator.clipboard.writeText(campo.value);
  evento.target.textContent = 'Copiado';
  setTimeout(() => { evento.target.textContent = 'Copiar'; }, 1200);
});

limpiarSalidas();
cargarConfiguracion();
