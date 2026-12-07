app_name = "core"

from django.urls import path
from . import views
from .features_views import FeaturesCatalogView

urlpatterns = [
    path("ping/", views.ping, name="ping"),
    path("features/", FeaturesCatalogView.as_view(), name="features"),
]
