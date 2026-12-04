/* Menú de cuenta compartido: accesible con teclado, Escape y clic fuera. */
(function () {
    'use strict';

    var ENFOCABLES = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

    function listaEnfocables(panel) {
        return Array.prototype.slice.call(panel.querySelectorAll(ENFOCABLES)).filter(function (elemento) {
            return elemento.offsetParent !== null || elemento === document.activeElement;
        });
    }

    function ligar(boton) {
        var id = boton.getAttribute('aria-controls') || boton.getAttribute('data-menu');
        var panel = document.getElementById(id);
        if (!panel) { return; }

        var etiquetaCerrada = boton.getAttribute('aria-label') || 'Abrir menú de cuenta';
        var etiquetaAbierta = 'Cerrar menú de cuenta';

        function cerrar(devolverFoco) {
            panel.hidden = true;
            boton.setAttribute('aria-expanded', 'false');
            boton.setAttribute('aria-label', etiquetaCerrada);
            if (devolverFoco) { boton.focus(); }
        }

        function posicionar() {
            var rect = boton.getBoundingClientRect();
            var ancho = panel.offsetWidth;
            var maxDerecha = Math.max(16, window.innerWidth - ancho - 16);
            var derecha = Math.min(Math.max(window.innerWidth - rect.right, 16), maxDerecha);
            panel.style.top = Math.round(rect.bottom + 6) + 'px';
            panel.style.right = Math.round(derecha) + 'px';
        }

        function abrir() {
            panel.hidden = false;
            posicionar();
            boton.setAttribute('aria-expanded', 'true');
            boton.setAttribute('aria-label', etiquetaAbierta);
            var primero = listaEnfocables(panel)[0];
            if (primero) { primero.focus(); }
        }

        function moverFoco(paso) {
            var items = listaEnfocables(panel);
            if (!items.length) { return; }
            var actual = items.indexOf(document.activeElement);
            var siguiente = (actual + paso + items.length) % items.length;
            items[siguiente].focus();
        }

        boton.addEventListener('click', function (evento) {
            evento.stopPropagation();
            if (panel.hidden) { abrir(); } else { cerrar(true); }
        });

        document.addEventListener('click', function (evento) {
            if (!panel.hidden && !panel.contains(evento.target) && evento.target !== boton) {
                cerrar(false);
            }
        });

        document.addEventListener('keydown', function (evento) {
            if (panel.hidden) { return; }
            if (evento.key === 'Escape') {
                evento.stopPropagation();
                cerrar(true);
                return;
            }
            if (!panel.contains(document.activeElement)) { return; }
            if (evento.key === 'ArrowDown' || evento.key === 'ArrowUp') {
                evento.preventDefault();
                moverFoco(evento.key === 'ArrowDown' ? 1 : -1);
            }
        });

        window.addEventListener('resize', function () {
            if (!panel.hidden) { posicionar(); }
        });
    }

    function inicializar() {
        var botones = document.querySelectorAll('[data-menu]');
        for (var i = 0; i < botones.length; i++) {
            ligar(botones[i]);
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', inicializar);
    } else {
        inicializar();
    }
})();
