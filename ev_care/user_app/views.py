from django.shortcuts import render,redirect,get_object_or_404
from django.contrib.auth import authenticate,login,logout
from django.urls import reverse_lazy
from django.views.generic import View,CreateView,UpdateView,DeleteView,ListView,TemplateView,DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse
from user_app.models import *
from user_app.forms import *
from service_app.models import *
from charging_center.models import *
from charging_center.forms import *
from django.utils import timezone
from django.http import HttpResponseForbidden
import razorpay
import random
from django.db import transaction
import time
from django.core.mail import send_mail
from django.conf import settings

import json
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_protect,csrf_exempt
from django.contrib.auth.decorators import login_required
from django.db import transaction



# Create your views here.

class UserRegistration(CreateView):
    model =CustomUser
    form_class =UserRegistrationform
    template_name = 'signup.html'
    success_url = reverse_lazy('signin')

    def form_valid(self, form):
        obj = form.save(commit=False)
        obj.set_password(form.cleaned_data['password'])
        obj.save()
        return redirect("signin")

class SigninView(View):

    def get(self, request):
        return render(request, "signin.html")

    def post(self, request):
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is None:
            messages.error(request, "Invalid username or password")
            return redirect("signin")

        login(request, user)

        if user.user_type == "user":
            return redirect("home")

        elif user.user_type == "service_center":
            return redirect("servicelist")

        return redirect("signin")

# LogoutView  
class LogoutView(View):

    def get(self,request):
        
        logout(request)

        return redirect("home")
    
class BaseView(TemplateView):
    template_name = "home.html"

class PasswordForgotView(View):
    
    def get(self, request):
        return render(request, "forgot.html")

    def post(self, request):
        username = request.POST.get('username')
        email = request.POST.get('email')

        try:
            user = CustomUser.objects.get(username=username, email=email)

            otp = str(random.randint(1000,9999))

            # Store OTP in session
            request.session['reset_otp'] = otp
            request.session['reset_user_id'] = user.id
            request.session['otp_time'] = int(time.time())

            send_mail(
                subject="Password Reset OTP - EV Care",
                message=f"Your OTP is {otp}. Valid for 5 minutes.",
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[email],
                fail_silently=False,
            )

            messages.success(request, "OTP sent to your email.")
            return redirect('verify-otp')

        except CustomUser.DoesNotExist:
            messages.error(request, "Invalid username or email")
            return redirect('forgot-password')
        
class VerifyOTPView(View):
    
    def get(self, request):
        return render(request, "verify_otp.html")

    def post(self, request):
        entered_otp = request.POST.get('otp')

        session_otp = request.session.get('reset_otp')
        otp_time = request.session.get('otp_time')

        # OTP validity: 5 minutes
        if not session_otp or not otp_time:
            messages.error(request, "OTP expired. Try again.")
            return redirect('forgot-password')

        if time.time() - otp_time > 300:
            request.session.flush()
            messages.error(request, "OTP expired. Try again.")
            return redirect('forgot-password')

        if entered_otp != session_otp:
            messages.error(request, "Invalid OTP")
            return redirect('verify-otp')

        # OTP verified
        request.session['otp_verified'] = True
        messages.success(request, "OTP verified successfully.")
        return redirect('reset-password')

class ResetPasswordView(View):
    
    def get(self, request):
        if not request.session.get('otp_verified'):
            return redirect('forgot-password')

        return render(request, "reset_password.html")

    def post(self, request):
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')

        if password1 != password2:
            messages.error(request, "Passwords do not match")
            return redirect('reset-password')

        user_id = request.session.get('reset_user_id')
        user = CustomUser.objects.get(id=user_id)

        user.set_password(password1)
        user.save()

        # Clear session
        request.session.flush()

        messages.success(request, "Password reset successful.")
        return redirect('signin')

class VehicleAddView(LoginRequiredMixin,CreateView):
    login_url="signin"
    model = Vehicle

    form_class = VechicleRegistrationForm

    template_name = "vechicle_add.html"

    success_url = reverse_lazy("home")

    def form_valid(self,form):
        print(self.request.user)
        vehicle = form.save(commit=False)
        vehicle.user = self.request.user
        vehicle.save()
        return redirect(self.success_url)

class VehicleUpdateView(LoginRequiredMixin,UpdateView):
    login_url="signin"
    model = Vehicle
    form_class = VechicleRegistrationForm
    template_name = "vehicle_edit.html"
    success_url = reverse_lazy("listv")
    def get_queryset(self):
        return Vehicle.objects.filter(user=self.request.user)
    def get_success_url(self):
        return reverse("listv", kwargs={"pk": self.object.pk})
    
class VehicleListView(LoginRequiredMixin, ListView):
    login_url = "signin"
    model = Vehicle
    template_name = "vehicle_list.html"
    context_object_name = "vehicles"

    def get_queryset(self):
        return Vehicle.objects.filter(user=self.request.user)

class VehicleDeleteView(LoginRequiredMixin,DeleteView):
    login_url="signin"
    model = Vehicle
    template_name = "vehicle_delete_confirm.html"
    success_url = reverse_lazy("home")
    
class UserServiceListView(LoginRequiredMixin,ListView):
    login_url="signin"
    model = ServiceCentre
    template_name = "userservicelist.html"
    context_object_name='vehicle'
    
class UserListProductView(LoginRequiredMixin,ListView):
    login_url="signin"
    model = Products
    template_name = 'userproductlist.html'
    context_object_name = 'products'

    def get_queryset(self):
        return Products.objects.filter(service_centre_id=self.kwargs['service_centre_id'])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['service_centre_id'] = self.kwargs['service_centre_id']
        return context
    
class ServiceCreateView(LoginRequiredMixin,CreateView):
    login_url="signin"
    model = EVService
    form_class = EVservicerq
    template_name = 'service_request.html'
    success_url = reverse_lazy('home')

    def form_valid(self, form):
        obj = form.save(commit=False)
        obj.user = self.request.user
        obj.service_centre_id = self.kwargs['service_centre_id']
        obj.save()
        self.object = obj
        return super().form_valid(form)
    
class ServiceRquestList(LoginRequiredMixin, ListView):
    login_url = "signin"
    model = EVService
    template_name = 'service_requestlist.html'
    context_object_name = 'service'

    def get_queryset(self):
        # Return only services for the logged-in user
        return EVService.objects.filter(user=self.request.user).order_by('-created_at')
    
class ServiceUpdate(LoginRequiredMixin,UpdateView):
    login_url="signin"
    model = EVService
    form_class = EVservicerq
    template_name = "serviceupdate.html"
    success_url = reverse_lazy("servicerequest")
    def get_queryset(self):
            return EVService.objects.filter(user=self.request.user)
    def dispatch(self, request, *args, **kwargs):
        service = self.get_object()
        if service.status == "assigned":
            messages.error(request, "This service has already been assigned and cannot be updated.")
            return redirect("servicerequest", pk=service.pk)
        return super().dispatch(request, *args, **kwargs)
    def get_success_url(self):
        return reverse("servicerequest", kwargs={"pk": self.object.pk})
    
class ServiceDelete(LoginRequiredMixin,DeleteView):
    login_url="signin"
    model = EVService
    template_name = "servicedelete.html"
    success_url = reverse_lazy("home")
    def get_queryset(self):
        return EVService.objects.filter(user=self.request.user)
    def dispatch(self, request, *args, **kwargs):
        service = self.get_object()
        if service.status == "assigned":
            messages.error(request, "This service has already been assigned and cannot be updated.")
            return redirect("servicerequest", pk=service.pk)
        return super().dispatch(request, *args, **kwargs)

class ServicePaymentView(LoginRequiredMixin, View):
    login_url = 'signin'

    def get(self, request, service_id):
        # Fetch the service
        service = get_object_or_404(EVService, id=service_id, user=request.user)

        # Allow payment only if completed & not already paid
        if service.status != 'completed' or service.payment == 'completed':
            return HttpResponseForbidden("Payment not allowed")

        # Amount in paise for Razorpay
        amount = int(service.price * 100)

        # Create Razorpay order
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

        razorpay_order = client.order.create({
            "amount": amount,
            "currency": "INR",
            "payment_capture": 1
        })

        # Create or get ServicePayment record
        payment, created = ServicePayment.objects.get_or_create(
            service=service,
            defaults={
                "user": request.user,
                "payment_method": "online",
                "amount": service.price,  # store in rupees
            }
        )

        payment.razorpay_order_id = razorpay_order["id"]
        payment.save()

        # Pass data to template
        context = {
            "service": service,
            "amount": service.price,
            "key_id": settings.RAZORPAY_KEY_ID,
            "order_id": razorpay_order["id"],
            "user_phone": getattr(request.user, "phone", ""),  # safe fallback
        }

        return render(request, "payment.html", context)

    def post(self, request, service_id):
        # Fetch service and payment
        service = get_object_or_404(EVService, id=service_id, user=request.user)
        payment = get_object_or_404(ServicePayment, service=service)

        # Update payment info from Razorpay
        payment.razorpay_payment_id = request.POST.get("razorpay_payment_id")
        payment.razorpay_signature = request.POST.get("razorpay_signature")
        payment.is_paid = True
        payment.payment_method = "online"
        payment.paid_at = timezone.now()
        payment.save()

        # Mark EVService as paid
        service.payment = 'completed'
        service.save()

        return redirect("home") 

class BuyProductView(LoginRequiredMixin, CreateView):
    login_url = 'signin'
    model = ProductOrder
    fields = ['quantity']
    template_name = 'buy_product.html'

    def dispatch(self, request, *args, **kwargs):
        self.product = get_object_or_404(Products, id=self.kwargs['product_id'])
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        requested_qty = form.cleaned_data['quantity']

        # Stock check BEFORE order creation
        if requested_qty > self.product.quantity:
            messages.error(
                self.request,
                f"Sorry! Only {self.product.quantity} items are available."
            )
            return redirect(
                    reverse(
                            'userproductlist',
            kwargs={'service_centre_id': self.product.service_centre.id}
                )
        )

        # Save order
        form.instance.user = self.request.user
        form.instance.product = self.product
        form.instance.service_centre = self.product.service_centre

        response = super().form_valid(form)

        # Razorpay order creation
        client = razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )
        client.session.timeout = 15

        razorpay_order = client.order.create({
            "amount": int(self.object.total_amount * 100),
            "currency": "INR",
            "payment_capture": 1
        })

        self.object.razorpay_order_id = razorpay_order['id']
        self.object.save(update_fields=['razorpay_order_id'])

        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['product'] = self.product
        return context

    def get_success_url(self):
        return reverse_lazy(
            'razorpay_checkout',
            kwargs={'order_id': self.object.id}
        )
@login_required
def razorpay_checkout(request, order_id):
    order = get_object_or_404(
        ProductOrder,
        id=order_id,
        user=request.user
    )

    context = {
        'order': order,
        'razorpay_key': settings.RAZORPAY_KEY_ID,
        'amount': int(order.total_amount * 100),
    }

    return render(request, 'razorpay_checkout.html', context)

@require_POST
@csrf_protect
@login_required
def razorpay_verify(request, order_id):

    order = get_object_or_404(
        ProductOrder,
        id=order_id,
        user=request.user
    )

    if order.payment_status == 'paid':
        return JsonResponse({
            "status": "success",
            "redirect_url": reverse('order_success', kwargs={'order_id': order.id})
        })

    try:
        data = json.loads(request.body)

        razorpay_payment_id = data.get('razorpay_payment_id')
        razorpay_order_id = data.get('razorpay_order_id')
        razorpay_signature = data.get('razorpay_signature')

        if razorpay_order_id != order.razorpay_order_id:
            order.payment_status = 'failed'
            order.save(update_fields=['payment_status'])
            return JsonResponse({"status": "failed"})

        client = razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )

        client.utility.verify_payment_signature({
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature
        })

        with transaction.atomic():

            product = Products.objects.select_for_update().get(
                id=order.product_id
            )

            if product.quantity < order.quantity:
                order.payment_status = 'failed'
                order.save(update_fields=['payment_status'])
                return JsonResponse({"status": "failed"})

            product.quantity -= order.quantity
            product.save(update_fields=['quantity'])

            order.payment_status = 'paid'
            order.razorpay_payment_id = razorpay_payment_id
            order.razorpay_signature = razorpay_signature
            order.save(update_fields=[
                'payment_status',
                'razorpay_payment_id',
                'razorpay_signature'
            ])

        return JsonResponse({
            "status": "success",
            "redirect_url": reverse('order_success', kwargs={'order_id': order.id})
        })


    except Exception as e:
        import traceback
        print("VERIFY ERROR:", str(e))
        traceback.print_exc()
        return JsonResponse({"status": "failed"})

    
def payment_failed(request):
    return render(request, 'payment_failed.html')


def order_success(request, order_id):
    order = get_object_or_404(ProductOrder, id=order_id)
    return render(request, 'order_success.html', {'order': order})


class BuyedProductList(LoginRequiredMixin,ListView):
    login_url = 'signin'
    model = ProductOrder
    template_name = 'buy_product_list.html'
    context_object_name = 'buyproduct'

    def get_queryset(self):
        return ProductOrder.objects.filter(user=self.request.user).order_by('-created_at')
    


class ChargingStationListView(ListView):
    model = ChargingStations
    template_name = "station_list.html"
    context_object_name = "stations"

    def get_queryset(self):
        return ChargingStations.objects.filter(is_approved=True)
    
class CreateBookingView(LoginRequiredMixin, CreateView):
    model = Booking
    form_class = BookingForm
    template_name = 'create_booking.html'
    
    def dispatch(self, request, *args, **kwargs):
        self.station = get_object_or_404(ChargingStations, id=self.kwargs.get('station_id'), is_approved=True)
        return super().dispatch(request, *args, **kwargs)
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        kwargs['station'] = self.station
        return kwargs
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['station'] = self.station
        return context
    
    def get_success_url(self):
        return reverse_lazy('my_bookings')
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        form.instance.station = self.station 
        form.instance.status = 'confirmed'

        duration = form.instance.end_time - form.instance.start_time
        hours = Decimal(duration.total_seconds()) / Decimal('3600')

        form.instance.total_cost = (
        self.station.rate_per_slot * hours
        ).quantize(Decimal('0.01'))

        messages.success(
            self.request,
            f'Booking confirmed for {self.station.name}!'
        )

        return super().form_valid(form)


    def form_invalid(self, form):
        messages.error(self.request, 'Please correct the errors below.')
        
        # Add debug print
        print("Form is invalid")
        print(form.errors)
        
        return super().form_invalid(form)

class MyBookingsView(LoginRequiredMixin, ListView):
    model = Booking
    template_name = 'my_bookings.html'
    context_object_name = 'bookings'
    paginate_by = 10
    
    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).order_by('-start_time')

@login_required
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    
    if booking.status in ['pending', 'confirmed']:
        booking.status = 'cancelled'
        booking.save()
        messages.success(request, 'Booking cancelled successfully!')
    else:
        messages.error(request, 'This booking cannot be cancelled.')
    
    return redirect('my_bookings')

@login_required
def check_availability(request, station_id):
    station = get_object_or_404(ChargingStations, id=station_id, is_approved=True)
    
    if request.method == 'POST':
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        connector_id = request.POST.get('connector')
        
        # Convert string to datetime
        start_time = timezone.datetime.fromisoformat(start_time)
        end_time = timezone.datetime.fromisoformat(end_time)
        
        # Check availability
        overlapping = Booking.objects.filter(
            station=station,
            connector_id=connector_id,
            status__in=['pending', 'confirmed'],
            start_time__lt=end_time,
            end_time__gt=start_time
        )
        
        is_available = not overlapping.exists()
        
        return JsonResponse({
            'available': is_available,
            'message': 'Slot is available!' if is_available else 'Slot is already booked for this time.'
        })
    
    return render(request, 'check_availability.html', {'station': station})

@csrf_exempt
def check_availability(request):
    if request.method == 'POST':
        try:
            # Get data from POST request
            station_id = request.POST.get('station_id')
            connector_id = request.POST.get('connector_id')
            start_time = request.POST.get('start_time')
            end_time = request.POST.get('end_time')
            
            # Check if all required fields are present
            if not all([station_id, connector_id, start_time, end_time]):
                return JsonResponse({
                    'error': 'Missing required fields'
                }, status=400)
            
            # Convert string to datetime
            start_time = timezone.datetime.fromisoformat(start_time)
            end_time = timezone.datetime.fromisoformat(end_time)
            
            # Make them timezone-aware
            start_time = timezone.make_aware(start_time) if timezone.is_naive(start_time) else start_time
            end_time = timezone.make_aware(end_time) if timezone.is_naive(end_time) else end_time
            
            # Check for overlapping bookings
            overlapping = Booking.objects.filter(
                station_id=station_id,
                connector_id=connector_id,
                status__in=['pending', 'confirmed'],
                start_time__lt=end_time,
                end_time__gt=start_time
            )
            
            is_available = not overlapping.exists()
            
            return JsonResponse({
                'available': is_available,
                'message': 'Slot is available!' if is_available else 'This time slot is already booked'
            })
            
        except ValueError as e:
            return JsonResponse({
                'error': f'Invalid datetime format: {str(e)}'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'error': str(e)
            }, status=500)
    
    return JsonResponse({'error': 'Invalid request method'}, status=400)


@login_required
def get_connectors(request):
    station_id = request.GET.get('station_id')
    connectors = Connector.objects.filter(chargingstations__id=station_id).distinct()
    data = {
        'connectors': [{'id': c.id, 'name': c.name} for c in connectors]
    }
    return JsonResponse(data)

@login_required
def get_station_rate(request, station_id):
    station = get_object_or_404(ChargingStations, id=station_id)
    return JsonResponse({'rate': float(station.rate_per_slot)})
