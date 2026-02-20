from datetime import timedelta
from django import forms 
from user_app.models import *
from django.utils import timezone

class UserRegistrationform(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['username','email','phone','password']


class VechicleRegistrationForm(forms.ModelForm):
    
    class Meta:

        model = Vehicle

        fields = ['brand','model','connector_type','vin','registration_num']

class EVservicerq(forms.ModelForm):
    class Meta:
        model = EVService
        fields = ['category','description']
        widgets = {
            'description': forms.Textarea(attrs={'class':'form-control', 'rows':3, 'placeholder':'Enter description'}),
            'category': forms.Select(attrs={'class':'form-select'}),
         }
        
class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['connector', 'start_time', 'end_time']
        widgets = {
            'start_time': forms.DateTimeInput(
                attrs={
                    'type': 'datetime-local',
                    'class': 'form-control',
                }
            ),
            'end_time': forms.DateTimeInput(
                attrs={
                    'type': 'datetime-local',
                    'class': 'form-control',
                }
            ),
            'connector': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        self.station = kwargs.pop('station', None)
        super().__init__(*args, **kwargs)
        
        if self.station:
            self.fields['connector'].queryset = self.station.connectors.all()
            self.fields['connector'].empty_label = "Select a connector type"
    
    def clean_start_time(self):
        start_time = self.cleaned_data.get('start_time')
        if start_time and start_time < timezone.now():
            raise forms.ValidationError('Start time cannot be in the past')
        return start_time
    
    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        connector = cleaned_data.get('connector')
        
        if start_time and end_time:
            # Check if end time is after start time
            if start_time >= end_time:
                raise forms.ValidationError('End time must be after start time')
            
            # Check minimum duration (30 minutes)
            min_duration = timedelta(minutes=30)
            if end_time - start_time < min_duration:
                raise forms.ValidationError('Booking duration must be at least 30 minutes')
            
            # Check maximum duration (24 hours)
            max_duration = timedelta(hours=24)
            if end_time - start_time > max_duration:
                raise forms.ValidationError('Booking duration cannot exceed 24 hours')
            
            # Check for overlapping bookings
            if connector and self.station:
                overlapping = Booking.objects.filter(
                    station=self.station,
                    connector=connector,
                    status__in=['pending', 'confirmed'],
                    start_time__lt=end_time,
                    end_time__gt=start_time
                )
                
                if overlapping.exists():
                    raise forms.ValidationError('This time slot is already booked for the selected connector')
        
        return cleaned_data