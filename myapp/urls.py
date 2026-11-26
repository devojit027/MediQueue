from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home-page"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("patientDashboard/", views.patientDashboard, name="patient-page"),
    path("patientDashboard/cancel/<int:appt_id>/", views.cancel_appointment, name="cancel-appointment"),
    path("doctorDashboard/", views.doctorDashboard, name="doctor-page"),
    path("doctorDashboard/confirm/<int:appt_id>/", views.confirm_appointment, name="confirm-appointment"),
]