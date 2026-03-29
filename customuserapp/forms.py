from django import forms
from .models import NewUser

class UserForm(forms.ModelForm):
    class Meta:
        model = NewUser
        fields = ['name', 'age', 'email', 'password']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'age': forms.NumberInput(attrs={
                'class': 'form-control'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control'
            }),
            'password': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            
        }

USER_ROLES = [
        ('ADMIN','ADMIN'),
        ('DEALER','DEALER'),
        ('BUYER','BUYER')
    ]
class UserProfileForm(forms.ModelForm):
    
    class Meta:
        model = NewUser
        fields = ['name', 'age', 'email', 'profile_pic','phone_number', 'address','roles']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            
            'age': forms.NumberInput(attrs={
                'class': 'form-control'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control'
            }),
            'password': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'address': forms.Textarea(attrs={
                'rows': 3,
                'class':'form-control'
                }),
            'roles': forms.Select(choices=USER_ROLES,attrs={
                'class': 'form-control'
            })
        }

    