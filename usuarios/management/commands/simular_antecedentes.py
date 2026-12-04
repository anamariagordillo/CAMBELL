"""Servidor local que simula la API de antecedentes para desarrollo.

Uso:
    python manage.py simular_antecedentes

Queda escuchando en http://127.0.0.1:9080/antecedentes/api/consulta, que es la
misma URL que usa la versión Java. No consulta ninguna base real: responde
siempre "LIMPIO" para poder probar el flujo completo sin contratar un servicio.

En producción debes apuntar ANTECEDENTES_API_URL al proveedor real y no usar
este comando.
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from django.core.management.base import BaseCommand


class ManejadorAntecedentes(BaseHTTPRequestHandler):
    def _responder(self, codigo, datos):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        self._responder(200, {"estado": "DISPONIBLE", "detalle": "Simulador de antecedentes"})

    def do_POST(self):
        if self.path != "/antecedentes/api/consulta":
            self._responder(404, {"error": "Ruta no encontrada"})
            return

        largo = int(self.headers.get("Content-Length", "0") or 0)
        cuerpo = self.rfile.read(largo).decode("utf-8", errors="replace")
        datos = parse_qs(cuerpo)
        documento = (datos.get("documento") or [""])[0]
        nombres = (datos.get("nombres") or [""])[0]

        self._responder(200, {
            "estado": "LIMPIO",
            "detalle": "Sin antecedentes (simulador local)",
            "documento": documento,
            "nombres": nombres,
        })

    def log_message(self, formato, *argumentos):
        # Se silencia el log por defecto para no llenar la terminal.
        return


class Command(BaseCommand):
    help = "Levanta un simulador local de la API de antecedentes (solo desarrollo)."

    def add_arguments(self, parser):
        parser.add_argument("--host", default="127.0.0.1")
        parser.add_argument("--puerto", type=int, default=9080)

    def handle(self, *args, **options):
        servidor = ThreadingHTTPServer(
            (options["host"], options["puerto"]), ManejadorAntecedentes
        )
        self.stdout.write(self.style.SUCCESS(
            f"Simulador de antecedentes en http://{options['host']}:{options['puerto']}"
            "/antecedentes/api/consulta"
        ))
        self.stdout.write("Deténlo con Ctrl+C. Solo para desarrollo.")
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            self.stdout.write("")
            self.stdout.write("Simulador detenido.")
        finally:
            servidor.server_close()
