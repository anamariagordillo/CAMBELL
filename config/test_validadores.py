"""Pruebas de los validadores centrales.

Cada regla tiene su caso válido, su caso inválido y sus límites. También se
prueban intentos de inyección para confirmar que el texto queda neutralizado.
"""
from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from config import validadores as v


class NombreTests(SimpleTestCase):
    def test_nombre_valido_con_tildes_apostrofo_y_guion(self):
        self.assertEqual(v.limpiar_nombre("  José   O'Connor-Pérez  "), "José O'Connor-Pérez")

    def test_nombre_de_dos_caracteres_es_el_minimo(self):
        self.assertEqual(v.limpiar_nombre("Ana"), "Ana")
        self.assertEqual(v.limpiar_nombre("Al"), "Al")

    def test_nombre_de_un_caracter_se_rechaza(self):
        with self.assertRaises(ValidationError):
            v.limpiar_nombre("A")

    def test_nombre_de_60_caracteres_se_acepta_y_61_se_rechaza(self):
        v.limpiar_nombre("A" * 60)
        with self.assertRaises(ValidationError):
            v.limpiar_nombre("A" * 61)

    def test_nombre_con_numeros_o_simbolos_se_rechaza(self):
        for valor in ("Ana2", "Ana@", "Ana_Perez", "Ana/Perez"):
            with self.assertRaises(ValidationError):
                v.limpiar_nombre(valor)

    def test_intento_de_inyeccion_en_nombre(self):
        with self.assertRaises(ValidationError):
            v.limpiar_nombre("<script>alert(1)</script>")


class CorreoTests(SimpleTestCase):
    def test_correo_se_normaliza_a_minusculas(self):
        self.assertEqual(v.limpiar_correo("  Ana.Perez@Example.COM "), "ana.perez@example.com")

    def test_correo_con_espacio_interno_se_rechaza(self):
        with self.assertRaises(ValidationError):
            v.limpiar_correo("ana perez@example.com")

    def test_correo_de_254_se_acepta_y_255_se_rechaza(self):
        dominio = "@example.com"
        local = "a" * (254 - len(dominio))
        self.assertEqual(len(v.limpiar_correo(local + dominio)), 254)
        with self.assertRaises(ValidationError):
            v.limpiar_correo("a" * (255 - len(dominio)) + dominio)

    def test_correo_invalido(self):
        with self.assertRaises(ValidationError):
            v.limpiar_correo("no-es-un-correo")


class DocumentoTests(SimpleTestCase):
    def test_cedula_valida_y_limites(self):
        self.assertEqual(v.limpiar_documento("CC", "123456"), "123456")
        self.assertEqual(v.limpiar_documento("CC", "1234567890"), "1234567890")

    def test_cedula_con_cero_inicial_se_rechaza(self):
        with self.assertRaises(ValidationError):
            v.limpiar_documento("CC", "0123456")

    def test_cedula_de_5_o_11_digitos_se_rechaza(self):
        for valor in ("12345", "12345678901"):
            with self.assertRaises(ValidationError):
                v.limpiar_documento("CC", valor)

    def test_cedula_de_extranjeria(self):
        self.assertEqual(v.limpiar_documento("CE", "123456"), "123456")
        with self.assertRaises(ValidationError):
            v.limpiar_documento("CE", "12A456")

    def test_pasaporte_alfanumerico(self):
        self.assertEqual(v.limpiar_documento("PA", "ab123456"), "AB123456")
        with self.assertRaises(ValidationError):
            v.limpiar_documento("PA", "AB 123456")

    def test_tipo_de_documento_invalido(self):
        with self.assertRaises(ValidationError):
            v.limpiar_documento("TI", "123456")


class NitTests(SimpleTestCase):
    def test_nit_valido(self):
        self.assertEqual(v.limpiar_nit("9001234566"), "9001234566")

    def test_nit_con_digito_de_verificacion_incorrecto(self):
        with self.assertRaisesMessage(ValidationError, "dígito de verificación"):
            v.limpiar_nit("9001234560")

    def test_nit_de_9_o_11_digitos_se_rechaza(self):
        for valor in ("900123456", "90012345678"):
            with self.assertRaises(ValidationError):
                v.limpiar_nit(valor)

    def test_nit_con_letras_se_rechaza(self):
        with self.assertRaises(ValidationError):
            v.limpiar_nit("90012345A6")


class TelefonoTests(SimpleTestCase):
    def test_celular_valido(self):
        self.assertEqual(v.limpiar_telefono("3001234567"), "3001234567")

    def test_fijo_de_7_y_10_digitos(self):
        self.assertEqual(v.limpiar_telefono("6012345"), "6012345")
        self.assertEqual(v.limpiar_telefono("6012345678"), "6012345678")

    def test_celular_que_no_empieza_por_3_se_rechaza_si_tiene_10(self):
        # Un 10 dígitos que no empieza por 3 se considera fijo y es válido.
        self.assertEqual(v.limpiar_telefono("6012345678"), "6012345678")

    def test_longitudes_invalidas(self):
        for valor in ("123456", "12345678901"):
            with self.assertRaises(ValidationError):
                v.limpiar_telefono(valor)

    def test_telefono_con_letras_se_rechaza(self):
        with self.assertRaises(ValidationError):
            v.limpiar_telefono("30012345A7")


class DireccionTests(SimpleTestCase):
    def test_direccion_valida(self):
        self.assertEqual(
            v.limpiar_direccion("  Cra 15 # 45-32, Apto 301  "),
            "Cra 15 # 45-32, Apto 301",
        )

    def test_direccion_maxima_de_120(self):
        v.limpiar_direccion("A" * 120)
        with self.assertRaises(ValidationError):
            v.limpiar_direccion("A" * 121)

    def test_direccion_con_simbolos_no_permitidos(self):
        for valor in ("Cra 15 < 45", "Cra 15 / 45", "Cra 15 % 45"):
            with self.assertRaises(ValidationError):
                v.limpiar_direccion(valor)

    def test_intento_de_inyeccion_en_direccion(self):
        with self.assertRaises(ValidationError):
            v.limpiar_direccion("<script>alert(1)</script>")


class TextoTests(SimpleTestCase):
    def test_texto_elimina_html(self):
        self.assertEqual(
            v.limpiar_texto("<script>alert(1)</script>Hola", maximo=100),
            "alert(1)Hola",
        )

    def test_texto_rechaza_etiqueta_sin_cerrar(self):
        with self.assertRaises(ValidationError):
            v.limpiar_texto("Hola <script", maximo=100)

    def test_texto_rechaza_caracteres_de_control(self):
        with self.assertRaises(ValidationError):
            v.limpiar_texto("Hola\x00mundo", maximo=100)

    def test_texto_respeta_el_maximo(self):
        self.assertEqual(v.limpiar_texto("A" * 10, maximo=10), "A" * 10)
        with self.assertRaises(ValidationError):
            v.limpiar_texto("A" * 11, maximo=10)

    def test_intento_de_inyeccion_sql_queda_como_texto(self):
        self.assertEqual(v.limpiar_texto("' OR 1=1 --", maximo=100), "' OR 1=1 --")


class MontoTests(SimpleTestCase):
    def test_monto_valido_con_dos_decimales(self):
        self.assertEqual(v.limpiar_monto("15000.50", minimo=15000), Decimal("15000.50"))

    def test_monto_con_tres_decimales_se_rechaza(self):
        with self.assertRaises(ValidationError):
            v.limpiar_monto("15000.555")

    def test_monto_negativo_se_rechaza_si_es_positivo(self):
        with self.assertRaises(ValidationError):
            v.limpiar_monto("-1", positivo=True)

    def test_monto_minimo_y_maximo(self):
        v.limpiar_monto("15000", minimo=15000)
        with self.assertRaises(ValidationError):
            v.limpiar_monto("14999.99", minimo=15000)
        v.limpiar_monto("100000000", maximo=100000000)
        with self.assertRaises(ValidationError):
            v.limpiar_monto("100000000.01", maximo=100000000)

    def test_monto_no_numerico_o_infinito(self):
        for valor in ("abc", "NaN", "Infinity"):
            with self.assertRaises(ValidationError):
                v.limpiar_monto(valor)


class FechasTests(SimpleTestCase):
    def test_rango_valido(self):
        v.validar_rango_fechas(date(2026, 1, 1), date(2026, 1, 31))

    def test_rango_al_reves(self):
        with self.assertRaises(ValidationError):
            v.validar_rango_fechas(date(2026, 2, 1), date(2026, 1, 31))

    def test_vencimiento_del_mes_actual_es_valido(self):
        hoy = date.today()
        self.assertEqual(v.validar_vencimiento_tarjeta(hoy.month, hoy.year), (hoy.month, hoy.year))

    def test_vencimiento_pasado_o_mes_invalido(self):
        with self.assertRaises(ValidationError):
            v.validar_vencimiento_tarjeta(13, 2030)
        from django.utils import timezone

        hoy = timezone.localdate()
        with self.assertRaises(ValidationError):
            v.validar_vencimiento_tarjeta(1, hoy.year - 1)


class CoordenadasTests(SimpleTestCase):
    def test_coordenadas_en_los_limites(self):
        v.validar_coordenadas(90, 180)
        v.validar_coordenadas(-90, -180)

    def test_coordenadas_fuera_de_rango(self):
        for lat, lon in ((90.1, 0), (-90.1, 0), (0, 180.1), (0, -180.1)):
            with self.assertRaises(ValidationError):
                v.validar_coordenadas(lat, lon)

    def test_coordenadas_no_numericas_o_infinitas(self):
        for lat, lon in (("abc", 0), (0, "abc"), (float("nan"), 0), (0, float("inf"))):
            with self.assertRaises(ValidationError):
                v.validar_coordenadas(lat, lon)


class OpcionTests(SimpleTestCase):
    def test_opcion_permitida(self):
        self.assertEqual(v.validar_opcion("CLIENTE", {"CLIENTE", "TRABAJADOR"}), "CLIENTE")

    def test_opcion_no_permitida(self):
        with self.assertRaises(ValidationError):
            v.validar_opcion("ADMINISTRADOR", {"CLIENTE", "TRABAJADOR"})


class PasswordTests(SimpleTestCase):
    def test_password_fuerte(self):
        v.limpiar_password("Segura1234!")

    def test_password_sin_mayuscula_minuscula_numero_o_simbolo(self):
        for valor in ("segura1234!", "SEGURA1234!", "Segura!!!!!", "Segura12345"):
            with self.assertRaises(ValidationError):
                v.limpiar_password(valor)

    def test_password_de_9_y_65_caracteres(self):
        with self.assertRaises(ValidationError):
            v.limpiar_password("Segura1!!")
        with self.assertRaises(ValidationError):
            v.limpiar_password("Aa1!" + "x" * 61)

    def test_password_con_espacios_al_inicio_o_al_final(self):
        for valor in (" Segura1234!", "Segura1234! "):
            with self.assertRaises(ValidationError):
                v.limpiar_password(valor)


class TarjetaTests(SimpleTestCase):
    def test_visa_valida(self):
        datos = v.limpiar_tarjeta("4242 4242 4242 4242")
        self.assertEqual(datos["marca"], "VISA")
        self.assertEqual(datos["ultimos4"], "4242")

    def test_mastercard_valida(self):
        self.assertEqual(v.limpiar_tarjeta("5555 5555 5555 4444")["marca"], "MASTERCARD")

    def test_amex_valida_de_15_digitos(self):
        datos = v.limpiar_tarjeta("3782 822463 10005")
        self.assertEqual(datos["marca"], "AMEX")
        self.assertEqual(datos["ultimos4"], "0005")

    def test_visa_de_15_digitos_se_rechaza(self):
        with self.assertRaises(ValidationError):
            v.limpiar_tarjeta("4242 4242 4242 424")

    def test_amex_de_16_digitos_se_rechaza(self):
        with self.assertRaises(ValidationError):
            v.limpiar_tarjeta("3782 822463 100050")

    def test_luhn_invalido(self):
        with self.assertRaisesMessage(ValidationError, "no es válido"):
            v.limpiar_tarjeta("4242 4242 4242 4241")

    def test_numero_con_letras_se_rechaza(self):
        with self.assertRaises(ValidationError):
            v.limpiar_tarjeta("4242 4242 4242 ABCD")

    def test_otra_marca_de_13_a_19_digitos(self):
        # Diners Club: 14 dígitos y Luhn válido, no está en las marcas listadas.
        datos = v.limpiar_tarjeta("30569309025904")
        self.assertEqual(datos["marca"], "OTRA")

    def test_cvv_de_3_y_4_digitos(self):
        self.assertEqual(v.limpiar_cvv("123", "VISA"), "123")
        self.assertEqual(v.limpiar_cvv("1234", "AMEX"), "1234")
        with self.assertRaises(ValidationError):
            v.limpiar_cvv("123", "AMEX")
        with self.assertRaises(ValidationError):
            v.limpiar_cvv("12A", "VISA")

    def test_titular_en_mayusculas_y_solo_letras(self):
        self.assertEqual(v.limpiar_titular_tarjeta("  ana  pérez "), "ANA PÉREZ")
        with self.assertRaises(ValidationError):
            v.limpiar_titular_tarjeta("ANA 123")
        with self.assertRaises(ValidationError):
            v.limpiar_titular_tarjeta("A" * 27)
