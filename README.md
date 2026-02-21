# 🏠 RentSpotter

A full-stack rental property listing platform built using Django.

---

## 🚀 Features

- User Authentication (Register/Login/Logout)
- Role-based access (Landlord / Tenant)
- Property listing with images
- Property search (location, type, price)
- Pagination
- Property details page
- Google Maps integration
- Landlord profile system
- Responsive UI (Mobile + Tablet + Desktop)

---

## 🛠 Tech Stack

- Python
- Django
- HTML5
- CSS3
- Bootstrap 5
- SQLite (Development)

---

## 📸 Screenshots

### Home Page
![Home](assets/home.png)
### Properties Page
![Properties](assets/properties.png)
### Property Details Page
![Property details](assets/property_detail.png)
### Landlord Dashboard
![Landlord Dashboard](assets/LandLord_dashboard.png)
### Search & Filter in Action
![Search & Filter in Action](assets/Search_and_Filter_in_Action.png)

---

## ⚙ Installation

```bash
git clone https://github.com/yourusername/rentspotter.git
cd rentspotter
pip install -r requirements.txt
cd rentSpotterProject
pip manage.py makemigrations
python manage.py migrate
python manage.py runserver
