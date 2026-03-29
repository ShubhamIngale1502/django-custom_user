from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator



class NewUser(AbstractUser):

    USER_ROLES = [
        ('ADMIN','ADMIN'),
        ('DEALER','DEALER'),
        ('BUYER','BUYER')
    ]

    name = models.CharField(max_length=45)
    age = models.PositiveIntegerField()
    email = models.EmailField(unique=True)
    profile_pic = models.ImageField(upload_to='profile_pic',null= True, blank=True)
    phone_number = models.CharField(
        max_length=10,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[6-9]\d{9}$',
                message="Phone number must be a valid 10-digit Indian number starting with 6, 7, 8, or 9.",
                code='invalid_phonenumber'
            )
        ],
        null=True,
        blank=True
    )
    address = models.TextField(null=True, blank=True)
    roles = models.CharField(choices=USER_ROLES, max_length=40,null=True, blank= True)


    USERNAME_FIELD = 'email' 
    REQUIRED_FIELDS = ['username', 'name', 'age',]  

    def __str__(self) -> str:
        return f'{self.name}, {self.age}, {self.email},'

