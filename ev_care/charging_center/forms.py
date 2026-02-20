from django import forms
from charging_center.models import *

class ChargingRegister(forms.ModelForm):
    class Meta:
        model = ChargingStations
        exclude = ['is_approved']
        widgets = {
            'connectors': forms.CheckboxSelectMultiple
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})