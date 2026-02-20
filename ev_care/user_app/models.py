from django.utils import timezone
from django.conf import settings
from django.db import models
from service_app.models import *
from charging_center.models import *
from django.core.exceptions import ValidationError,ObjectDoesNotExist
from decimal import Decimal
from datetime import datetime

from django.contrib.auth.models import AbstractUser

# Create your models here.

class CustomUser(AbstractUser):

    phone = models.CharField(max_length=15)

    USER = 'user'
    SERVICE_CENTER = 'service_center'

    USER_TYPE_CHOICES = [
        (USER, 'User'),
        (SERVICE_CENTER, 'Service Center'),
    ]
    user_type = models.CharField(
        max_length=20,
        choices=USER_TYPE_CHOICES,
        default=USER
    )


#  Vechichle Registration
class Vehicle(models.Model):
    user = models.OneToOneField(CustomUser,on_delete=models.CASCADE,null=True,blank=True)
    brand = models.CharField(max_length=100,null=True,blank=True)
    model = models.CharField(max_length=100,null=True,blank=True)
    connector_type = models.CharField(max_length=100,choices=[('type1', 'Type 1'),
        ('type2', 'Type 2'),
        ('ccs2', 'CCS2'),
        ('gbt', 'GB/T'),
        ('chademo', 'CHAdeMO'),])
    vin = models.CharField(max_length=30,null=True,blank=True)
    registration_num = models.CharField(max_length=100,null=True)

class EVService(models.Model):

    SERVICE_CATEGORY_CHOICES = [
        ('software', 'Software Update'),
        ('charging', 'Charging Service'),
        ('battery', 'Battery Service'),
        ('water', 'Water Wash'),
        ('mechanical', 'Mechanical Service'),
        ('electrical', 'Electrical Service'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('assigned', 'Assigned'),
        ('completed', 'Completed'),
    ]
    category = models.CharField(max_length=20,choices=SERVICE_CATEGORY_CHOICES)
    service_centre = models.ForeignKey(ServiceCentre,on_delete=models.CASCADE,related_name='ev_services')
    user = models.ForeignKey(CustomUser,on_delete=models.CASCADE)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20,choices=STATUS_CHOICES,default='pending')
    price = models.DecimalField(max_digits=8,decimal_places=2,null=True,blank=True)
    payment = models.TextField(choices=[('pending','pending'),
                                        ('completed','completed')],default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class ServicePayment(models.Model):
    service = models.OneToOneField(EVService,on_delete=models.CASCADE,related_name="service_payment")
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    payment_method = models.CharField(
        max_length=20,
        choices=[
            ('online', 'Online'),
            ('cash', 'Cash'),
        ]
    )

    # Razorpay fields (only for online payment)
    razorpay_order_id = models.CharField(max_length=100, null=True, blank=True)
    razorpay_payment_id = models.CharField(max_length=100, null=True, blank=True)
    razorpay_signature = models.TextField(null=True, blank=True)

    is_paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)


class ProductOrder(models.Model):
    PAYMENT_STATUS = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    )

    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    product = models.ForeignKey(Products, on_delete=models.CASCADE)
    service_centre = models.ForeignKey(ServiceCentre, on_delete=models.CASCADE, null=True, blank=True)

    ORDER_STATUS_CHOICES = (
        ('pending', 'Pending'), 
        ('received', 'Received'),
    )

    order_status = models.CharField(
        max_length=20,
        choices=ORDER_STATUS_CHOICES,
        default='pending'
    )
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)

    razorpay_order_id = models.CharField(max_length=100, blank=True, null=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=200, blank=True, null=True)

    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        self.price = self.product.price
        self.total_amount = self.price * self.quantity
        super().save(*args, **kwargs)


class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]
    
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='bookings')
    station = models.ForeignKey(ChargingStations, on_delete=models.CASCADE, related_name='bookings')
    connector = models.ForeignKey(Connector, on_delete=models.SET_NULL, null=True)
    
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-start_time']
        # Prevent overlapping bookings for the same station and connector
        indexes = [
            models.Index(fields=['station', 'start_time', 'end_time']),
        ]
    
    def __str__(self):
        station_name = self.station.name if self.station_id else "No Station"
        return f"{self.user} - {station_name}"

    
    def clean(self):
        if self.start_time >= self.end_time:
            raise ValidationError('End time must be after start time')
    
        if self.start_time < timezone.now():
            raise ValidationError('Start time cannot be in the past')
    
        # Only check overlap if station and connector exist
        if self.station_id and self.connector_id:
            overlapping = Booking.objects.filter(
                station_id=self.station_id,
                connector_id=self.connector_id,
                status__in=['pending', 'confirmed'],
                start_time__lt=self.end_time,
                end_time__gt=self.start_time
            )
    
            if self.pk:
                overlapping = overlapping.exclude(pk=self.pk)
    
            if overlapping.exists():
                raise ValidationError('This time slot is already booked')

    def save(self, *args, **kwargs):
        if self.station_id and self.start_time and self.end_time:
            duration = self.end_time - self.start_time
            hours = Decimal(duration.total_seconds()) / Decimal('3600')

            self.total_cost = (
                self.station.rate_per_slot * hours
            ).quantize(Decimal('0.01'))

        super().save(*args, **kwargs)
