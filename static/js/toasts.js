/* Avisos breves y accesibles, sin librerías externas.
 *
 * API pública: window.cambellToast(mensaje, tipo) donde tipo es
 * 'ok', 'error' o 'info'. También escucha el evento `cambell:toast`
 * con detail = { mensaje, tipo } para usarlo desde otros scripts.
 */
(function () {
    'use strict';

    var contenedor = null;

    function obtenerContenedor() {
        if (!contenedor) {
            contenedor = document.getElementById('toasts');
        }
        return contenedor;
    }

    function mostrar(mensaje, tipo, duracion) {
        var texto = String(mensaje || '').trim();
        var caja = obtenerContenedor();
        if (!texto || !caja) { return null; }

        var visibles = caja.querySelectorAll('.toast__texto');
        for (var i = 0; i < visibles.length; i++) {
            if (visibles[i].textContent === texto) { return null; }
        }

        var clase = tipo === 'ok' ? ' toast--ok' : tipo === 'error' ? ' toast--error' : '';
        var aviso = document.createElement('div');
        aviso.className = 'toast' + clase;

        var contenido = document.createElement('p');
        contenido.className = 'toast__texto m0';
        contenido.textContent = texto;

        var cerrar = document.createElement('button');
        cerrar.type = 'button';
        cerrar.className = 'toast__cerrar';
        cerrar.setAttribute('aria-label', 'Cerrar aviso');
        cerrar.textContent = '×';

        var temporizador = null;
        function quitar() {
            if (temporizador) { window.clearTimeout(temporizador); }
            if (aviso.parentNode) { aviso.parentNode.removeChild(aviso); }
        }

        cerrar.addEventListener('click', quitar);
        aviso.appendChild(contenido);
        aviso.appendChild(cerrar);
        caja.appendChild(aviso);

        var milisegundos = duracion || (tipo === 'error' ? 7000 : 5000);
        temporizador = window.setTimeout(quitar, milisegundos);
        return aviso;
    }

    window.cambellToast = mostrar;

    function inicializar() {
        var banners = document.querySelectorAll('[data-toast]');
        for (var i = 0; i < banners.length; i++) {
            var banner = banners[i];
            var tipo = banner.getAttribute('data-toast') === 'error' ? 'error' : 'ok';
            mostrar(banner.textContent, tipo);
            // El mensaje sigue en el DOM para quien navega sin JavaScript.
            banner.classList.add('dnon');
        }

        document.addEventListener('cambell:toast', function (evento) {
            var datos = evento.detail || {};
            mostrar(datos.mensaje, datos.tipo);
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', inicializar);
    } else {
        inicializar();
    }
})();
