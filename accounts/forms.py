from django import forms
from django.forms import ValidationError
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import User

# class Regform(UserCreationForm):
#     class Meta:
#         model=User
#         fields=["username","email"]

class UserForm(UserCreationForm):

    class Meta:
        model = User
        fields = [
            'employee_id',
            'username',
            'first_name',
            'last_name',
            'email',
            'department',
            'role'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # self.fields['role'].choices = [
        #     choice for choice in self.fields['role'].choices
        #     if choice[0] != 'ADMIN'
        # ]



class UserManageForm(forms.ModelForm):

    class Meta:
        model = User

        fields = [
            # 'first_name',
            # 'last_name',
            # 'email',
            # 'employee_id',
            'role',
            'department',
            # 'is_active',
        ]

        widgets = {
        #     'first_name': forms.TextInput(
        #         attrs={'class': 'form-control'}
        #     ),

        #     'last_name': forms.TextInput(
        #         attrs={'class': 'form-control'}
        #     ),

        #     'email': forms.EmailInput(
        #         attrs={'class': 'form-control'}
        #     ),

        #     'employee_id': forms.TextInput(
        #         attrs={'class': 'form-control'}
        #     ),

            'role': forms.Select(
                attrs={'class': 'form-select'}
            ),

            'department': forms.Select(
                attrs={'class': 'form-select'}
            ),

            # 'is_active': forms.CheckboxInput(
            #     attrs={'class': 'form-check-input'}
           
        }