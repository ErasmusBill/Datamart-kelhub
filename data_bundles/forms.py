from django import forms
from .models import DataPackage, DataNetwork


class GuestBuyDataForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'placeholder': 'you@example.com'}))
    phone_number = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={'placeholder': '024XXXXXXX'}),
    )
    package = forms.ModelChoiceField(
        queryset=DataPackage.objects.filter(is_active=True).select_related('network'),
        empty_label='-- Select a package --',
        widget=forms.Select(attrs={'class': 'w-full'}),
    )

    def clean_phone_number(self):
        phone = self.cleaned_data['phone_number']
        phone = phone.replace(' ', '').replace('-', '')
        if not phone.startswith('0') or len(phone) != 10:
            raise forms.ValidationError('Enter a valid 10-digit Ghana phone number (e.g. 0244000000)')
        return phone


class BuyDataForm(forms.Form):
    phone_number = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={'placeholder': '024XXXXXXX', 'class': 'form-control'})
    )
    network = forms.ModelChoiceField(
        queryset=DataNetwork.objects.filter(is_active=True),
        empty_label='-- Select Network --',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_network'})
    )
    package = forms.ModelChoiceField(
        queryset=DataPackage.objects.filter(is_active=True),
        empty_label='-- Select Package --',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_package'})
    )

    def clean_phone_number(self):
        phone = self.cleaned_data['phone_number']
        phone = phone.replace(' ', '').replace('-', '')
        if not phone.startswith('0') or len(phone) != 10:
            raise forms.ValidationError('Enter a valid 10-digit Ghana phone number (e.g. 0244000000)')
        return phone
