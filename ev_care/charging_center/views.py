from django.shortcuts import render,redirect,get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import ListView,CreateView,DeleteView,UpdateView
from charging_center.models import *
from charging_center.forms import *
 # Create your views here.

class ChargingStationView(CreateView):
    model = ChargingStations
    form_class = ChargingRegister
    template_name = "station_creation.html"
    success_url = reverse_lazy('signup')

    def form_valid(self, form):
        form.instance.is_approved = False
        return super().form_valid(form)
    
