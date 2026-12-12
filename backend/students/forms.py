from django import forms

from .models import Student


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            'registration_number',
            'first_name',
            'last_name',
            'email',
            'phone_number',
            'course',
            'year_of_study',
        ]
