from django.db import models
from user_app.models import*
from django.conf import settings

# Create your models here.
class ServiceCentre(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="service_centre"
    )
    address = models.CharField(max_length=255)

    longitude = models.DecimalField(
        max_digits=20, decimal_places=10, null=True, blank=True
    )
    latitude = models.DecimalField(
        max_digits=20, decimal_places=10, null=True, blank=True
    )

    image = models.ImageField(
        upload_to='service_center_photos/', null=True, blank=True
    )

    working_hours = models.CharField(max_length=55, default="")

    def __str__(self):
        return self.user.username


class Products(models.Model):
    service_centre = models.ForeignKey(ServiceCentre,on_delete=models.CASCADE,null=True,blank=True)
    name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(decimal_places=2,max_digits=10,null=True,blank=True)
    quantity = models.IntegerField()
    image = models.FileField(upload_to="product_images",null=True,blank=True)
