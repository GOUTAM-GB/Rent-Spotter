from django.db import models
from django.contrib.auth.models import User
import uuid
# Create your models here.


class PasswordReset(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    reset_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_when = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Password reset for {self.user.username} at {self.created_when}"
    


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role_selected = models.BooleanField(default=False)
    role = models.CharField(max_length=10, choices=[('landlord', 'Landlord'), ('tenant', 'Tenant')], blank=True, null=True)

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