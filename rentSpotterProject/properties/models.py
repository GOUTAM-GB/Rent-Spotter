from django.db import models
from account.models import LandLord
import uuid

# Create your models here.
   
def house_main_image_path(instance, filename):
   return f'house_images/{instance.landlord.user.username}/{filename}'

class House(models.Model):
    landlord = models.ForeignKey(LandLord, on_delete=models.CASCADE, related_name='houses', null=True, blank=True)
    house_name = models.CharField(max_length=150, blank=True)
    main_image = models.ImageField(upload_to=house_main_image_path)
    # more_images = models.ManyToManyField('HouseImage', blank=True)
    House_Type = (
        ('Apartment','Apartment'),
        ('Independent House','Independent House'),
        ('Villa','Villa'),
        ('Hostel','Hostel'),
    )
    house_type = models.CharField(max_length=20, choices=House_Type, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField()
    #Address
    landmark = models.CharField(max_length=150,blank=True)
    city = models.CharField(max_length=100,blank=True)
    pincode = models.BigIntegerField(default=761200,blank=True)
    dist = models.CharField(max_length=50,blank=True)
    state = models.CharField(max_length=50,blank=True)
    country = models.CharField(max_length=50,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


def house_extra_images_path(instance, filename):
    ext = filename.split('.')[-1]  # Get the file extension like 'jpg'
    new_filename = f"{uuid.uuid4()}.{ext}"  # Create something like 'ab12cd34.jpg'
    return f'house_images/extra/{instance.house.landlord.user.username}/{new_filename}'  # Save to 'media/houses/extra/ab12cd34.jpg'

class HouseImage(models.Model):
    house = models.ForeignKey(House, on_delete=models.CASCADE, related_name='house_images', null=True, blank=True)  # reverse accessor
    image = models.ImageField(upload_to=house_extra_images_path)

    def __str__(self):
        return f"Image for house {self.house.id}"
