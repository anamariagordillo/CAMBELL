/* Validación en vivo sin librerías externas.
 *
 * Solo actúa en formularios marcados con data-validar. La regla del navegador
 * (required, minlength, maxlength, pattern, type=email) es la misma que se
 * comprueba en el servidor; aquí solo se muestra antes de enviar.
 */
(function () {
    'use strict';

    var Mensajes = {
        requerido: 'Este campo es obligatorio.',
        longitud: 'Usa entre {min} y {max} caracteres.',
        minimo: 'Escribe al menos {min} caracteres.',
        numeroMinimo: 'El valor mínimo es {min}.',
        numeroMaximo: 'El valor máximo es {max}.',
        correo: 'Escribe un correo válido, por ejemplo nombre@correo.com.',
        patron: 'Revisa el formato del campo.',
        archivo: 'Selecciona un archivo válido.',
        igual: 'Las contraseñas no coinciden.'
    };

    function texto(mensaje, datos) {
        return mensaje.replace(/\{(\w+)\}/g, function (_, clave) {
            return datos && datos[clave] !== undefined ? datos[clave] : '';
        });
    }

    function mensajeDe(campo) {
        var mensaje = campo.getAttribute('data-mensaje');
        if (!mensaje) {
            mensaje = campo.getAttribute('title') || '';
        }
        return mensaje || Mensajes.patron;
    }

    function crearError(campo) {
        var nombre = campo.name || campo.id || 'campo';
        var id = 'error_' + nombre.replace(/[^A-Za-z0-9_-]/g, '_');
        var small = document.getElementById(id);
        if (!small) {
            small = document.createElement('small');
            small.className = 'error-campo dnon';
            small.id = id;
            small.setAttribute('aria-live', 'polite');
            campo.parentNode.insertBefore(small, campo.nextSibling);
        }
        var descrito = campo.getAttribute('aria-describedby') || '';
        if (descrito.indexOf(id) === -1) {
            campo.setAttribute('aria-describedby', (descrito + ' ' + id).trim());
        }
        return small;
    }

    function marcar(campo, mensaje, mostrar) {
        var error = crearError(campo);
        if (mensaje && mostrar) {
            campo.classList.remove('valido');
            campo.classList.add('invalido');
            campo.setAttribute('aria-invalid', 'true');
            error.textContent = mensaje;
            error.classList.remove('dnon');
        } else if (mensaje) {
            campo.setAttribute('aria-invalid', 'true');
        } else {
            campo.classList.remove('invalido');
            campo.classList.add('valido');
            campo.setAttribute('aria-invalid', 'false');
            error.textContent = '';
            error.classList.add('dnon');
        }
        return !mensaje;
    }

    function validarCampo(campo, mostrar) {
        if (campo.disabled || campo.type === 'hidden' || campo.type === 'button' ||
            campo.type === 'submit' || campo.type === 'reset' ||
            campo.getAttribute('data-no-validar') !== null) {
            return true;
        }
        if (campo.type === 'checkbox' || campo.type === 'radio') {
            if (campo.required && !campo.checked) {
                return marcar(campo, Mensajes.requerido, mostrar);
            }
            return marcar(campo, '', mostrar);
        }
        var valor = (campo.value || '').trim();
        if (campo.required && !valor) {
            return marcar(campo, Mensajes.requerido, mostrar);
        }
        if (!valor && !campo.required) {
            return marcar(campo, '', mostrar);
        }
        var min = parseInt(campo.getAttribute('minlength'), 10);
        var max = parseInt(campo.getAttribute('maxlength'), 10);
        if (!isNaN(min) && valor.length < min) {
            return marcar(campo, texto(Mensajes.minimo, { min: min }), mostrar);
        }
        if (!isNaN(max) && valor.length > max) {
            return marcar(campo, texto(Mensajes.longitud, { min: min || 0, max: max }), mostrar);
        }
        if (campo.type === 'number' && valor) {
            var numero = Number(valor);
            var numeroMin = parseFloat(campo.getAttribute('min'));
            var numeroMax = parseFloat(campo.getAttribute('max'));
            if (!isFinite(numero)) {
                return marcar(campo, mensajeDe(campo), mostrar);
            }
            if (!isNaN(numeroMin) && numero < numeroMin) {
                return marcar(
                    campo,
                    campo.getAttribute('data-mensaje') || texto(Mensajes.numeroMinimo, { min: numeroMin }),
                    mostrar
                );
            }
            if (!isNaN(numeroMax) && numero > numeroMax) {
                return marcar(campo, texto(Mensajes.numeroMaximo, { max: numeroMax }), mostrar);
            }
        }
        if (campo.type === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(valor)) {
            return marcar(campo, Mensajes.correo, mostrar);
        }
        if (campo.pattern && valor && !new RegExp('^(?:' + campo.pattern + ')$').test(valor)) {
            return marcar(campo, mensajeDe(campo), mostrar);
        }
        var igualA = campo.getAttribute('data-igual-a');
        if (igualA) {
            var otro = document.getElementById(igualA);
            // Solo se compara cuando ambas contraseñas tienen algo escrito: un
            // campo vacío se avisa como obligatorio, nunca como "no coincide".
            if (otro && valor && otro.value && valor !== otro.value) {
                return marcar(campo, Mensajes.igual, mostrar);
            }
        }
        if (campo.type === 'file' && campo.required && !campo.files.length) {
            return marcar(campo, Mensajes.archivo, mostrar);
        }
        return marcar(campo, '', mostrar);
    }

    function camposDe(formulario) {
        return formulario.querySelectorAll('input, select, textarea');
    }

    /* Fortaleza: los mismos cuatro requisitos que config.validadores.limpiar_password. */
    function medirFortaleza(valor) {
        var requisitos = [
            {
                listo: valor.length >= 10 && valor.length <= 64,
                pendiente: 'entre 10 y 64 caracteres'
            },
            {
                listo: /[a-z]/.test(valor) && /[A-Z]/.test(valor),
                pendiente: 'una mayúscula y una minúscula'
            },
            {
                listo: /[0-9]/.test(valor),
                pendiente: 'un número'
            },
            {
                listo: /[^A-Za-z0-9\s]/.test(valor) && !/\s/.test(valor),
                pendiente: 'un símbolo y ningún espacio'
            }
        ];
        var puntos = requisitos.filter(function (r) { return r.listo; }).length;
        // Cuatro niveles pedidos por el equipo: Mala, Débil, Segura y Excelente.
        var niveles = ['Mala', 'Débil', 'Segura', 'Excelente'];
        var indice = puntos <= 1 ? 0 : puntos === 2 ? 1 : puntos === 3 ? 2 : 3;
        var pendientes = requisitos.filter(function (r) { return !r.listo; })
            .map(function (r) { return r.pendiente; });
        return {
            puntos: puntos,
            nivel: indice + 1,
            etiqueta: niveles[indice],
            pendientes: pendientes
        };
    }
    window.cambellFortaleza = medirFortaleza;

    function actualizarFortaleza(campo) {
        var id = campo.getAttribute('data-fortaleza');
        var barras = document.querySelectorAll('#' + id + '-barras span');
        var textoElemento = document.getElementById(id + '-texto');
        var resultado = medirFortaleza(campo.value || '');
        for (var i = 0; i < barras.length; i++) {
            barras[i].className = i < resultado.nivel ? 'activa nivel' + resultado.nivel : '';
        }
        if (textoElemento) {
            textoElemento.textContent = resultado.puntos === 4
                ? 'Excelente. Tu contraseña cumple todos los requisitos.'
                : resultado.etiqueta + '. Falta: ' + resultado.pendientes.join(', ') + '.';
        }
    }

    function marcarErroresDelServidor() {
        var errores = document.querySelectorAll('small.error-campo');
        for (var i = 0; i < errores.length; i++) {
            var error = errores[i];
            if (!error.textContent.trim() || error.id.indexOf('error_') !== 0) { continue; }
            var nombre = error.id.slice('error_'.length);
            var campo = document.querySelector('[name="' + nombre + '"]');
            if (campo) {
                campo.classList.add('invalido');
                campo.setAttribute('aria-invalid', 'true');
                var descrito = campo.getAttribute('aria-describedby') || '';
                if (descrito.indexOf(error.id) === -1) {
                    campo.setAttribute('aria-describedby', (descrito + ' ' + error.id).trim());
                }
            }
        }
    }

    function validarFormulario(formulario) {
        var primero = null;
        var camposFormulario = camposDe(formulario);
        for (var i = 0; i < camposFormulario.length; i++) {
            if (!validarCampo(camposFormulario[i], true) && !primero) {
                primero = camposFormulario[i];
            }
        }
        return primero;
    }
    window.cambellValidarFormulario = validarFormulario;

    function enlazar() {
        marcarErroresDelServidor();
        var formularios = document.querySelectorAll('form[data-validar]');
        for (var f = 0; f < formularios.length; f++) {
            (function (formulario) {
                var campos = camposDe(formulario);
                for (var i = 0; i < campos.length; i++) {
                    (function (campo) {
                        if (campo.getAttribute('data-fortaleza')) {
                            campo.addEventListener('input', function () { actualizarFortaleza(campo); });
                            actualizarFortaleza(campo);
                        }
                        campo.addEventListener('blur', function () { validarCampo(campo, true); });
                        campo.addEventListener('input', function () {
                            if (campo.classList.contains('invalido')) { validarCampo(campo, true); }
                        });
                        campo.addEventListener('change', function () { validarCampo(campo, true); });
                    })(campos[i]);
                }
                formulario.addEventListener('submit', function (evento) {
                    var primero = validarFormulario(formulario);
                    if (primero) {
                        evento.preventDefault();
                        primero.focus();
                        return;
                    }
                    // Los formularios con data-ajax delegan el envío a su propio
                    // script para poder mostrar errores de red/servidor sin
                    // abandonar la pantalla. La validación ya terminó aquí.
                    if (formulario.hasAttribute('data-ajax')) {
                        evento.preventDefault();
                        formulario.dispatchEvent(new CustomEvent('cambell:enviar', {
                            bubbles: true,
                            detail: { formulario: formulario }
                        }));
                    }
                });
            })(formularios[f]);
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', enlazar);
    } else {
        enlazar();
    }
})();
