from django.db import models
from django.contrib.auth.models import User
import uuid
import random
# Create your models here.


class PasswordReset(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    reset_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_when = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Password reset for {self.user.username} at {self.created_when}"


class OtpRecord(models.Model):
    """
    Stores OTPs during the registration verification step.
    Holds form data temporarily until both OTPs are verified.
    """
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    username = models.CharField(max_length=150)
    email = models.EmailField()
    mobile = models.CharField(max_length=15)
    password = models.CharField(max_length=255)  # stored temporarily (hashed later)
    email_otp = models.CharField(max_length=6)
    phone_otp = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_expired(self):
        from django.utils import timezone
        return timezone.now() > self.created_at + timezone.timedelta(minutes=10)

    @staticmethod
    def generate_otp():
        return str(random.randint(100000, 999999))

    def __str__(self):
        return f"OTP record for {self.username} ({self.email})"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role_selected = models.BooleanField(default=False)
    role = models.CharField(max_length=10, choices=[('landlord', 'Landlord'), ('tenant', 'Tenant')], blank=True, null=True)
    mobile = models.CharField(max_length=15, blank=True, default='')


def upload_to(instance, filename):
    return f'avatars/{instance.user.username}/{filename}'


class LandLord(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()

    # Optional fields for profile update
    avatar = models.ImageField(upload_to='avatars/landlord', blank=True, null=True, default='avatars/default.jpg')
    mobile = models.CharField(max_length=15, blank=True, default='')
    bio = models.TextField(blank=True, default='')

    def __str__(self):
        return self.user.username


class Tenant(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    avatar = models.ImageField(upload_to='avatars/tenant/', blank=True, null=True, default='avatars/default.jpg')
    mobile = models.CharField(max_length=15, blank=True, default='')
    bio = models.TextField(blank=True, default='')

    def __str__(self):
        return self.user.username