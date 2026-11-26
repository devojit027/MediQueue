from django.contrib import admin
from .models import Appointment, Doctor, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "phone")
    list_filter = ("role",)
    search_fields = ("user__username", "user__email", "phone")


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("name", "specialty", "experience_years", "rating", "fee", "user")
    list_filter = ("specialty",)
    search_fields = ("name", "specialty", "qualifications")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("patient", "doctor", "date", "time", "status", "created_at")
    list_filter = ("status", "date")
    search_fields = ("patient__username", "patient__email", "doctor__name", "reason")