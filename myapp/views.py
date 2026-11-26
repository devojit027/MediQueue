from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from .models import Appointment, Doctor, UserProfile


def home(request):
    doctors = Doctor.objects.all()
    return render(request, "home.html", {"doctors": doctors})


def register_view(request):
    if request.method == "POST":
        role = request.POST.get("role", "patient").strip().lower()
        if role not in ("patient", "doctor"):
            role = "patient"

        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip().lower()
        phone = request.POST.get("phone", "").strip()
        password = request.POST.get("password", "")

        if not name or not email or not password:
            messages.error(request, "Name, email, and password are required.")
            return redirect("home-page")

        if len(password) < 6:
            messages.error(request, "Password must be at least 6 characters.")
            return redirect("home-page")

        if (
            User.objects.filter(username__iexact=email).exists()
            or User.objects.filter(email__iexact=email).exists()
        ):
            messages.error(request, "An account with this email already exists.")
            return redirect("home-page")

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=name,
        )
        UserProfile.objects.create(user=user, role=role, phone=phone)

        if role == "doctor":
            Doctor.objects.get_or_create(
                user=user,
                defaults={
                    "name": name if name.lower().startswith("dr.") else f"Dr. {name}",
                    "specialty": "General Physician",
                    "qualifications": "MBBS",
                    "experience_years": 1,
                    "rating": 4.8,
                    "fee": 500,
                },
            )

        login(request, user)
        messages.success(request, "Account created successfully.")

        if role == "doctor":
            return redirect("doctor-page")
        return redirect("patient-page")

    return redirect("home-page")


def login_view(request):
    if request.method == "POST":
        role = request.POST.get("role", "patient").strip().lower()
        identifier = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")

        if not identifier or not password:
            messages.error(request, "Please enter both email and password.")
            return redirect("home-page")

        user = authenticate(request, username=identifier, password=password)
        if user is None:
            matched_user = User.objects.filter(username__iexact=identifier).first()
            if matched_user is None:
                matched_user = User.objects.filter(email__iexact=identifier).first()
            if matched_user is not None:
                user = authenticate(
                    request, username=matched_user.username, password=password
                )

        if user is None:
            messages.error(request, "Invalid email or password.")
            return redirect("home-page")

        profile, _ = UserProfile.objects.get_or_create(user=user)
        if profile.role != role:
            messages.error(
                request,
                f"This account is registered as a {profile.role}, not a {role}.",
            )
            return redirect("home-page")

        login(request, user)
        messages.success(
            request, f"Welcome back, {user.first_name or user.username}!"
        )
        if role == "doctor":
            return redirect("doctor-page")
        return redirect("patient-page")

    return redirect("home-page")


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("home-page")


@login_required(login_url="home-page")
def patientDashboard(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != "patient":
        return redirect("doctor-page")

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "book":
            doctor_id = request.POST.get("doctor_id")
            raw_date = request.POST.get("date", "")
            appt_date = parse_date(raw_date)
            appt_time = request.POST.get("time", "").strip()
            reason = request.POST.get("reason", "").strip()

            if not doctor_id or not appt_date or not appt_time or not reason:
                messages.error(request, "Please complete all appointment fields.")
                return redirect("patient-page")

            doctor = get_object_or_404(Doctor, id=doctor_id)
            Appointment.objects.create(
                patient=request.user,
                doctor=doctor,
                name=request.user.first_name or request.user.username,
                date=appt_date,
                time=appt_time,
                reason=reason,
                status="Pending",
            )
            messages.success(request, "Appointment request submitted.")
            return redirect("patient-page")

        elif action == "profile":
            new_name = request.POST.get("name", "").strip()
            new_email = request.POST.get("email", "").strip().lower()
            new_phone = request.POST.get("phone", "").strip()

            if not new_name or not new_email:
                messages.error(request, "Name and email cannot be empty.")
                return redirect("patient-page")

            if (
                User.objects.filter(username__iexact=new_email)
                .exclude(pk=request.user.pk)
                .exists()
            ):
                messages.error(
                    request, "That email is already in use by another account."
                )
                return redirect("patient-page")

            request.user.first_name = new_name
            request.user.email = new_email
            request.user.username = new_email
            request.user.save()

            profile.phone = new_phone
            profile.save()
            messages.success(request, "Profile updated.")
            return redirect("patient-page")

        elif action == "password":
            old_pw = request.POST.get("old_password", "")
            new_pw = request.POST.get("new_password", "")
            if not request.user.check_password(old_pw):
                messages.error(request, "Current password is incorrect.")
            elif len(new_pw) < 6:
                messages.error(
                    request, "New password must be at least 6 characters."
                )
            else:
                request.user.set_password(new_pw)
                request.user.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, "Password updated.")
            return redirect("patient-page")

    doctors = Doctor.objects.all()
    appointments = (
        Appointment.objects.filter(patient=request.user)
        .select_related("doctor")
        .order_by("-created_at")
    )
    return render(
        request,
        "patientProfile.html",
        {
            "profile": profile,
            "doctors": doctors,
            "appointments": appointments,
        },
    )


@login_required(login_url="home-page")
def cancel_appointment(request, appt_id):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != "patient":
        return redirect("doctor-page")

    appt = get_object_or_404(Appointment, id=appt_id, patient=request.user)
    if request.method == "POST":
        appt.status = "Cancelled"
        appt.save()
        messages.info(request, "Appointment cancelled.")
    return redirect("patient-page")


@login_required(login_url="home-page")
def doctorDashboard(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != "doctor":
        return redirect("patient-page")

    doctor = Doctor.objects.filter(user=request.user).first()
    if doctor:
        confirmed = (
            Appointment.objects.filter(doctor=doctor, status="Confirmed")
            .select_related("patient")
            .order_by("date", "time")
        )
        pending = (
            Appointment.objects.filter(doctor=doctor, status="Pending")
            .select_related("patient")
            .order_by("date", "time")
        )
    else:
        confirmed = Appointment.objects.none()
        pending = Appointment.objects.none()

    return render(
        request,
        "doctorProfile.html",
        {
            "profile": profile,
            "doctor": doctor,
            "confirmed_appointments": confirmed,
            "pending_appointments": pending,
        },
    )


@login_required(login_url="home-page")
def confirm_appointment(request, appt_id):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if profile.role != "doctor":
        return redirect("patient-page")

    doctor = get_object_or_404(Doctor, user=request.user)
    appt = get_object_or_404(Appointment, id=appt_id, doctor=doctor)
    if request.method == "POST":
        appt.status = "Confirmed"
        appt.save()
        messages.success(
            request,
            f"Appointment with {appt.patient.first_name or appt.patient.username} confirmed.",
        )
    return redirect("doctor-page")