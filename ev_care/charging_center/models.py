from django.db import models

# Create your models here.

class Connector(models.Model):
    CONNECTOR_CHOICES = [
        ('type1', 'Type 1'),
        ('type2', 'Type 2'),
        ('ccs2', 'CCS2'),
        ('gbt', 'GB/T'),
        ('chademo', 'CHAdeMO'),
    ]

    name = models.CharField(max_length=20, choices=CONNECTOR_CHOICES, unique=True)

    def __str__(self):
        return self.get_name_display()
    

class ChargingStations(models.Model):
    name = models.CharField(max_length=200)
    image = models.ImageField(upload_to='ev_station/')
    address = models.TextField()
    location = models.URLField()
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    working_hours = models.CharField(max_length=50)
    connectors = models.ManyToManyField(Connector)
    rate_per_slot = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    capacity = models.IntegerField(default=1)
    is_approved = models.BooleanField(default=False)

    def __str__(self):
        return self.name
    
    




