from django.urls import path
from . import views
from .calendar_views import (
    MeetingRoomIndexView, RoomBookingCreateView,
    FacilityRequestCreateView, FacilityRequestsView,
    VisitorCheckInView,
)

app_name = "visitors"

urlpatterns = [
    path("", views.VisitorListView.as_view(), name="index"),
    path("create/", views.VisitorCreateView.as_view(), name="create"),
    path("export/", views.export_visitors, name="export"),
    path("<int:pk>/", views.VisitorDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.VisitorUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.VisitorDeleteView.as_view(), name="delete"),
    path("<int:pk>/check/", VisitorCheckInView.as_view(), name="check_in"),
    # Meeting rooms
    path("rooms/", MeetingRoomIndexView.as_view(), name="rooms"),
    path("rooms/book/", RoomBookingCreateView.as_view(), name="room_book"),
    # Facilities
    path("facilities/", FacilityRequestsView.as_view(), name="facilities"),
    path("facilities/new/", FacilityRequestCreateView.as_view(), name="facility_new"),
]
