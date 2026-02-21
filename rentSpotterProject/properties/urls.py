from django.urls import path
from . import views
urlpatterns = [
    path('', views.HomePageView, name='home'),
    path('about/', views.about, name='about'),
    path('contact/',views.contact, name='contact'),
    path('upload-house/', views.UploadHouseView, name='property_dashboard'),
    path('delete-house/<int:house_id>/', views.DeleteHouseView, name='delete_house'),
    path('properties/', views.property_list_view, name='properties'),

    path('house/<int:house_id>/', views.HouseDetailView, name='property_details'),
]