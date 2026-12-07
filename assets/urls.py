from django.urls import path
from . import views
from .asset_workflow_views import (
    AssetRequestView, ApproveAssetAssignmentView, ReturnAssetView,
)

app_name = "assets"

urlpatterns = [
    path("", views.AssetListView.as_view(), name="index"),
    path("create/", views.AssetCreateView.as_view(), name="create"),
    path("export/", views.export_assets, name="export"),
    path("<int:pk>/", views.AssetDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.AssetUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.AssetDeleteView.as_view(), name="delete"),
    # Workflow
    path("request/", AssetRequestView.as_view(), name="request"),
    path("assignment/<int:pk>/approve/", ApproveAssetAssignmentView.as_view(), name="approve_assignment"),
    path("assignment/<int:pk>/return/", ReturnAssetView.as_view(), name="return"),
]
