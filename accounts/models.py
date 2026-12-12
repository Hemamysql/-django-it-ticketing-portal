from django.db import models
from django.contrib.auth.models import AbstractUser


class Department(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class User(AbstractUser):

    ROLE_CHOICES = [
        ('EMPLOYEE', 'Employee'),
        ('Support_ENGINEER', 'IT Support Engineer'),
        ('MANAGER', 'IT Manager'),
        ('ADMIN', 'Administrator'),
    ]

    role = models.CharField(max_length=20,choices=ROLE_CHOICES,default='EMPLOYEE')
    employee_id = models.CharField(max_length=30,unique=True)


    department = models.ForeignKey( Department,on_delete=models.SET_NULL,null=True,blank=True)
    

