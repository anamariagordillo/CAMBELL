/* Chips de filtros activos: muestran el valor elegido y lo quitan de la URL.
 *
 * Solo trabaja sobre el DOM y el querystring; no envía nada al servidor ni
 * modifica la lógica de los filtros. El menú de exportación es un <details>
 * nativo, así que no necesita JavaScript.
 */
(function () {
    'use strict';

    function valorDelControl(formulario, nombre) {
        var control = formulario.querySelector('[name="' + nombre + '"]');
        if (!control) { return ''; }
        if (control.tagName === 'SELECT') {
            var opcion = control.options[control.selectedIndex];
            return opcion && opcion.value ? opcion.textContent.trim() : '';
        }
        return (control.value || '').trim();
    }

    function inicializar() {
        var contenedores = document.querySelectorAll('[data-chips]');
        for (var c = 0; c < contenedores.length; c++) {
            var contenedor = contenedores[c];
            var formulario = contenedor.closest('form');
            if (!formulario) { continue; }

            var chips = contenedor.querySelectorAll('.filtro-chip[data-filtro]');
            for (var i = 0; i < chips.length; i++) {
                (function (chip) {
                    var nombre = chip.getAttribute('data-filtro');
                    var etiqueta = chip.getAttribute('data-etiqueta') || nombre;
                    var texto = etiqueta + ': ' + (valorDelControl(formulario, nombre) || nombre);

                    chip.textContent = '';
                    var valor = document.createElement('span');
                    valor.textContent = texto;
                    var cruz = document.createElement('span');
                    cruz.setAttribute('aria-hidden', 'true');
                    cruz.textContent = ' ×';
                    chip.appendChild(valor);
                    chip.appendChild(cruz);
                    chip.setAttribute('aria-label', 'Quitar filtro ' + texto);

                    chip.addEventListener('click', function () {
                        var url = new URL(window.location.href);
                        url.searchParams.delete(nombre);
                        window.location.assign(url.pathname + url.search + url.hash);
                    });
                })(chips[i]);
            }

            if (!chips.length) { contenedor.hidden = true; }
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', inicializar);
    } else {
        inicializar();
    }
})();
