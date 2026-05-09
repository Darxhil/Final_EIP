import json
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from .models import SavedLocation
from twilio.rest import Client
from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from .models import EmergencyContact
from django.http import JsonResponse



@login_required
def send_sos(request):
    if request.method == "POST":
        lat = request.POST.get("latitude")
        lng = request.POST.get("longitude")

        try:
            contact = EmergencyContact.objects.get(user=request.user)
        except EmergencyContact.DoesNotExist:
            return JsonResponse({"error": "No emergency contact set"}, status=400)

        message_body = f"""
🚨 EMERGENCY ALERT 🚨
{request.user.username} needs help!

Location:
https://www.google.com/maps?q={lat},{lng}
        """

        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)

        client.messages.create(
            body=message_body,
            from_=settings.TWILIO_PHONE_NUMBER,
            to=contact.phone_number
        )

        return JsonResponse({"status": "sent"})

@login_required
def save_emergency_contact(request):
    if request.method == "POST":
        phone = request.POST.get("phone").replace(" ", "").strip()

        if not phone.startswith("+"):
            phone = "+91" + phone

        EmergencyContact.objects.update_or_create(
            user=request.user,
            defaults={"phone_number": phone}
        )

        return JsonResponse({"status": "saved"})

def map_view(request):
    return render(request, 'maps_app/map.html', {
        'GOOGLE_MAPS_API_KEY': settings.GOOGLE_MAPS_API_KEY
    })

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('map')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

@login_required
def save_location(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            name = data.get('name')
            description = data.get('description', '')
            latitude = float(data.get('latitude'))
            longitude = float(data.get('longitude'))

            location = SavedLocation.objects.create(
                user=request.user,
                name=name,
                description=description,
                latitude=latitude,
                longitude=longitude
            )
            return JsonResponse({'status': 'success', 'id': location.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)

@login_required
def get_saved_locations(request):
    locations = SavedLocation.objects.filter(user=request.user)
    data = [
        {
            'id': loc.id,
            'name': loc.name,
            'description': loc.description,
            'latitude': loc.latitude,
            'longitude': loc.longitude
        } for loc in locations
    ]
    return JsonResponse({'locations': data})

@login_required
def delete_location(request, location_id):
    if request.method == 'DELETE':
        try:
            location = SavedLocation.objects.get(id=location_id, user=request.user)
            location.delete()
            return JsonResponse({'status': 'success'})
        except SavedLocation.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Location not found'}, status=404)
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)
