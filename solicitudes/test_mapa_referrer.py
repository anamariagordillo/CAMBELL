"""Causa del 403 de los tiles: el navegador debe enviar el origen al proveedor."""
from django.conf import settings
from django.test import SimpleTestCase


class MapaReferrerTests(SimpleTestCase):
    def test_el_referrer_de_origen_se_envia_a_openstreetmap(self):
        # "same-origin" hacía que el navegador omitiera el Referer en los tiles
        # externos; OSM lo exige para identificar a quien los consume.
        self.assertEqual(
            settings.SECURE_REFERRER_POLICY, "strict-origin-when-cross-origin"
        )
