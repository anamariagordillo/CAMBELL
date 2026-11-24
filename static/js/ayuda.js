/* Asistente flotante: abre y cierra el panel sin servicios externos. */
(function () {
    'use strict';

    function inicializar() {
        var boton = document.getElementById('btnAyuda');
        var panel = document.getElementById('panelAyuda');
        if (!boton || !panel) { return; }

        function cerrar() {
            panel.hidden = true;
            boton.setAttribute('aria-expanded', 'false');
            boton.setAttribute('aria-label', 'Abrir ayuda de Cambell');
        }

        boton.addEventListener('click', function (evento) {
            evento.stopPropagation();
            var abrir = panel.hidden;
            panel.hidden = !abrir;
            boton.setAttribute('aria-expanded', abrir ? 'true' : 'false');
            boton.setAttribute('aria-label', abrir ? 'Cerrar ayuda de Cambell' : 'Abrir ayuda de Cambell');
            if (abrir) {
                var primerEnlace = panel.querySelector('a, summary');
                if (primerEnlace) { primerEnlace.focus(); }
            }
        });

        document.addEventListener('click', function (evento) {
            if (!panel.hidden && !panel.contains(evento.target) && evento.target !== boton) {
                cerrar();
            }
        });

        document.addEventListener('keydown', function (evento) {
            if (evento.key === 'Escape' && !panel.hidden) {
                cerrar();
                boton.focus();
            }
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', inicializar);
    } else {
        inicializar();
    }
})();
