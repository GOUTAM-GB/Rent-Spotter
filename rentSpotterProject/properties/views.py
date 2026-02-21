from django.shortcuts import render,redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import House, HouseImage
from account.models import LandLord
from django.contrib import messages
from django.core.files.storage import default_storage
from django.core.paginator import Paginator
from django.db.models import Q
from decimal import Decimal, InvalidOperation
# Create your views here.

def about(request):
    return render(request,'about.html')

def contact(request):
    return render(request, 'contact.html')

def HomePageView(request):
    return render(request, 'properties/home.html')


@login_required
def UploadHouseView(request):
    user = request.user
     # Try to get LandLord object
    try:
        landlord = LandLord.objects.get(user=user)
    except LandLord.DoesNotExist:
        messages.error(request, "You are not allowed to upload any house photo in this website. Only landlords can upload their house in this site.")
        return redirect('home')  # Redirect to homepage with error message
    

    if request.method == 'POST':
        house_id = request.POST.get('house_id')
        house_name = request.POST.get('house_name')
        house_type = request.POST.get('house_type')
        price = request.POST.get('price')
        description = request.POST.get('description')
        main_image = request.FILES.get('main_image')
        extra_images = request.FILES.getlist('extra_images')
        landmark = request.POST.get('landmark')
        city = request.POST.get('city')
        pincode = request.POST.get('pincode')
        dist = request.POST.get('dist')
        state = request.POST.get('state')
        country = request.POST.get('country')
        if house_id:  # Update
            house = get_object_or_404(House, id=house_id, landlord=landlord)
            if main_image:
                if house.main_image and default_storage.exists(house.main_image.name):
                    default_storage.delete(house.main_image.name)
                house.main_image = main_image
            house.house_name = house_name
            house_type = house_type
            house.price = price
            house.description = description
            house.landmark= landmark
            house.city = city
            house.pincode = pincode 
            house.dist = dist
            house.state = state
            house.country =country
            house.save()

            if extra_images:
                HouseImage.objects.filter(house=house).delete()
                for image in extra_images:
                    HouseImage.objects.create(house=house, image=image)

        else:  # New Upload
            house = House.objects.create(
                landlord=landlord,
                house_name = house_name,
                house_type = house_type,
                main_image=main_image,
                price=price,
                description=description,
                landmark =landmark,
                city = city,
                pincode = pincode,
                dist= dist,
                state = state,
                country = country
            )
            for image in extra_images:
                HouseImage.objects.create(house=house, image=image)

        return redirect('property_dashboard')

    # Show houses
    houses = House.objects.filter(landlord=landlord).order_by('-created_at')
    
    return render(request, 'properties/property_dashboard.html', {'houses': houses})

def property_list_view(request):
    houses = House.objects.all().order_by('-created_at')

    # Get and clean inputs
    location = request.GET.get('location', '').strip()
    house_type = request.GET.get('house_type', '').strip()
    max_price = request.GET.get('max_price', '').strip()

    # 🔎 Location filter
    if location:
        houses = houses.filter(
            Q(city__icontains=location) |
            Q(dist__icontains=location) |
            Q(state__icontains=location) |
            Q(landmark__icontains=location)
        )

    # 🏠 Type filter
    if house_type:
        houses = houses.filter(house_type=house_type)

    # 💰 Price filter (safe conversion)
    if max_price:
        try:
            max_price_value = Decimal(max_price)
            houses = houses.filter(price__lte=max_price_value)
        except (InvalidOperation, ValueError):
            pass  # Ignore invalid price input

    # 📄 Pagination
    paginator = Paginator(houses, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'house_types': House.House_Type,
    }

    return render(request, 'properties/property.html', context)


@login_required
def DeleteHouseView(request, house_id):
    if request.method != "POST":
        messages.error(request, "Invalid request method.")
        return redirect('property_dashboard')

    user = request.user
    landlord = get_object_or_404(LandLord, user=user)
    house = get_object_or_404(House, id=house_id, landlord=landlord)

    # Delete main image
    if house.main_image and default_storage.exists(house.main_image.name):
        default_storage.delete(house.main_image.name)

    # Delete extra images
    for img in house.house_images.all():
        if img.image and default_storage.exists(img.image.name):
            default_storage.delete(img.image.name)

    house.delete()
    messages.success(request, "Property deleted successfully.")
    return redirect('property_dashboard')


def HouseDetailView(request, house_id):
    house = get_object_or_404(House, id=house_id)
    extra_images = house.house_images.all()  # Related name
    landlord = house.landlord  # Already fetched
    address_query = f"{house.landmark}, {house.city}, {house.state}, {house.pincode}, {house.country}"
    return render(request, 'properties/property_details.html', {
        'house': house,
        'extra_images': extra_images,
        'landlord': landlord,
        'address_query': address_query
    })
