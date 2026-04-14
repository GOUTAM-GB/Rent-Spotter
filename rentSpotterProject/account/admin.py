from django.contrib import admin
from .models import PasswordReset, UserProfile, LandLord, Tenant, OtpRecord
# Register your models here.

admin.site.register(PasswordReset)
admin.site.register(UserProfile)
admin.site.register(LandLord)
admin.site.register(Tenant)
admin.site.register(OtpRecord)