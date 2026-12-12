
from django import forms
from .models import Ticket,TicketComment
from accounts.models import User


class TicketForm(forms.ModelForm):

    class Meta:
        model = Ticket

        fields = [
            'summary',
            'description',
            'category',
            'priority',
            'assigned_to'
        ]

        widgets = {
            'summary': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter a short summary of the issue'
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe your issue in detail'
            }),

            'category': forms.Select(attrs={
                'class': 'form-select'
            }),

            'priority': forms.Select(attrs={
                'class': 'form-select'
            }),
        }


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['assigned_to'].queryset = User.objects.filter(
                role='Support_ENGINEER'
            )


class TicketCommentForm(forms.ModelForm):

    class Meta:

        model = TicketComment

        fields = ['message', 'attachment']

        widgets = {

            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter your comment here...'
            }),

            'attachment': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),

        }
