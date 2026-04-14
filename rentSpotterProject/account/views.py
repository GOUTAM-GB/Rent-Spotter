from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.files.storage import default_storage
from django.contrib import messages
from .models import PasswordReset, UserProfile, LandLord, Tenant, OtpRecord
from django.core.mail import EmailMessage
from django.conf import settings
from django.urls import reverse
from django.utils import timezone
import requests as http_requests


# ─────────────────────────────────────────
# Helper: Send Email OTP via Django SMTP
# ─────────────────────────────────────────
def send_email_otp(to_email, otp_code, username):
    subject = "RentSpotter – Your Email Verification OTP"
    body = (
        f"Hello {username},\n\n"
        f"Your RentSpotter email verification code is:\n\n"
        f"  {otp_code}\n\n"
        f"This code is valid for 10 minutes. Do NOT share it with anyone.\n\n"
        f"– The RentSpotter Team"
    )
    email_msg = EmailMessage(
        subject,
        body,
        settings.EMAIL_HOST_USER,
        [to_email],
    )
    email_msg.fail_silently = False
    email_msg.send()


# ─────────────────────────────────────────
# Helper: Send Phone OTP via Textbelt FREE  
# "textbelt" key = 1 real free SMS/day
# ─────────────────────────────────────────────────────────────────────────────
# Helper: Send Phone OTP via Fast2SMS (Free for Indian numbers)
# Sign up FREE at https://www.fast2sms.com/ → copy API key → paste in settings.py
# ─────────────────────────────────────────────────────────────────────────────
def send_phone_otp(mobile_number, otp_code):
    """
    Sends OTP SMS via Fast2SMS Quick SMS route.

    Fast2SMS API:
    - Route: 'q' (Quick SMS — no DLT template required, best for dev/OTP)
    - Accepts 10-digit Indian numbers only (no +91 prefix in API call)
    - The function automatically strips +91 or 0 prefix if present.

    Free credits are given on signup at fast2sms.com.
    Go to fast2sms.com → Dev API → copy your API key → paste in settings.py
    """
    api_key = settings.FAST2SMS_API_KEY

    # Strip country code prefix if user entered +91XXXXXXXXXX or 0XXXXXXXXXX
    number = mobile_number.strip()
    if number.startswith("+91"):
        number = number[3:]
    elif number.startswith("91") and len(number) == 12:
        number = number[2:]
    elif number.startswith("0"):
        number = number[1:]

    response = http_requests.post(
        "https://www.fast2sms.com/dev/bulkV2",
        headers={
            "authorization": api_key,
        },
        data={
            "message": (
                f"Your RentSpotter verification OTP is {otp_code}. "
                f"Valid for 10 minutes. Do NOT share this code with anyone."
            ),
            "language": "english",
            "route": "q",
            "numbers": number,
        },
        timeout=10,
    )
    result = response.json()
    # Fast2SMS returns {"return": true, "request_id": "...", "message": [...]}
    # Normalise to {"success": True/False} for consistent usage
    result["success"] = result.get("return", False)
    return result



# ─────────────────────────────────────────
# REGISTRATION – Step 1 (Form submission)
# ─────────────────────────────────────────
def RegisterView(request):

    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        mobile = request.POST.get("mobile", "").strip()
        password = request.POST.get("password", "")

        has_error = False

        # ── Validation ──────────────────────────────────
        if User.objects.filter(username=username).exists():
            has_error = True
            messages.error(request, "Username already exists.")

        if User.objects.filter(email=email).exists():
            has_error = True
            messages.error(request, "This email is already registered.")

        if len(password) < 7 or not any(ch.isdigit() for ch in password):
            has_error = True
            messages.error(request, "Password must be at least 7 characters and contain at least one number.")

        if not mobile or len(mobile) < 10:
            has_error = True
            messages.error(request, "Please enter a valid mobile number (with country code e.g. +91XXXXXXXXXX).")

        if has_error:
            return redirect("register")

        # ── Generate OTPs ────────────────────────────────
        email_otp = OtpRecord.generate_otp()
        phone_otp = OtpRecord.generate_otp()

        # Delete any previous pending records for same email/username (cleanup)
        OtpRecord.objects.filter(email=email).delete()
        OtpRecord.objects.filter(username=username).delete()

        # Save OTP record (user NOT created yet)
        otp_record = OtpRecord.objects.create(
            first_name=first_name,
            last_name=last_name,
            username=username,
            email=email,
            mobile=mobile,
            password=password,   # plain text; hashed during actual User creation
            email_otp=email_otp,
            phone_otp=phone_otp,
        )

        # ── Send Email OTP ───────────────────────────────
        try:
            send_email_otp(email, email_otp, username)
        except Exception as e:
            otp_record.delete()
            messages.error(request, f"Could not send email OTP. Please try again. ({e})")
            return redirect("register")

        # ── Send Phone OTP via Fast2SMS ──────────────────
        # ✔ When Fast2SMS has credits (₹100+ recharged): Real SMS is sent to the user's phone.
        # ✔ When Fast2SMS has NO credits: OTP is printed in the terminal for testing.
        #    After recharging ₹100 on fast2sms.com, SMS will work automatically — no code change needed.
        try:
            sms_result = send_phone_otp(mobile, phone_otp)
            if not sms_result.get("success"):
                # SMS not sent (no credits or other issue) — fallback to terminal print
                print(f"[FAST2SMS] SMS failed: {sms_result.get('message', 'Unknown error')}")
                print(f"[DEV] Phone OTP for {mobile}: {phone_otp}")
                messages.warning(
                    request,
                    "SMS could not be sent to your number right now. "
                    "Please check the OTP in the server terminal to continue testing."
                )
            # If SMS succeeded, no action needed — OTP is on the user's phone
        except Exception as e:
            # Network or API error — fallback to terminal
            print(f"[FAST2SMS] Exception: {e}")
            print(f"[DEV] Phone OTP for {mobile}: {phone_otp}")
            messages.warning(
                request,
                "SMS delivery failed due to a network issue. "
                "Please use the OTP printed in the server terminal to continue."
            )

        # Redirect to verification page with the record token
        return redirect("verify_otp", token=str(otp_record.token))

    return render(request, "account/register.html")


# ─────────────────────────────────────────
# REGISTRATION – Step 2 (OTP Verification)
# ─────────────────────────────────────────
def VerifyOtpView(request, token):
    otp_record = get_object_or_404(OtpRecord, token=token)

    if otp_record.is_expired():
        otp_record.delete()
        messages.error(request, "The OTP has expired. Please register again.")
        return redirect("register")

    if request.method == "POST":
        action = request.POST.get("action", "verify")

        # ── Resend OTPs ──────────────────────────────────
        if action == "resend":
            new_email_otp = OtpRecord.generate_otp()
            new_phone_otp = OtpRecord.generate_otp()
            otp_record.email_otp = new_email_otp
            otp_record.phone_otp = new_phone_otp
            # Reset timer
            otp_record.created_at = timezone.now()
            otp_record.save()

            try:
                send_email_otp(otp_record.email, new_email_otp, otp_record.username)
            except Exception:
                messages.error(request, "Failed to resend email OTP.")
                return redirect("verify_otp", token=token)

            try:
                sms_result = send_phone_otp(otp_record.mobile, new_phone_otp)
                if not sms_result.get("success"):
                    print(f"[FAST2SMS] Resend SMS failed: {sms_result.get('message', 'Unknown error')}")
                    print(f"[DEV] Resent Phone OTP for {otp_record.mobile}: {new_phone_otp}")
                    messages.warning(request, "Resend SMS failed. Check the server terminal for your phone OTP.")
            except Exception as e:
                print(f"[FAST2SMS] Resend Exception: {e}")
                print(f"[DEV] Resent Phone OTP for {otp_record.mobile}: {new_phone_otp}")
                messages.warning(request, "SMS resend failed. Check the server terminal for your phone OTP.")

            messages.success(request, "New OTPs have been sent to your email and phone.")
            return redirect("verify_otp", token=token)

        # ── Verify OTPs ──────────────────────────────────
        entered_email_otp = request.POST.get("email_otp", "").strip()
        entered_phone_otp = request.POST.get("phone_otp", "").strip()

        email_correct = entered_email_otp == otp_record.email_otp
        phone_correct = entered_phone_otp == otp_record.phone_otp

        if not email_correct:
            messages.error(request, "Email OTP is incorrect.")
        if not phone_correct:
            messages.error(request, "Phone OTP is incorrect.")

        if email_correct and phone_correct:
            # ── Create the actual User ───────────────────
            if User.objects.filter(username=otp_record.username).exists():
                otp_record.delete()
                messages.error(request, "Username was already taken. Please register again.")
                return redirect("register")

            new_user = User.objects.create_user(
                first_name=otp_record.first_name,
                last_name=otp_record.last_name,
                email=otp_record.email,
                username=otp_record.username,
                password=otp_record.password,
            )
            new_user.save()
            
            UserProfile.objects.create(user=new_user, mobile=otp_record.mobile)

            # Clean up the temporary OTP record
            otp_record.delete()

            messages.success(request, "Account verified and created successfully! You can now log in.")
            return redirect("login")

        return redirect("verify_otp", token=token)

    context = {
        "otp_record": otp_record,
        "masked_email": mask_email(otp_record.email),
        "masked_phone": mask_phone(otp_record.mobile),
    }
    return render(request, "account/verify_otp.html", context)


# ─────────────────────────────────────────
# Masking Helpers (for UI display)
# ─────────────────────────────────────────
def mask_email(email):
    """e.g. johndoe@gmail.com → j*****e@gmail.com"""
    try:
        local, domain = email.split("@")
        if len(local) <= 2:
            return f"{local[0]}*@{domain}"
        return f"{local[0]}{'*' * (len(local) - 2)}{local[-1]}@{domain}"
    except Exception:
        return email


def mask_phone(phone):
    """e.g. +919876543210 → +91*****3210"""
    if len(phone) <= 4:
        return phone
    return phone[:3] + "*" * (len(phone) - 7) + phone[-4:]


# ─────────────────────────────────────────
# LOGIN
# ─────────────────────────────────────────
def LoginView(request):

    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        login_id = request.POST.get("username", "").strip()
        password = request.POST.get("password")

        user = None
        # Try authenticating directly as username
        user = authenticate(request, username=login_id, password=password)
        
        if not user:
            # Fallback: check if login_id is an email
            try:
                user_obj = User.objects.get(email=login_id)
                user = authenticate(request, username=user_obj.username, password=password)
            except (User.DoesNotExist, User.MultipleObjectsReturned):
                user = None

        if user is not None:
            login(request, user)
            return redirect("home")
        else:
            messages.error(request, "Invalid login credentials. Please use your Username or Email.")
            return redirect("login")

    return render(request, "account/login.html")


# ─────────────────────────────────────────
# LOGOUT
# ─────────────────────────────────────────
def LogoutView(request):
    logout(request)
    return redirect("login")


# ─────────────────────────────────────────
# PASSWORD RESET (existing, untouched)
# ─────────────────────────────────────────
def ForgotPassword(request):

    if request.method == "POST":
        email = request.POST.get("email")

        try:
            user = User.objects.get(email=email)

            new_password_reset = PasswordReset(user=user)
            new_password_reset.save()

            password_reset_url = reverse("reset-password", kwargs={"reset_id": new_password_reset.reset_id})
            full_password_reset_url = f"{request.scheme}://{request.get_host()}{password_reset_url}"

            email_body = f"Reset your password using the link below:\n\n\n{full_password_reset_url}"

            email_message = EmailMessage(
                "Reset your password",
                email_body,
                settings.EMAIL_HOST_USER,
                [email],
            )
            email_message.fail_silently = True
            email_message.send()

            return redirect("password-reset-sent", reset_id=new_password_reset.reset_id)

        except User.DoesNotExist:
            messages.error(request, f"No user with email '{email}' found")
            return redirect("forgot-password")

    return render(request, "forgot_password.html")


def PasswordResetSent(request, reset_id):
    if PasswordReset.objects.filter(reset_id=reset_id).exists():
        return render(request, "password_reset_sent.html")
    else:
        messages.error(request, "Invalid reset id")
        return redirect("forgot-password")


def ResetPassword(request, reset_id):
    try:
        password_reset_id = PasswordReset.objects.get(reset_id=reset_id)

        if request.method == "POST":
            password = request.POST.get("password")
            confirm_password = request.POST.get("confirm_password")

            passwords_have_error = False

            if password != confirm_password:
                passwords_have_error = True
                messages.error(request, "Passwords do not match")

            if len(password) < 5:
                passwords_have_error = True
                messages.error(request, "Password must be at least 5 characters long")

            expiration_time = password_reset_id.created_when + timezone.timedelta(minutes=10)

            if timezone.now() > expiration_time:
                passwords_have_error = True
                messages.error(request, "Reset link has expired")
                password_reset_id.delete()

            if not passwords_have_error:
                user = password_reset_id.user
                user.set_password(password)
                user.save()

                password_reset_id.delete()

                messages.success(request, "Password reset. Proceed to login")
                return redirect("login")
            else:
                return redirect("reset-password", reset_id=reset_id)

    except PasswordReset.DoesNotExist:
        messages.error(request, "Invalid reset id")
        return redirect("forgot-password")

    return render(request, "reset_password.html")


# ─────────────────────────────────────────
# PROFILE (existing, untouched)
# ─────────────────────────────────────────
@login_required
def ProfileView(request):
    user = request.user
    profile, created = UserProfile.objects.get_or_create(user=user)

    role_data = None
    show_success = False

    if request.method == "POST" and not profile.role_selected:
        role = request.POST.get("role")

        if role == "landlord":
            role_data = LandLord.objects.create(
                user=user,
                first_name=user.first_name,
                last_name=user.last_name,
                email=user.email,
                mobile=profile.mobile,
            )
        elif role == "tenant":
            role_data = Tenant.objects.create(
                user=user,
                first_name=user.first_name,
                last_name=user.last_name,
                email=user.email,
                mobile=profile.mobile,
            )

        profile.role_selected = True
        profile.role = role
        profile.save()
        show_success = True
        return redirect("profile")

    if profile.role_selected:
        if profile.role == "landlord":
            role_data = LandLord.objects.filter(user=user).first()
            if request.method == "POST" and "update_profile" in request.POST:
                mobile = request.POST.get("mobile", "").strip()
                bio = request.POST.get("bio", "").strip()
                avatar = request.FILES.get("avatar")
                first_name = request.POST.get("first_name", "").strip()
                last_name = request.POST.get("last_name", "").strip()
                email = request.POST.get("email", "").strip()
                username = request.POST.get("username", "").strip()

                has_error = False
                # Uniqueness check for username
                if username and username != user.username:
                    if User.objects.filter(username=username).exists():
                        messages.error(request, f"The username '{username}' is already taken. Please choose another.")
                        has_error = True
                
                # Uniqueness check for email
                if email and email != user.email:
                    if User.objects.filter(email=email).exists():
                        messages.error(request, f"the email '{email}' is already registered with another account.")
                        has_error = True

                if has_error:
                    return redirect("profile")

                # Update avatar
                if avatar:
                    if role_data.avatar and default_storage.exists(role_data.avatar.name):
                        default_storage.delete(role_data.avatar.name)
                    role_data.avatar = avatar
                
                # Update role-specific fields
                if mobile: role_data.mobile = mobile
                if bio: role_data.bio = bio
                if first_name: role_data.first_name = first_name
                if last_name: role_data.last_name = last_name
                if email: role_data.email = email
                
                # Update base User fields
                if first_name: user.first_name = first_name
                if last_name: user.last_name = last_name
                if email: user.email = email
                if username: user.username = username

                role_data.save()
                user.save()
                messages.success(request, "Landlord profile updated successfully.")
                return redirect("profile")

        elif profile.role == "tenant":
            role_data = Tenant.objects.filter(user=user).first()
            if request.method == "POST" and "update_profile" in request.POST:
                mobile = request.POST.get("mobile", "").strip()
                bio = request.POST.get("bio", "").strip()
                avatar = request.FILES.get("avatar")
                first_name = request.POST.get("first_name", "").strip()
                last_name = request.POST.get("last_name", "").strip()
                email = request.POST.get("email", "").strip()
                username = request.POST.get("username", "").strip()

                has_error = False
                # Uniqueness check for username
                if username and username != user.username:
                    if User.objects.filter(username=username).exists():
                        messages.error(request, f"The username '{username}' is already taken. Please choose another.")
                        has_error = True
                
                # Uniqueness check for email
                if email and email != user.email:
                    if User.objects.filter(email=email).exists():
                        messages.error(request, f"The email '{email}' is already registered with another account.")
                        has_error = True

                if has_error:
                    return redirect("profile")

                # Update avatar
                if avatar:
                    if role_data.avatar and default_storage.exists(role_data.avatar.name):
                        default_storage.delete(role_data.avatar.name)
                    role_data.avatar = avatar
                
                # Update role-specific fields
                if mobile: role_data.mobile = mobile
                if bio: role_data.bio = bio
                if first_name: role_data.first_name = first_name
                if last_name: role_data.last_name = last_name
                if email: role_data.email = email
                
                # Update base User fields
                if first_name: user.first_name = first_name
                if last_name: user.last_name = last_name
                if email: user.email = email
                if username: user.username = username

                role_data.save()
                user.save()
                messages.success(request, "Tenant profile updated successfully.")
                return redirect("profile")

    context = {
        "user": user,
        "profile": profile,
        "role_data": role_data,
        "show_success": show_success,
    }

    return render(request, "account/profile.html", context)
