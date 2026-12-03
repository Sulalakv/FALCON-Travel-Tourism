import re
from django.shortcuts import render, redirect
from django.db import transaction
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.utils.http import url_has_allowed_host_and_scheme
from .models import Destination, Package, Booking, ContactMessage, Guide, Service, NewsletterSubscriber
from .forms import BookingForm, ContactForm, NewsletterForm


DURATION_BUCKETS = {
    'day-1': (1, 1),
    '2-4 days': (2, 4),
    '5-7 days': (5, 7),
    '7+ days': (7, None),
}


def _normalize_duration_param(duration: str) -> str:
    if duration == '7  days':
        return '7+ days'
    return duration


def _package_matches_duration(pkg_duration: str, selected_duration: str) -> bool:
    bucket = DURATION_BUCKETS.get(selected_duration)
    if bucket is None:
        return True

    day_part = (pkg_duration or '').split('/')[0]
    numbers = [int(n) for n in re.findall(r'\d+', day_part)]
    if not numbers:
        return False

    min_days = numbers[0]
    if '+' in day_part:
        max_days = None
    elif len(numbers) >= 2:
        max_days = numbers[1]
    else:
        max_days = numbers[0]

    bucket_min, bucket_max = bucket
    if max_days is not None and max_days < bucket_min:
        return False
    if bucket_max is not None and min_days > bucket_max:
        return False
    return True


def home_view(request):
    destinations = Destination.objects.all()
    popular_destinations = Destination.objects.filter(is_popular=True)
    packages = Package.objects.filter(is_featured=True)
    guides = Guide.objects.all()
    services = Service.objects.all()
    
    where_to = request.GET.get('where_to', '').strip()
    destination_select = request.GET.get('destination_select', '').strip()
    duration = _normalize_duration_param(request.GET.get('duration', '').strip())
    
    filtered_packages = packages
    is_searched = False
    
    if where_to or (destination_select and destination_select != 'destination') or (duration and duration != 'duration'):
        is_searched = True
        filtered_packages = Package.objects.all()
        
        if where_to:
            filtered_packages = filtered_packages.filter(destination__name__icontains=where_to)
        elif destination_select and destination_select != 'destination':
            filtered_packages = filtered_packages.filter(destination__name__iexact=destination_select)
            
        if duration and duration != 'duration':
            if duration in DURATION_BUCKETS:
                matching_ids = [
                    pkg.id for pkg in filtered_packages
                    if _package_matches_duration(pkg.duration, duration)
                ]
                filtered_packages = filtered_packages.filter(id__in=matching_ids)
            else:
                filtered_packages = filtered_packages.none()

    context = {
        'destinations': destinations,
        'popular_destinations': popular_destinations,
        'packages': filtered_packages,
        'guides': guides,
        'services': services,
        'is_searched': is_searched,
        'search_where_to': where_to,
        'search_destination': destination_select,
        'search_duration': duration,
    }
    return render(request, 'index.html', context)


def about_view(request):
    guides = Guide.objects.all()
    context = {
        'guides': guides
    }
    return render(request, 'about.html', context)


def packages_view(request):
    packages = Package.objects.all()
    context = {
        'packages': packages
    }
    return render(request, 'packages.html', context)


def gallery_view(request):
    destinations = Destination.objects.all()
    context = {
        'destinations': destinations,
    }
    return render(request, 'gallery.html', context)


def booking_view(request):
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)

            if request.user.is_authenticated:
                booking.user = request.user

            try:
                with transaction.atomic():
                    if booking.package:
                        package = (
                            Package.objects
                            .select_for_update()
                            .get(pk=booking.package.pk)
                        )

                        if booking.num_guests > package.available_slots:
                            form.add_error(
                                'num_guests',
                                f"Only {package.available_slots} slot(s) are "
                                "available for this package."
                            )
                            raise ValueError("Insufficient package capacity.")

                        booking.package = package

                    booking.save()

            except ValueError:
                messages.error(
                    request,
                    "The selected package does not have enough available slots."
                )
            else:
                messages.success(
                    request,
                    f"Thank you, {booking.name}! Your booking "
                    f"#{booking.booking_code} for "
                    f"{booking.destination or booking.package} "
                    f"(${booking.total_price}) has been received successfully."
                )

                if request.user.is_authenticated:
                    return redirect('my_bookings')

                return redirect('booking')
        else:
            messages.error(request, "Failed to submit booking request. Please verify the required fields.")
    else:
        initial_data = {}
        dest_id = request.GET.get('dest')
        pkg_id = request.GET.get('pkg')

        if request.user.is_authenticated:
            initial_data['name'] = f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
            initial_data['email'] = request.user.email

        if pkg_id:
            try:
                pkg = Package.objects.get(id=pkg_id)
                initial_data['package'] = pkg
                if pkg.destination:
                    initial_data['destination'] = pkg.destination
            except Package.DoesNotExist:
                pass
        elif dest_id:
            try:
                dest = Destination.objects.get(id=dest_id)
                initial_data['destination'] = dest
            except Destination.DoesNotExist:
                pass

        form = BookingForm(initial=initial_data)
        
    context = {
        'form': form,
        'packages': Package.objects.all(),
        'destinations': Destination.objects.all(),
    }
    return render(request, 'booking.html', context)


def contact_view(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            contact = form.save()
            messages.success(request, f"Thank you {contact.name}! Your message has been sent successfully. We will get back to you shortly.")
            return redirect('contact')
        else:
            messages.error(request, "Failed to send message. Please verify input fields.")
    else:
        initial_data = {}
        if request.user.is_authenticated:
            initial_data['name'] = f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
            initial_data['email'] = request.user.email
            if hasattr(request.user, 'profile') and request.user.profile.phone_number:
                initial_data['phone'] = request.user.profile.phone_number
        form = ContactForm(initial=initial_data)
        
    context = {
        'form': form
    }
    return render(request, 'contact.html', context)


def newsletter_subscribe_view(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Please provide a valid email address.")
        else:
            if NewsletterSubscriber.objects.filter(email__iexact=email).exists():
                messages.info(request, "You are already subscribed to our newsletter!")
            else:
                NewsletterSubscriber.objects.create(email=email)
                messages.success(request, "Thank you for subscribing to Falcon Travel newsletter!")

    referer = request.META.get('HTTP_REFERER', '')
    if referer and url_has_allowed_host_and_scheme(
        referer,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(referer)
    return redirect('home')
