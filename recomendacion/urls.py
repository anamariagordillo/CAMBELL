from django.urls import path

from . import views

app_name = "recomendacion"

urlpatterns = [
    path("solicitud/<int:solicitud_id>", views.ver, name="ver"),
    path("solicitud/<int:solicitud_id>/regenerar", views.regenerar, name="regenerar"),
]
