/* Vista previa y recorte cuadrado de la foto de perfil.
 *
 * El recorte se hace en el navegador con canvas; el archivo resultante se
 * coloca de vuelta en el input para que el servidor reciba y valide la imagen
 * final. Si el navegador no puede decodificarla, se conserva el original y
 * la validación del servidor decide.
 */
(function () {
    'use strict';

    var LADO = 512;
    var MAX_BYTES = 5 * 1024 * 1024;
    var TIPOS_PERMITIDOS = ['image/jpeg', 'image/png', 'image/webp'];

    function inicializar() {
        var campos = document.querySelectorAll('input[data-foto-perfil]');
        for (var i = 0; i < campos.length; i++) {
            enlazar(campos[i]);
        }
    }

    function enlazar(campo) {
        var vista = document.getElementById(campo.getAttribute('data-vista-preview'));
        var estado = document.getElementById(campo.getAttribute('data-vista-estado'));
        var urlAnterior = null;

        campo.addEventListener('change', function () {
            var archivo = campo.files && campo.files[0];
            if (!archivo) { return; }
            if (TIPOS_PERMITIDOS.indexOf(archivo.type) === -1 || archivo.size > MAX_BYTES) {
                if (estado) {
                    estado.textContent = 'Selecciona una imagen JPG, PNG o WebP de menos de 5 MB.';
                }
                campo.setAttribute('aria-invalid', 'true');
                campo.value = '';
                return;
            }
            campo.setAttribute('aria-invalid', 'false');
            var lector = new FileReader();
            lector.onload = function () {
                var imagen = new Image();
                imagen.onload = function () {
                    var lado = Math.min(imagen.width, imagen.height);
                    var canvas = document.createElement('canvas');
                    canvas.width = LADO;
                    canvas.height = LADO;
                    var contexto = canvas.getContext('2d');
                    contexto.drawImage(
                        imagen,
                        (imagen.width - lado) / 2, (imagen.height - lado) / 2, lado, lado,
                        0, 0, LADO, LADO
                    );
                    canvas.toBlob(function (blob) {
                        if (!blob) { return; }
                        var recortada = new File([blob], 'perfil.jpg', { type: 'image/jpeg' });
                        if (typeof DataTransfer !== 'undefined') {
                            var datos = new DataTransfer();
                            datos.items.add(recortada);
                            campo.files = datos.files;
                        }
                        if (vista) {
                            if (urlAnterior) { URL.revokeObjectURL(urlAnterior); }
                            urlAnterior = URL.createObjectURL(recortada);
                            vista.src = urlAnterior;
                            vista.hidden = false;
                        }
                        if (estado) {
                            estado.textContent = 'Vista previa lista. La imagen se recortó a un cuadro.';
                        }
                    }, 'image/jpeg', 0.85);
                };
                imagen.onerror = function () {
                    if (estado) { estado.textContent = 'No pudimos leer la imagen; revisa el archivo.'; }
                };
                imagen.src = lector.result;
            };
            lector.onerror = function () {
                if (estado) { estado.textContent = 'No pudimos leer la imagen; revisa el archivo.'; }
            };
            lector.readAsDataURL(archivo);
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', inicializar);
    } else {
        inicializar();
    }
})();
