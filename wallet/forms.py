from django import forms


class DepositForm(forms.Form):
    AMOUNT_CHOICES = [
        (5, 'GH₵5'),
        (10, 'GH₵10'),
        (20, 'GH₵20'),
        (50, 'GH₵50'),
        (100, 'GH₵100'),
        (200, 'GH₵200'),
        (500, 'GH₵500'),
    ]
    amount = forms.DecimalField(
        min_value=1,
        max_value=10000,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'placeholder': 'Enter amount (GH₵)', 'step': '0.01'})
    )
    phone_number = forms.CharField(
        max_length=15,
        help_text='Mobile Money number for payment',
        widget=forms.TextInput(attrs={'placeholder': '024XXXXXXX'})
    )
    payment_method = forms.ChoiceField(
        choices=[('momo', 'Mobile Money'), ('card', 'Debit/Credit Card')],
        widget=forms.RadioSelect
    )
