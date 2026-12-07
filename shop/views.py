
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods, require_POST
from django.conf import settings
from django.http import JsonResponse
from django.db import transaction
from rest_framework_simplejwt.tokens import RefreshToken
from decimal import Decimal
import json
from django.db import transaction
from django.db.models import Q
from .models import (
    Product,
    Cart,
    CartItem,
    WishlistItem,
    Address,
    Order,
    OrderItem,
    ContactEnquiry
)


# =====================================================
# PRODUCT SYNC
# =====================================================

def sync_products(category, products):

    for item in products:

        item.setdefault('offer', item.get('discount', ''))
        item.setdefault('discount', item.get('offer', ''))

        product, created = Product.objects.update_or_create(
            category=category,
            image=item['image'],
            defaults={
                'name': item['name'],
                'price': item['price'],
                'is_active': True
            }
        )

        item['id'] = product.id

    return products


# =====================================================
# LOGOUT
# =====================================================

@require_POST
def logout(request):

    auth_logout(request)

    response = redirect('/')

    response.delete_cookie('access_token', path='/')
    response.delete_cookie('refresh_token', path='/')

    return response


# =====================================================
# SIGNUP
# =====================================================

@ensure_csrf_cookie
@require_http_methods(["GET", "POST"])
def signup(request):

    if request.user.is_authenticated:
        return redirect('/')

    if request.method == "POST":

        name = request.POST.get('name', '').strip()
        country_code = request.POST.get('countryCode', '+91')
        mobile = request.POST.get('mobile', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirmPassword', '')

        username = country_code + mobile.replace(' ', '').replace('-', '')

        if not name or not mobile or not password:
            return render(request, 'shop/signup.html', {
                'error': 'Please fill all required fields!'
            })

        if password != confirm_password:
            return render(request, 'shop/signup.html', {
                'error': 'Passwords do not match!'
            })

        if len(password) < 6:
            return render(request, 'shop/signup.html', {
                'error': 'Password must contain at least 6 characters!'
            })

        if User.objects.filter(username=username).exists():
            return render(request, 'shop/signup.html', {
                'error': 'Mobile number already registered!'
            })

        if email and User.objects.filter(email__iexact=email).exists():
            return render(request, 'shop/signup.html', {
                'error': 'Email already registered!'
            })

        user = User.objects.create_user(
            username=username,
            first_name=name,
            email=email,
            password=password
        )

        auth_login(request, user)

        refresh = RefreshToken.for_user(user)

        response = redirect('/')

        response.set_cookie(
            'access_token',
            str(refresh.access_token),
            max_age=600,
            httponly=True,
            secure=not settings.DEBUG,
            samesite='Lax',
            path='/'
        )

        response.set_cookie(
            'refresh_token',
            str(refresh),
            max_age=86400,
            httponly=True,
            secure=not settings.DEBUG,
            samesite='Lax',
            path='/'
        )

        return response

    return render(request, 'shop/signup.html')


# =====================================================
# SIGNIN
# =====================================================

@ensure_csrf_cookie
@require_http_methods(["GET", "POST"])
def signin(request):

    if request.user.is_authenticated:
        return redirect('/')

    if request.method == "POST":

        login_input = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')

        username = login_input

        if '@' in login_input:

            users = User.objects.filter(email__iexact=login_input)

            if users.count() != 1:
                return render(request, 'shop/signin.html', {
                    'error': 'Invalid email or password.',
                    'entered_email': login_input
                })

            username = users.first().username

        else:

            mobile = login_input.replace(' ', '').replace('-', '')

            user = User.objects.filter(username=mobile).first()

            if not user and mobile.isdigit():

                matches = User.objects.filter(
                    username__endswith=mobile
                )

                if matches.count() == 1:
                    user = matches.first()

            if user:
                username = user.username

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is None:
            return render(request, 'shop/signin.html', {
                'error': 'Invalid email/mobile number or password.',
                'entered_email': login_input
            })

        auth_login(request, user)

        refresh = RefreshToken.for_user(user)

        response = redirect('/')

        response.set_cookie(
            'access_token',
            str(refresh.access_token),
            max_age=600,
            httponly=True,
            secure=not settings.DEBUG,
            samesite='Lax',
            path='/'
        )

        response.set_cookie(
            'refresh_token',
            str(refresh),
            max_age=86400,
            httponly=True,
            secure=not settings.DEBUG,
            samesite='Lax',
            path='/'
        )

        return response

    return render(request, 'shop/signin.html')


# =====================================================
# HOME
# =====================================================

def home(request):
    return render(request, 'shop/index.html')


# =====================================================
# SHOES
# =====================================================

def shoes(request):

    products = [
        {"name": "Women's Stylish Shoes", "price": 799, "discount": "20% OFF", "rating": "4.2", "image": "a1.jpeg"},
        {"name": "Women's Casual Shoes", "price": 899, "discount": "15% OFF", "rating": "4.3", "image": "a2.jpeg"},
        {"name": "Women's Designer Shoes", "price": 999, "discount": "25% OFF", "rating": "4.5", "image": "a3.jpeg"},
        {"name": "Women's Floral Sandals", "price": 1099, "discount": "18% OFF", "rating": "4.4", "image": "a4.jpeg"},
        {"name": "Women's Party Wear Shoes", "price": 1199, "discount": "30% OFF", "rating": "4.6", "image": "a5.jpeg"},
        {"name": "Women's Daily Wear Shoes", "price": 749, "discount": "22% OFF", "rating": "4.1", "image": "a6.jpeg"},
        {"name": "Women's Premium Shoes", "price": 1299, "discount": "28% OFF", "rating": "4.7", "image": "a7.jpeg"},
        {"name": "Women's Printed Sandals", "price": 949, "discount": "20% OFF", "rating": "4.3", "image": "a8.jpeg"},
    ]

    for number in range(9, 21):
        products.append({
            "name": "Women's Fashion Shoes",
            "price": 1299,
            "discount": "28% OFF",
            "rating": "4.7",
            "image": f"a{number}.jpeg"
        })

    sync_products('Shoes', products)

    return render(request, 'shop/shoes.html', {
        'products': products
    })


# =====================================================
# KURTHI
# =====================================================

def kurthi(request):

    products = [
        {"name": "Women's Stylish Kurthi Set", "price": 799, "discount": "20% OFF", "rating": "4.2", "stars": "★★★★☆", "image": "k1.jpeg"},
        {"name": "Elegant Cotton Kurthi Set", "price": 899, "discount": "15% OFF", "rating": "4.3", "stars": "★★★★☆", "image": "k2.jpeg"},
        {"name": "Printed Designer Kurthi Set", "price": 999, "discount": "25% OFF", "rating": "4.5", "stars": "★★★★★", "image": "k3.jpeg"},
        {"name": "Traditional Floral Kurthi Set", "price": 1099, "discount": "18% OFF", "rating": "4.4", "stars": "★★★★☆", "image": "k4.jpeg"},
        {"name": "Modern Anarkali Kurthi Set", "price": 1199, "discount": "30% OFF", "rating": "4.6", "stars": "★★★★★", "image": "k5.jpeg"},
        {"name": "Casual Daily Wear Kurthi", "price": 749, "discount": "22% OFF", "rating": "4.1", "stars": "★★★★☆", "image": "k6.jpeg"},
        {"name": "Party Wear Embroidery Kurthi", "price": 1299, "discount": "28% OFF", "rating": "4.7", "stars": "★★★★★", "image": "k7.jpeg"},
        {"name": "Elegant Printed Kurthi Set", "price": 949, "discount": "20% OFF", "rating": "4.3", "stars": "★★★★☆", "image": "k8.jpeg"},
    ]

    for number in range(9, 29):
        products.append({
            "name": "Party Wear Embroidery Kurthi",
            "price": 1299,
            "discount": "28% OFF",
            "rating": "4.7",
            "stars": "★★★★★",
            "image": f"k{number}.jpeg"
        })

    sync_products('Kurthi', products)

    return render(request, 'shop/kurthi.html', {
        'products': products
    })


# =====================================================
# SAREES
# =====================================================

def sarees(request):

    products = [
        {'image': 's1.jpeg', 'name': 'Pure Cotton Saree', 'price': 799, 'offer': '20% OFF', 'rating': '4.2'},
        {'image': 's2.jpeg', 'name': 'Elegant Space Silk Saree', 'price': 899, 'offer': '15% OFF', 'rating': '4.3'},
        {'image': 's3.jpeg', 'name': 'Traditional Silk Saree', 'price': 999, 'offer': '25% OFF', 'rating': '4.5'},
        {'image': 's4.jpeg', 'name': 'Bright Silk Cotton Saree', 'price': 1099, 'offer': '18% OFF', 'rating': '4.4'},
        {'image': 's5.jpeg', 'name': 'Modern Cotton Saree', 'price': 1199, 'offer': '30% OFF', 'rating': '4.6'},
        {'image': 's6.jpeg', 'name': 'Beautiful Silk Saree', 'price': 749, 'offer': '22% OFF', 'rating': '4.1'},
        {'image': 's7.jpeg', 'name': 'Dusky Pink Space Silk Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's8.jpeg', 'name': 'Elegant Shining Saree', 'price': 949, 'offer': '20% OFF', 'rating': '4.3'},
        {'image': 's9.jpeg', 'name': 'Traditional Bluish Beautiful Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's10.jpeg', 'name': 'Modern Party Wear Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's11.jpeg', 'name': 'Beautiful Temple Wear Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's12.jpeg', 'name': 'Grand Wedding Wear Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's13.jpeg', 'name': 'Burgandy Shade Casual Wear Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's14.jpeg', 'name': 'Beautiful Space Silk Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's15.jpeg', 'name': 'Elegant Party Wear Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's16.jpeg', 'name': 'Green with Maroon Traditional Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's17.jpeg', 'name': 'Beautiful Purple Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's18.jpeg', 'name': 'Traditional Mustard with Purple Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's19.jpeg', 'name': 'Traditional Casual Wear Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's20.jpeg', 'name': 'Elegant Mustard Coloured Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's21.jpeg', 'name': 'Glittering Party Wear Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's22.jpeg', 'name': 'Elegant White Coloured Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's23.jpeg', 'name': 'Elegant Light Purple Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's24.jpeg', 'name': 'Elegant Casual Wear Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's25.jpeg', 'name': 'Elegant Pistagreen Coloured Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's26.jpeg', 'name': 'Purple with Off-White Cotton Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's27.jpeg', 'name': 'Casual Cotton Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 's28.jpeg', 'name': 'Copper-Sulphate Colour Party Wear Saree', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
    ]

    sync_products('Sarees', products)

    return render(request, 'shop/sarees.html', {
        'products': products
    })


# =====================================================
# SKINCARE
# =====================================================

def skincare(request):

    products = [
        {'image': 'skin1.jpeg', 'name': "Women's Stylish Skincare Product", 'price': 799, 'offer': '20% OFF', 'rating': '4.2'},
        {'image': 'skin2.jpeg', 'name': 'Daily Care Skincare Product', 'price': 899, 'offer': '15% OFF', 'rating': '4.3'},
        {'image': 'skin3.jpeg', 'name': 'Premium Skincare Product', 'price': 999, 'offer': '25% OFF', 'rating': '4.5'},
        {'image': 'skin4.jpeg', 'name': 'Natural Care Skincare Product', 'price': 1099, 'offer': '18% OFF', 'rating': '4.4'},
        {'image': 'skin5.jpeg', 'name': 'Advanced Skincare Product', 'price': 1199, 'offer': '30% OFF', 'rating': '4.6'},
        {'image': 'skin6.jpeg', 'name': 'Daily Use Skincare Product', 'price': 749, 'offer': '22% OFF', 'rating': '4.1'},
        {'image': 'skin7.jpeg', 'name': 'Premium Beauty Care Product', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'skin8.jpeg', 'name': 'Gentle Skincare Product', 'price': 949, 'offer': '20% OFF', 'rating': '4.3'},
    ]

    for number in range(9, 21):
        products.append({
            'image': f'skin{number}.jpeg',
            'name': 'Skincare Product',
            'price': 1299,
            'offer': '28% OFF',
            'rating': '4.7',
        })

    sync_products('Skincare', products)

    return render(request, 'shop/skincare.html', {
        'products': products
    })


# =====================================================
# WATCH
# =====================================================

def watch(request):

    products = [
        {'image': 'w1.jpeg', 'name': "Women's Stylish Watch", 'price': 799, 'offer': '20% OFF', 'rating': '4.2'},
        {'image': 'w2.jpeg', 'name': 'Elegant Classic Watch', 'price': 899, 'offer': '15% OFF', 'rating': '4.3'},
        {'image': 'w3.jpeg', 'name': 'Premium Designer Watch', 'price': 999, 'offer': '25% OFF', 'rating': '4.5'},
        {'image': 'w4.jpeg', 'name': 'Stylish Analog Watch', 'price': 1099, 'offer': '18% OFF', 'rating': '4.4'},
        {'image': 'w5.jpeg', 'name': 'Modern Fashion Watch', 'price': 1199, 'offer': '30% OFF', 'rating': '4.6'},
        {'image': 'w6.jpeg', 'name': 'Casual Daily Wear Watch', 'price': 749, 'offer': '22% OFF', 'rating': '4.1'},
        {'image': 'w7.jpeg', 'name': 'Premium Metal Watch', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'w8.jpeg', 'name': 'Elegant Women Watch', 'price': 949, 'offer': '20% OFF', 'rating': '4.3'},
    ]

    for number in range(9, 21):
        products.append({
            'image': f'w{number}.jpeg',
            'name': 'Premium Fashion Watch',
            'price': 1299,
            'offer': '28% OFF',
            'rating': '4.7',
        })

    sync_products('Watch', products)

    return render(request, 'shop/watch.html', {
        'products': products
    })


# =====================================================
# PERFUME
# =====================================================

def perfume(request):

    products = [
        {'image': 'p1.jpeg', 'name': 'Jasmine longlasting Perfume', 'price': 799, 'offer': '20% OFF', 'rating': '4.2'},
        {'image': 'p2.jpeg', 'name': 'Tom Ford Black Orchid perfume', 'price': 899, 'offer': '15% OFF', 'rating': '4.3'},
        {'image': 'p3.jpeg', 'name': 'Rose of no mans land', 'price': 999, 'offer': '25% OFF', 'rating': '4.5'},
        {'image': 'p4.jpeg', 'name': 'New Fastrack Perfumes', 'price': 1099, 'offer': '18% OFF', 'rating': '4.4'},
        {'image': 'p5.jpeg', 'name': 'Delicio Caramel Bliss', 'price': 1199, 'offer': '30% OFF', 'rating': '4.6'},
        {'image': 'p6.jpeg', 'name': 'TOM FORD Tobacco Chocolate', 'price': 749, 'offer': '22% OFF', 'rating': '4.1'},
        {'image': 'p7.jpeg', 'name': 'AZHA Woody perfume', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'p8.jpeg', 'name': 'TOM FORD Tobbaco vanille', 'price': 949, 'offer': '20% OFF', 'rating': '4.3'},
        {'image': 'p9.jpeg', 'name': 'Sauage power', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'p10.jpeg', 'name': 'Bellavitta CEO MAN', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'p11.jpeg', 'name': 'Creed Aventus', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'p12.jpeg', 'name': 'Merchand OUD', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'p13.jpeg', 'name': 'Bellavitta Honey OUD', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'p14.jpeg', 'name': 'TOM FORD wood', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'p15.jpeg', 'name': 'SPARDA perfume', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'p16.jpeg', 'name': 'Bellavitta Luxury perfume', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'p17.jpeg', 'name': 'Gentle Man', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'p18.jpeg', 'name': 'Blue Chanel', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'p19.jpeg', 'name': 'Haramain Amber OUD', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
        {'image': 'p20.jpeg', 'name': 'LUMIRE Paris', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7'},
    ]

    sync_products('Perfume', products)

    return render(request, 'shop/perfume.html', {
        'products': products
    })


# =====================================================
# MEN'S SHOES
# =====================================================

def mensshoes(request):

    products = [
        {'name': "Men's Casual Sneakers", 'price': 799, 'offer': '20% OFF', 'rating': '4.2', 'image': 'mso1.jpeg'},
        {'name': "Men's Elegant Formal Shoes", 'price': 899, 'offer': '15% OFF', 'rating': '4.3', 'image': 'mso2.jpeg'},
        {'name': "Men's Stylish Sports Shoes", 'price': 999, 'offer': '25% OFF', 'rating': '4.5', 'image': 'mso3.jpeg'},
        {'name': "Men's Classic Leather Shoes", 'price': 1099, 'offer': '18% OFF', 'rating': '4.4', 'image': 'mso4.jpeg'},
        {'name': "Men's Premium Running Shoes", 'price': 1199, 'offer': '30% OFF', 'rating': '4.6', 'image': 'mso5.jpeg'},
        {'name': "Men's Everyday Walking Shoes", 'price': 749, 'offer': '22% OFF', 'rating': '4.1', 'image': 'mso6.jpeg'},
        {'name': "Men's Party Wear Shoes", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso7.jpeg'},
        {'name': "Men's Printed Casual Shoes", 'price': 949, 'offer': '20% OFF', 'rating': '4.3', 'image': 'mso8.jpeg'},
        {'name': "Men's Lightweight Sneakers", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso9.jpeg'},
        {'name': "Men's Trendy Casual Shoes", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso10.jpeg'},
        {'name': "Men's Premium Sports Shoes", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso11.jpeg'},
        {'name': "Men's Classic Lace-Up Shoes", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso12.jpeg'},
        {'name': "Men's Comfortable Walking Shoes", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso13.jpeg'},
        {'name': "Men's Stylish Loafers", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso14.jpeg'},
        {'name': "Men's Modern Formal Shoes", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso15.jpeg'},
        {'name': "Men's Everyday Sneakers", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso16.jpeg'},
        {'name': "Men's Outdoor Shoes", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso17.jpeg'},
        {'name': "Men's Fashion Sneakers", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso18.jpeg'},
        {'name': "Men's Premium Casual Shoes", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso19.jpeg'},
        {'name': "Men's Stylish Lace-Up Shoes", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mso20.jpeg'},
    ]

    sync_products('Mens Shoes', products)

    return render(request, 'shop/mensshoes.html', {
        'products': products
    })


# =====================================================
# MEN'S WEAR
# =====================================================

def menswear(request):

    products = [
        {'name': "Men's Casual Cotton Shirt", 'price': 799, 'offer': '20% OFF', 'rating': '4.2', 'image': 'ms1.jpeg'},
        {'name': "Men's Classic Formal Shirt", 'price': 899, 'offer': '15% OFF', 'rating': '4.3', 'image': 'ms2.jpeg'},
        {'name': "Men's Printed Casual T-Shirt", 'price': 999, 'offer': '25% OFF', 'rating': '4.5', 'image': 'ms3.jpeg'},
        {'name': "Men's Stylish Denim Shirt", 'price': 1099, 'offer': '18% OFF', 'rating': '4.4', 'image': 'ms4.jpeg'},
        {'name': "Men's Premium Casual Outfit", 'price': 1199, 'offer': '30% OFF', 'rating': '4.6', 'image': 'ms5.jpeg'},
        {'name': "Men's Everyday Wear T-Shirt", 'price': 749, 'offer': '22% OFF', 'rating': '4.1', 'image': 'ms6.jpeg'},
        {'name': "Men's Party Wear Shirt", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms7.jpeg'},
        {'name': "Men's Trendy Printed Shirt", 'price': 949, 'offer': '20% OFF', 'rating': '4.3', 'image': 'ms8.jpeg'},
        {'name': "Men's Slim Fit Casual Shirt", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms9.jpeg'},
        {'name': "Men's Premium Polo T-Shirt", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms10.jpeg'},
        {'name': "Men's Stylish Checked Shirt", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms11.jpeg'},
        {'name': "Men's Modern Casual Wear", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms12.jpeg'},
        {'name': "Men's Classic Round Neck T-Shirt", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms13.jpeg'},
        {'name': "Men's Smart Office Wear Shirt", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms14.jpeg'},
        {'name': "Men's Trendy Graphic T-Shirt", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms15.jpeg'},
        {'name': "Men's Premium Full Sleeve Shirt", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms16.jpeg'},
        {'name': "Men's Stylish Party Wear Outfit", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms17.jpeg'},
        {'name': "Men's Comfortable Casual Shirt", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms18.jpeg'},
        {'name': "Men's Modern Fashion T-Shirt", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms19.jpeg'},
        {'name': "Men's Elegant Premium Shirt", 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'ms20.jpeg'},
    ]

    sync_products('Mens Wear', products)

    return render(request, 'shop/menswear.html', {
        'products': products
    })


# =====================================================
# MAKEUP
# =====================================================

def makeup(request):

    products = [
        {'name': 'MARS Skin Tint', 'price': 799, 'offer': '20% OFF', 'rating': '4.2', 'image': 'mu1.jpeg'},
        {'name': 'L’Oreal Paris 24hr Foundation', 'price': 899, 'offer': '15% OFF', 'rating': '4.3', 'image': 'mu2.jpeg'},
        {'name': 'NYX Buttermelt Bronzer', 'price': 999, 'offer': '25% OFF', 'rating': '4.5', 'image': 'mu3.jpeg'},
        {'name': 'Fenty Beauty Concealer', 'price': 1099, 'offer': '18% OFF', 'rating': '4.4', 'image': 'mu4.jpeg'},
        {'name': 'ELF Soft Glam Foundation', 'price': 1199, 'offer': '30% OFF', 'rating': '4.6', 'image': 'mu5.jpeg'},
        {'name': 'Fenty Beauty Concealer Stick', 'price': 749, 'offer': '22% OFF', 'rating': '4.1', 'image': 'mu6.jpeg'},
        {'name': 'ELF Halo Glow Liquid Filter', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu7.jpeg'},
        {'name': 'Saie Foundation', 'price': 949, 'offer': '20% OFF', 'rating': '4.3', 'image': 'mu8.jpeg'},
        {'name': 'Luminous Eclover', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu9.jpeg'},
        {'name': 'MAC Blush Powder', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu10.jpeg'},
        {'name': 'Huda Beauty Rose Powder', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu11.jpeg'},
        {'name': 'Wet N Wild Foundation', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu12.jpeg'},
        {'name': 'Lakme 9to5 Primer & Foundation', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu13.jpeg'},
        {'name': 'Fit Me Setting Powder', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu14.jpeg'},
        {'name': 'Fit Me Primer', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu15.jpeg'},
        {'name': 'Swiss Beauty Makeup Fixer', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu16.jpeg'},
        {'name': 'Lakme 9to5 CC Cream', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu17.jpeg'},
        {'name': 'MAC Setting Powder', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu18.jpeg'},
        {'name': 'Huda Beauty Matte Perfection', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu19.jpeg'},
        {'name': 'MARS Concealer and Foundation', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'mu20.jpeg'},
    ]

    sync_products('Makeup', products)

    return render(request, 'shop/makeup.html', {
        'products': products
    })


# =====================================================
# LAPTOP
# =====================================================

def laptop(request):

    products = [
        {'name': 'HP Pavilion 15', 'price': 51000, 'offer': '20% OFF', 'rating': '4.2', 'image': 'lt1.jpeg'},
        {'name': 'Lenovo Legion', 'price': 56000, 'offer': '15% OFF', 'rating': '4.3', 'image': 'lt2.jpeg'},
        {'name': 'Lenovo IdeaPad Slim 3', 'price': 59000, 'offer': '25% OFF', 'rating': '4.5', 'image': 'lt3.jpeg'},
        {'name': 'Apple MacBook Air', 'price': 150000, 'offer': '18% OFF', 'rating': '4.4', 'image': 'lt4.jpeg'},
        {'name': 'Lenovo Slim 15', 'price': 61000, 'offer': '30% OFF', 'rating': '4.6', 'image': 'lt5.jpeg'},
        {'name': 'Samsung Galaxy Book4', 'price': 98000, 'offer': '22% OFF', 'rating': '4.1', 'image': 'lt6.jpeg'},
        {'name': 'Acer Aspire 5', 'price': 54000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'lt7.jpeg'},
        {'name': 'ASUS VivoBook', 'price': 49000, 'offer': '20% OFF', 'rating': '4.3', 'image': 'lt8.jpeg'},
        {'name': 'Dell Inspiron 15', 'price': 75000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'lt9.jpeg'},
        {'name': 'Lenovo Black Slim 12', 'price': 47000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'lt10.jpeg'},
        {'name': 'Huawei MateBook', 'price': 50000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'lt11.jpeg'},
        {'name': 'Microsoft Surface Laptop', 'price': 65000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'lt12.jpeg'},
    ]

    sync_products('Laptop', products)

    return render(request, 'shop/laptop.html', {
        'products': products
    })


# =====================================================
# LIPSTICK
# =====================================================

def lipstick(request):

    products = [
        {'name': 'Sugar Wine Shade Lipstick', 'price': 365, 'offer': '20% OFF', 'rating': '4.2', 'image': 'l1.jpeg'},
        {'name': 'Mamaearth Red Colour Lipstick', 'price': 450, 'offer': '15% OFF', 'rating': '4.3', 'image': 'l2.jpeg'},
        {'name': 'Nykaa Nude Shade Lipstick', 'price': 555, 'offer': '25% OFF', 'rating': '4.5', 'image': 'l3.jpeg'},
        {'name': 'Matte Lip Liquid Matte Lipstick', 'price': 545, 'offer': '18% OFF', 'rating': '4.4', 'image': 'l4.jpeg'},
        {'name': 'Swiss Beauty Nude Lipstick', 'price': 385, 'offer': '30% OFF', 'rating': '4.6', 'image': 'l5.jpeg'},
        {'name': 'Lakme Burgundy Shade Lipstick', 'price': 549, 'offer': '22% OFF', 'rating': '4.1', 'image': 'l6.jpeg'},
        {'name': 'NARA Beauty Gel Lipstick', 'price': 599, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l7.jpeg'},
        {'name': 'Dot & Key Gel Lipstick', 'price': 649, 'offer': '20% OFF', 'rating': '4.3', 'image': 'l8.jpeg'},
        {'name': 'Huda Beauty Lipstick', 'price': 499, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l9.jpeg'},
        {'name': 'TED Lipliner', 'price': 199, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l10.jpeg'},
        {'name': 'Flowderm Lipliner', 'price': 399, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l11.jpeg'},
        {'name': 'MARS Matte Liquid Lipstick', 'price': 299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l12.jpeg'},
        {'name': 'MARS Matte Liquid Lipstick', 'price': 299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l13.jpeg'},
        {'name': 'MARS Berry Burst Liquid Lipstick', 'price': 499, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l14.jpeg'},
        {'name': 'MARS Nude Lipstick with Liner', 'price': 499, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l15.jpeg'},
        {'name': 'Lakme Matte Liquid Lipstick', 'price': 120, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l16.jpeg'},
        {'name': 'Lakme Pink Lipstick', 'price': 299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l17.jpeg'},
        {'name': 'MARS Maroon Lipstick', 'price': 400, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l18.jpeg'},
        {'name': 'Maybelline New York Red Lipstick', 'price': 700, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l19.jpeg'},
        {'name': 'Swiss Beauty Lipliner', 'price': 450, 'offer': '28% OFF', 'rating': '4.7', 'image': 'l20.jpeg'},
    ]

    sync_products('Lipstick', products)

    return render(request, 'shop/lipstick.html', {
        'products': products
    })


# =====================================================
# DECORS
# =====================================================

def decors(request):

    products = [
        {'name': 'Cute bedroom stand', 'price': 799, 'offer': '20% OFF', 'rating': '4.2', 'image': 'h1.jpeg'},
        {'name': 'Wooden flower shaped clock', 'price': 899, 'offer': '15% OFF', 'rating': '4.3', 'image': 'h2.jpeg'},
        {'name': 'Child protector from MCB', 'price': 999, 'offer': '25% OFF', 'rating': '4.5', 'image': 'h3.jpeg'},
        {'name': 'Cute teddy stand', 'price': 1099, 'offer': '18% OFF', 'rating': '4.4', 'image': 'h4.jpeg'},
        {'name': 'Cute stairs miniature', 'price': 1199, 'offer': '30% OFF', 'rating': '4.6', 'image': 'h5.jpeg'},
        {'name': 'Ceramic pen stand', 'price': 749, 'offer': '22% OFF', 'rating': '4.1', 'image': 'h6.jpeg'},
        {'name': 'Ceramic ornaments stand', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h7.jpeg'},
        {'name': 'Book stand for kids', 'price': 949, 'offer': '20% OFF', 'rating': '4.3', 'image': 'h8.jpeg'},
        {'name': 'Indoor plant hanger', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h9.jpeg'},
        {'name': 'Wooden ornaments holder', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h10.jpeg'},
        {'name': 'Devotional wooden stand', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h11.jpeg'},
        {'name': 'Wooden wall spacer', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h12.jpeg'},
        {'name': 'Wooden shelf with hanger', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h13.jpeg'},
        {'name': 'Cute key hanger with plant', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h14.jpeg'},
        {'name': 'Doctor theme pen stand', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h15.jpeg'},
        {'name': 'Ceramic soap holder', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h16.jpeg'},
        {'name': 'Hexagon wall shelf', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h17.jpeg'},
        {'name': 'Key hanger', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h18.jpeg'},
        {'name': 'Corner wall spacer', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h19.jpeg'},
        {'name': 'Wooden plug protector', 'price': 1299, 'offer': '28% OFF', 'rating': '4.7', 'image': 'h20.jpeg'},
    ]

    sync_products('Decors', products)

    return render(request, 'shop/decors.html', {
        'products': products
    })


# =====================================================
# GADGETS
# =====================================================

def gadgets(request):

    products = [
        {'name': 'Boat noise filtering earbuds', 'price': 1300, 'offer': '20% OFF', 'rating': '4.2', 'image': 'g1.jpeg'},
        {'name': 'Noise branded earbuds', 'price': 799, 'offer': '15% OFF', 'rating': '4.3', 'image': 'g2.jpeg'},
        {'name': 'Apple AirPods 5', 'price': 13000, 'offer': '25% OFF', 'rating': '4.5', 'image': 'g3.jpeg'},
        {'name': 'Apple AirPods Pro', 'price': 26000, 'offer': '18% OFF', 'rating': '4.4', 'image': 'g4.jpeg'},
        {'name': 'Samsung Galaxy Buds 4', 'price': 1999, 'offer': '30% OFF', 'rating': '4.6', 'image': 'g5.jpeg'},
        {'name': 'Sony WH-CH520 Wireless Headphones', 'price': 2989, 'offer': '22% OFF', 'rating': '4.1', 'image': 'g6.jpeg'},
        {'name': 'Samsung Galaxy Watch FE', 'price': 12999, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g7.jpeg'},
        {'name': 'Pink strap smart watch', 'price': 1200, 'offer': '20% OFF', 'rating': '4.3', 'image': 'g8.jpeg'},
        {'name': 'Galaxy Fit3 (E486)', 'price': 1890, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g9.jpeg'},
        {'name': 'Apple smart watch', 'price': 45000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g10.jpeg'},
        {'name': 'Samsung Note 1', 'price': 100000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g11.jpeg'},
        {'name': 'Apple iPhone', 'price': 99000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g12.jpeg'},
        {'name': 'Galaxy Note', 'price': 75000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g13.jpeg'},
        {'name': 'Realme A15', 'price': 40000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g14.jpeg'},
        {'name': 'Galaxy C17', 'price': 35000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g15.jpeg'},
        {'name': 'Apple iPhone 18 Max', 'price': 150000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g16.jpeg'},
        {'name': 'Oppo Find X9', 'price': 27000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g17.jpeg'},
        {'name': 'Oppo A15 5G', 'price': 25000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g18.jpeg'},
        {'name': 'Vivo 5G', 'price': 18000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g19.jpeg'},
        {'name': 'Vivo Max 5G', 'price': 21000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'g20.jpeg'},
    ]

    sync_products('Gadgets', products)

    return render(request, 'shop/gadgets.html', {
        'products': products
    })


# =====================================================
# FURNITURE
# =====================================================

def furniture(request):

    products = [
        {'name': 'Cute Pink Fur Sofa', 'price': 4900, 'offer': '20% OFF', 'rating': '4.2', 'image': 'c1.jpeg'},
        {'name': 'Luxury Steel Swing', 'price': 5400, 'offer': '15% OFF', 'rating': '4.3', 'image': 'c2.jpeg'},
        {'name': 'Cute Pinterest Vibe Sofa', 'price': 6000, 'offer': '25% OFF', 'rating': '4.5', 'image': 'c3.jpeg'},
        {'name': 'Traditional Makeup Mirror', 'price': 10900, 'offer': '18% OFF', 'rating': '4.4', 'image': 'c4.jpeg'},
        {'name': 'Modern Wood Wardrobe', 'price': 11500, 'offer': '30% OFF', 'rating': '4.6', 'image': 'c5.jpeg'},
        {'name': 'Wood Study Table with Chair', 'price': 12000, 'offer': '22% OFF', 'rating': '4.1', 'image': 'c6.jpeg'},
        {'name': 'One Column Storage Space', 'price': 9450, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c7.jpeg'},
        {'name': 'Storage Under Stairs', 'price': 20000, 'offer': '20% OFF', 'rating': '4.3', 'image': 'c8.jpeg'},
        {'name': 'Storage Under Stair with Wood', 'price': 21000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c9.jpeg'},
        {'name': 'Corner Table with Chair', 'price': 15000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c10.jpeg'},
        {'name': 'Royal Black Theme Bed', 'price': 27890, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c11.jpeg'},
        {'name': 'Beautiful Luxury Bed', 'price': 40200, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c12.jpeg'},
        {'name': 'Wardrobe with Light Settings', 'price': 40000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c13.jpeg'},
        {'name': 'Corner Sofa Set', 'price': 15400, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c14.jpeg'},
        {'name': 'Blue Colour Sofa Set', 'price': 10890, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c15.jpeg'},
        {'name': 'Kids Bed', 'price': 6000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c16.jpeg'},
        {'name': 'Royal Sofa Set', 'price': 30000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c17.jpeg'},
        {'name': 'Wooden Storage', 'price': 7000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c18.jpeg'},
        {'name': 'Wooden Border Full Size Mirror', 'price': 4000, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c19.jpeg'},
        {'name': 'Vintage Style Sofa', 'price': 9540, 'offer': '28% OFF', 'rating': '4.7', 'image': 'c20.jpeg'},
    ]

    sync_products('Furniture', products)

    return render(request, 'shop/furniture.html', {
        'products': products
    })


# =====================================================
# EYE PRODUCTS
# =====================================================

def eye(request):

    products = [
        {'name': 'Glittering Eye Shadow Palette', 'price': 650, 'offer': '20% OFF', 'rating': '4.2', 'image': 'e1.jpeg'},
        {'name': 'Insight Waterproof Eyeliner', 'price': 160, 'offer': '15% OFF', 'rating': '4.3', 'image': 'e2.jpeg'},
        {'name': 'Lakme Dark Eyeliner', 'price': 180, 'offer': '25% OFF', 'rating': '4.5', 'image': 'e3.jpeg'},
        {'name': 'Insight Extra Dark', 'price': 260, 'offer': '18% OFF', 'rating': '4.4', 'image': 'e4.jpeg'},
        {'name': 'Stila Waterproof Pen Eyeliner', 'price': 365, 'offer': '30% OFF', 'rating': '4.6', 'image': 'e5.jpeg'},
        {'name': 'Velvet Black Volume Magnetic Mascara', 'price': 450, 'offer': '22% OFF', 'rating': '4.1', 'image': 'e6.jpeg'},
        {'name': 'Dark Eyebrow Pencil', 'price': 69, 'offer': '28% OFF', 'rating': '4.7', 'image': 'e7.jpeg'},
        {'name': 'Maybelline Tattoo Studio', 'price': 650, 'offer': '20% OFF', 'rating': '4.3', 'image': 'e8.jpeg'},
        {'name': 'Clinique Mascara', 'price': 450, 'offer': '28% OFF', 'rating': '4.7', 'image': 'e9.jpeg'},
        {'name': 'A.M.G Eyebrow Marker', 'price': 750, 'offer': '28% OFF', 'rating': '4.7', 'image': 'e10.jpeg'},
        {'name': 'Lakme Bold Eyeliner', 'price': 450, 'offer': '28% OFF', 'rating': '4.7', 'image': 'e11.jpeg'},
        {'name': 'Sugar Extra Bold Eyeliner', 'price': 300, 'offer': '28% OFF', 'rating': '4.7', 'image': 'e12.jpeg'},
        {'name': 'Professional Makeup Eyeliner', 'price': 500, 'offer': '28% OFF', 'rating': '4.7', 'image': 'e13.jpeg'},
        {'name': 'Sky High Mascara', 'price': 800, 'offer': '28% OFF', 'rating': '4.7', 'image': 'e14.jpeg'},
        {'name': 'Mars Mascara', 'price': 450, 'offer': '28% OFF', 'rating': '4.7', 'image': 'e15.jpeg'},
        {'name': 'Waterproof Mascara', 'price': 650, 'offer': '28% OFF', 'rating': '4.7', 'image': 'e16.jpeg'},
        {'name': 'Mars Waterproof Eyeliner', 'price': 700, 'offer': '28% OFF', 'rating': '4.7', 'image': 'e17.jpeg'},
        {'name': 'Rare Beauty Mascara', 'price': 800, 'offer': '28% OFF', 'rating': '4.7', 'image': 'e18.jpeg'},
        {'name': 'Eye Shadow Palette', 'price': 500, 'offer': '28% OFF', 'rating': '4.7', 'image': 'eyeshadow.jpeg'},
        {'name': 'Fenty Beauty Eyeliner Thin Tip', 'price': 800, 'offer': '28% OFF', 'rating': '4.7', 'image': 'fenty.jpeg'},
    ]

    sync_products('Eye', products)

    return render(request, 'shop/eye.html', {
        'products': products
    })


# =====================================================
# BAG
# =====================================================

def bag(request):

    products = [
        {'name': "Women's Stylish Bag", 'price': 299, 'offer': '10% OFF', 'rating': '4.2', 'image': 'b1.jpeg'},
        {'name': 'Elegant Cute Bag', 'price': 199, 'offer': '15% OFF', 'rating': '4.3', 'image': 'b2.jpeg'},
        {'name': 'White Beautiful Bag', 'price': 300, 'offer': '25% OFF', 'rating': '4.5', 'image': 'b3.jpeg'},
        {'name': 'Red Leather Bag', 'price': 400, 'offer': '18% OFF', 'rating': '4.4', 'image': 'b4.jpeg'},
        {'name': 'Modern Leather Black Bag', 'price': 750, 'offer': '30% OFF', 'rating': '4.6', 'image': 'b5.jpeg'},
        {'name': 'Cute White Bag', 'price': 500, 'offer': '22% OFF', 'rating': '4.1', 'image': 'b6.jpeg'},
        {'name': 'Peach Colour Professional Bag', 'price': 560, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b7.jpeg'},
        {'name': 'Cute Office Bag', 'price': 450, 'offer': '20% OFF', 'rating': '4.3', 'image': 'b8.jpeg'},
        {'name': 'Cute Velvet Designed Bag', 'price': 850, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b9.jpeg'},
        {'name': 'Cute Cotton White Bag with Bow', 'price': 800, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b10.jpeg'},
        {'name': 'Cute Printed Cotton Bag', 'price': 900, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b11.jpeg'},
        {'name': 'Brown Professional Leather Bag', 'price': 950, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b12.jpeg'},
        {'name': 'Cute Brown Leather Bag', 'price': 900, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b13.jpeg'},
        {'name': 'Cute Brown Velvet Bag', 'price': 600, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b14.jpeg'},
        {'name': 'Black & White Bag with Bow', 'price': 495, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b15.jpeg'},
        {'name': 'Cute Bubbly White Bag', 'price': 200, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b16.jpeg'},
        {'name': 'Cute Woollen Bag', 'price': 700, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b17.jpeg'},
        {'name': 'Korean Woollen Bag', 'price': 600, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b18.jpeg'},
        {'name': 'Cute Woollen Bag with Red Bow', 'price': 700, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b19.jpeg'},
        {'name': 'Cute Handmade Woollen Bag', 'price': 900, 'offer': '28% OFF', 'rating': '4.7', 'image': 'b20.jpeg'},
    ]

    sync_products('Bag', products)

    return render(request, 'shop/bag.html', {
        'products': products
    })


# =====================================================
# REQUEST DATA HELPER
# =====================================================

def get_request_data(request):

    if request.content_type == 'application/json':

        try:
            return json.loads(request.body)

        except (json.JSONDecodeError, UnicodeDecodeError):
            return {}

    return request.POST


def login_required_json(request):

    if not request.user.is_authenticated:

        return JsonResponse({
            'success': False,
            'message': 'Please sign in first.'
        }, status=401)

    return None


# =====================================================
# ADD TO CART
# =====================================================

@require_POST
def add_to_cart(request):

    auth_error = login_required_json(request)

    if auth_error:
        return auth_error

    data = get_request_data(request)

    product_id = data.get('product_id')

    if not product_id:

        return JsonResponse({
            'success': False,
            'message': 'Product ID is required.'
        }, status=400)

    product = get_object_or_404(
        Product,
        id=product_id,
        is_active=True
    )

    cart, created = Cart.objects.get_or_create(
        user=request.user
    )

    item = CartItem.objects.filter(
        cart=cart,
        product_name=product.name,
        product_image=product.image
    ).first()

    if item:

        item.quantity += 1
        item.save()

    else:

        CartItem.objects.create(
            cart=cart,
            product_name=product.name,
            product_image=product.image,
            price=product.price,
            quantity=1
        )

    return JsonResponse({
        'success': True,
        'message': 'Product added to cart successfully!',
        'cart_count': sum(
            item.quantity for item in cart.items.all()
        )
    })


# =====================================================
# UPDATE CART ITEM QUANTITY
# =====================================================

@login_required(login_url='/signin/')
@require_POST
def update_cart_item(request):

    try:

        item_id = request.POST.get('item_id')
        quantity = int(request.POST.get('quantity'))

        if quantity < 1 or quantity > 99:

            return JsonResponse({
                'success': False,
                'message': 'Invalid quantity.'
            }, status=400)

        item = CartItem.objects.get(
            id=item_id,
            cart__user=request.user
        )

        item.quantity = quantity
        item.save()

        cart = item.cart

        total = sum(
            (
                product.price * product.quantity
                for product in cart.items.all()
            ),
            Decimal('0.00')
        )

        return JsonResponse({
            'success': True,
            'quantity': item.quantity,
            'total': str(total),
            'cart_count': sum(
                product.quantity for product in cart.items.all()
            )
        })

    except (CartItem.DoesNotExist, ValueError, TypeError):

        return JsonResponse({
            'success': False,
            'message': 'Invalid cart item.'
        }, status=400)


# =====================================================
# REMOVE CART ITEM
# =====================================================

@login_required(login_url='/signin/')
@require_POST
def remove_cart_item(request):

    try:

        item_id = request.POST.get('item_id')

        item = CartItem.objects.get(
            id=item_id,
            cart__user=request.user
        )

        cart = item.cart

        item.delete()

        remaining_items = cart.items.all()

        total = sum(
            (
                product.price * product.quantity
                for product in remaining_items
            ),
            Decimal('0.00')
        )

        return JsonResponse({
            'success': True,
            'total': str(total),
            'cart_count': sum(
                product.quantity for product in remaining_items
            )
        })

    except CartItem.DoesNotExist:

        return JsonResponse({
            'success': False,
            'message': 'Cart item not found.'
        }, status=404)


# =====================================================
# CART PAGE
# =====================================================

@login_required(login_url='/signin/')
def cart_page(request):

    cart = Cart.objects.filter(
        user=request.user
    ).first()

    items = cart.items.all() if cart else []

    total = sum(
        (
            item.price * item.quantity
            for item in items
        ),
        Decimal('0.00')
    )

    return render(request, 'shop/cart.html', {
        'cart_items': items,
        'cart_total': total
    })

# =====================================================
# GET CART DATA
# =====================================================

@login_required(login_url='/signin/')
def get_cart_data(request):

    cart = Cart.objects.filter(
        user=request.user
    ).first()

    if not cart:
        return JsonResponse({
            'success': True,
            'items': [],
            'cart_count': 0,
            'cart_total': '0.00'
        })

    items = cart.items.all()

    cart_count = sum(
        item.quantity for item in items
    )

    cart_total = sum(
        (
            item.price * item.quantity
            for item in items
        ),
        Decimal('0.00')
    )

    return JsonResponse({
        'success': True,
        'items': [
            {
                'id': item.id,
                'product_name': item.product_name,
                'product_image': item.product_image,
                'price': str(item.price),
                'quantity': item.quantity,
                'subtotal': str(item.price * item.quantity)
            }
            for item in items
        ],
        'cart_count': cart_count,
        'cart_total': str(cart_total)
    })
# =====================================================
# CHECKOUT
# =====================================================

@login_required(login_url='/signin/')
def checkout(request):

    # Explicit cart checkout
    if request.GET.get('mode') == 'cart':

        request.session['checkout_mode'] = 'cart'
        request.session.pop('buy_now_product_id', None)

    checkout_mode = request.session.get(
        'checkout_mode',
        'cart'
    )

    items = []

    if checkout_mode == 'buy_now':

        product_id = request.session.get(
            'buy_now_product_id'
        )

        if not product_id:
            return redirect('/')

        product = get_object_or_404(
            Product,
            id=product_id,
            is_active=True
        )

        items.append({
            'product_name': product.name,
            'product_image': product.image,
            'price': product.price,
            'quantity': 1
        })

    else:

        cart = Cart.objects.filter(
            user=request.user
        ).first()

        if cart:

            for item in cart.items.all():

                items.append({
                    'product_name': item.product_name,
                    'product_image': item.product_image,
                    'price': item.price,
                    'quantity': item.quantity
                })

    if not items:
        return redirect('/cart/')

    total = sum(
        (
            item['price'] * item['quantity']
            for item in items
        ),
        Decimal('0.00')
    )

    addresses = Address.objects.filter(
        user=request.user
    ).order_by('-is_default', '-created_at')

    return render(request, 'shop/checkout.html', {
        'items': items,
        'total': total,
        'addresses': addresses,
        'checkout_mode': checkout_mode
    })


# =====================================================
# BUY NOW
# =====================================================

@login_required(login_url='/signin/')
@require_POST
def buy_now(request):

    product_id = request.POST.get('product_id')

    if not product_id:
        return redirect('/')

    product = get_object_or_404(
        Product,
        id=product_id,
        is_active=True
    )

    request.session['checkout_mode'] = 'buy_now'
    request.session['buy_now_product_id'] = product.id

    return redirect('/checkout/')


# =====================================================
# PLACE ORDER
# =====================================================

@login_required(login_url='/signin/')
@require_POST
def place_order(request):

    checkout_mode = request.session.get(
        'checkout_mode',
        'cart'
    )

    payment_method = request.POST.get(
        'payment_method',
        'COD'
    )

    if payment_method != 'COD':

        return JsonResponse({
            'success': False,
            'message': 'Online payment is not available yet.'
        }, status=400)

    # ---------------------------------
    # GET PRODUCTS
    # ---------------------------------

    if checkout_mode == 'buy_now':

        product_id = request.session.get(
            'buy_now_product_id'
        )

        if not product_id:
            return redirect('/')

        product = get_object_or_404(
            Product,
            id=product_id,
            is_active=True
        )

        order_items = [{
            'name': product.name,
            'image': product.image,
            'price': product.price,
            'quantity': 1
        }]

        cart = None

    else:

        cart = Cart.objects.filter(
            user=request.user
        ).first()

        if not cart:
            return redirect('/cart/')

        cart_items = list(cart.items.all())

        if not cart_items:
            return redirect('/cart/')

        order_items = [{
            'name': item.product_name,
            'image': item.product_image,
            'price': item.price,
            'quantity': item.quantity
        } for item in cart_items]

    # ---------------------------------
    # GET OR CREATE ADDRESS
    # ---------------------------------

    address_id = request.POST.get('address_id')

    if address_id:

        address = get_object_or_404(
            Address,
            id=address_id,
            user=request.user
        )

    else:

        required_fields = [
            'full_name',
            'phone',
            'address_line1',
            'city',
            'state',
            'pincode'
        ]

        address_data = {
            field: request.POST.get(field, '').strip()
            for field in required_fields
        }

        if not all(address_data.values()):
            return redirect('/checkout/')

        address = Address.objects.create(
            user=request.user,
            full_name=address_data['full_name'],
            phone=address_data['phone'],
            address_line1=address_data['address_line1'],
            address_line2=request.POST.get(
                'address_line2', ''
            ).strip(),
            city=address_data['city'],
            state=address_data['state'],
            pincode=address_data['pincode'],
            landmark=request.POST.get(
                'landmark', ''
            ).strip()
        )

    # ---------------------------------
    # CALCULATE TOTAL
    # ---------------------------------

    total = sum(
        (
            item['price'] * item['quantity']
            for item in order_items
        ),
        Decimal('0.00')
    )

    # ---------------------------------
    # CREATE ORDER
    # ---------------------------------

    with transaction.atomic():

        order = Order.objects.create(
            user=request.user,
            total_amount=total,

            full_name=address.full_name,
            phone=address.phone,
            address_line1=address.address_line1,
            address_line2=address.address_line2,
            city=address.city,
            state=address.state,
            pincode=address.pincode,
            landmark=address.landmark,

            payment_method='COD',
            payment_status='Pending',
            status='Confirmed'
        )

        for item in order_items:

            OrderItem.objects.create(
                order=order,
                product_name=item['name'],
                product_image=item['image'],
                price=item['price'],
                quantity=item['quantity']
            )

        # Clear cart only for cart checkout
        if checkout_mode != 'buy_now':
            cart.items.all().delete()

    # ---------------------------------
    # CLEAR CHECKOUT SESSION
    # ---------------------------------

    request.session.pop('checkout_mode', None)
    request.session.pop('buy_now_product_id', None)

    return redirect('/orders/')


# =====================================================
# WISHLIST PAGE
# =====================================================

@login_required(login_url='/signin/')
def wishlist_page(request):

    items = WishlistItem.objects.filter(
        user=request.user
    ).order_by('-added_at')

    return render(request, 'shop/wishlist.html', {
        'items': items
    })


# =====================================================
# ADD TO WISHLIST
# =====================================================

@require_POST
def add_to_wishlist(request):

    auth_error = login_required_json(request)

    if auth_error:
        return auth_error

    data = get_request_data(request)

    product_id = data.get('product_id')

    if not product_id:

        return JsonResponse({
            'success': False,
            'message': 'Product ID is required.'
        }, status=400)

    product = get_object_or_404(
        Product,
        id=product_id,
        is_active=True
    )

    item, created = WishlistItem.objects.get_or_create(
        user=request.user,
        product_name=product.name,
        product_image=product.image,
        defaults={
            'price': product.price
        }
    )

    return JsonResponse({
        'success': True,
        'item_id': item.id,
        'already_added': not created,
        'message': 'Product added to wishlist.'
    })


# =====================================================
# REMOVE FROM WISHLIST
# =====================================================

@require_POST
def remove_from_wishlist(request):

    auth_error = login_required_json(request)

    if auth_error:
        return auth_error

    data = get_request_data(request)

    item_id = data.get('item_id')
    product_id = data.get('product_id')

    if item_id:

        item = get_object_or_404(
            WishlistItem,
            id=item_id,
            user=request.user
        )

    elif product_id:

        product = get_object_or_404(
            Product,
            id=product_id,
            is_active=True
        )

        item = get_object_or_404(
            WishlistItem,
            user=request.user,
            product_name=product.name,
            product_image=product.image
        )

    else:

        return JsonResponse({
            'success': False,
            'message': 'Item ID or Product ID is required.'
        }, status=400)

    item.delete()

    return JsonResponse({
        'success': True,
        'message': 'Product removed from wishlist.'
    })


# =====================================================
# GET WISHLIST DATA
# =====================================================

@require_http_methods(["GET"])
def get_wishlist_data(request):

    auth_error = login_required_json(request)

    if auth_error:
        return auth_error

    items = WishlistItem.objects.filter(
        user=request.user
    ).values(
        'product_name',
        'product_image'
    )

    wishlist_products = []

    for item in items:

        product = Product.objects.filter(
            name=item['product_name'],
            image=item['product_image'],
            is_active=True
        ).first()

        if product:
            wishlist_products.append(product.id)

    return JsonResponse({
        'success': True,
        'product_ids': wishlist_products
    })


# =====================================================
# ORDERS PAGE
# =====================================================

@login_required(login_url='/signin/')
def orders_page(request):

    orders = Order.objects.filter(
        user=request.user
    ).prefetch_related(
        'items'
    ).order_by('-created_at')

    return render(request, 'shop/orders.html', {
        'orders': orders
    })

# ================= CONTACT US =================

def contact(request):

    success_message = ''

    if request.method == 'POST':

        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        subject = request.POST.get('subject', '').strip()
        message = request.POST.get('message', '').strip()

        if name and email and subject and message:

            ContactEnquiry.objects.create(
                name=name,
                email=email,
                subject=subject,
                message=message
            )

            success_message = 'Your enquiry has been submitted successfully!'

        else:
            success_message = 'Please fill in all the fields.'

    return render(request, 'shop/contact.html', {
        'success_message': success_message
    })


# ================= PRIVACY POLICY =================

def privacy_policy(request):
    return render(request, 'shop/privacy_policy.html')


# ================= TERMS AND CONDITIONS =================

def terms_and_conditions(request):
    return render(request, 'shop/terms_and_conditions.html')


# ================= PRODUCT SEARCH =================

def search_products(request):

    query = request.GET.get('q', '').strip().lower()

    # Search keywords and their existing page URL names
    category_pages = {
        'shoes': 'shoes',
        'shoe': 'shoes',

        'kurthi': 'kurthi',
        'kurtis': 'kurthi',

        'saree': 'sarees',
        'sarees': 'sarees',

        'skincare': 'skincare',
        'skin care': 'skincare',

        'watch': 'watch',
        'watches': 'watch',

        'perfume': 'perfume',
        'perfumes': 'perfume',

        'mensshoes': 'mensshoes',
        'mens shoes': 'mensshoes',
        'men shoes': 'mensshoes',

        'menswear': 'menswear',
        'men wear': 'menswear',
        'mens wear': 'menswear',

        'makeup': 'makeup',
        'laptop': 'laptop',
        'laptops': 'laptop',
        'lipstick': 'lipstick',
        'lipsticks': 'lipstick',

        'decor': 'decors',
        'decors': 'decors',

        'gadgets': 'gadgets',
        'electronics': 'gadgets',

        'furniture': 'furniture',
        'eye': 'eye',
        'eyewear': 'eye',

        'bag': 'bag',
        'bags': 'bag',
    }

    # Open the matching category page
    if query in category_pages:
        return redirect(category_pages[query])

    # Otherwise search products by name or category
    products = Product.objects.filter(is_active=True)

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(category__icontains=query)
        )

    return render(request, 'shop/search_results.html', {
        'products': products,
        'query': query
    })

