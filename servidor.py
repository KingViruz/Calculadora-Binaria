"""
Servidor web de la Calculadora de Conversiones y Arquitectura Digital.

Usa únicamente la librería estándar de Python (http.server), por lo que no
requiere instalar dependencias. Ejecutar con:  python3 servidor.py
"""

import json
import os
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import alu
import conversiones
from conversiones import ErrorConversion

PUERTO = 8000
CARPETA_WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web')

TIPOS_CONTENIDO = {
    '.html': 'text/html; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.js': 'application/javascript; charset=utf-8',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.svg': 'image/svg+xml',
    '.ico': 'image/x-icon',
}


class ManejadorCalculadora(BaseHTTPRequestHandler):
    """Atiende los archivos estáticos y los dos endpoints de la API."""

    server_version = 'CalculadoraDigital/1.0'

    # ---------------------------------------------------------------- ayudas
    def responder_json(self, datos, codigo=200):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode('utf-8')
        self.send_response(codigo)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def responder_archivo(self, nombre):
        ruta = os.path.join(CARPETA_WEB, nombre)
        if not os.path.isfile(ruta):
            self.responder_json({'error': 'Recurso no encontrado'}, 404)
            return

        extension = os.path.splitext(ruta)[1]
        with open(ruta, 'rb') as archivo:
            cuerpo = archivo.read()

        self.send_response(200)
        self.send_header('Content-Type',
                         TIPOS_CONTENIDO.get(extension, 'application/octet-stream'))
        self.send_header('Content-Length', str(len(cuerpo)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(cuerpo)

    def leer_peticion(self):
        longitud = int(self.headers.get('Content-Length', 0))
        if longitud == 0:
            return {}
        return json.loads(self.rfile.read(longitud).decode('utf-8'))

    def log_message(self, formato, *argumentos):
        pass  # consola limpia

    # ---------------------------------------------------------------- rutas
    def do_GET(self):
        if self.path == '/' or self.path == '/index.html':
            self.responder_archivo('indice.html')
        elif self.path == '/favicon.ico':
            self.responder_archivo('calculadora.png')
        elif self.path == '/api/configuracion':
            self.responder_json({
                'bases': [{'valor': b, 'nombre': conversiones.NOMBRES_BASE[b]}
                          for b in conversiones.BASES_VALIDAS],
                'palabras': [{'valor': t, 'nombre': conversiones.NOMBRES_PALABRA[t],
                              'maximo': conversiones.valor_maximo(t)}
                             for t in conversiones.TAMANOS_PALABRA],
                'compuertas': list(alu.COMPUERTAS.keys()) + alu.COMPUERTAS_UNARIAS,
            })
        else:
            self.responder_archivo(self.path.lstrip('/'))

    def do_POST(self):
        try:
            peticion = self.leer_peticion()

            if self.path == '/api/convertir':
                resultado = conversiones.convertir(
                    peticion.get('numero', ''),
                    int(peticion.get('base', 10)),
                    int(peticion.get('bits', 8)))
            elif self.path == '/api/alu':
                resultado = alu.ejecutar(
                    peticion.get('operando_a', ''),
                    peticion.get('operando_b', ''),
                    peticion.get('compuerta', 'AND'),
                    int(peticion.get('bits', 8)))
            else:
                self.responder_json({'error': 'Endpoint no encontrado'}, 404)
                return

            self.responder_json({'ok': True, 'datos': resultado})

        except ErrorConversion as error:
            self.responder_json({'ok': False, 'tipo': error.tipo,
                                 'mensaje': error.mensaje}, 200)
        except (ValueError, KeyError, TypeError) as error:
            self.responder_json({'ok': False, 'tipo': 'Petición inválida',
                                 'mensaje': str(error)}, 400)


def iniciar_servidor():
    servidor = ThreadingHTTPServer(('127.0.0.1', PUERTO), ManejadorCalculadora)
    direccion = 'http://127.0.0.1:%d' % PUERTO
    print('Calculadora de Conversiones y Arquitectura Digital')
    print('Servidor activo en %s   (Ctrl+C para detener)' % direccion)
    # Se abre el navegador en un hilo aparte para no retrasar el arranque.
    threading.Timer(0.4, lambda: webbrowser.open(direccion)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print('\nServidor detenido.')
        servidor.server_close()


if __name__ == '__main__':
    iniciar_servidor()
