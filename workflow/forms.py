from django import forms
from django.contrib.auth import get_user_model
from .models import Client, Deployment, DeploymentStep, Template

User = get_user_model()


class DeploymentCreateForm(forms.ModelForm):
    class Meta:
        model = Deployment
        fields = ['client', 'template', 'device_name', 'asset_tag', 'serial_number', 'assigned_to']
        widgets = {
            'client': forms.Select(attrs={'class': 'form-control'}),
            'template': forms.Select(attrs={'class': 'form-control'}),
            'device_name': forms.TextInput(attrs={'class': 'form-control'}),
            'asset_tag': forms.TextInput(attrs={'class': 'form-control'}),
            'serial_number': forms.TextInput(attrs={'class': 'form-control'}),
            'assigned_to': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['client'].queryset = Client.objects.filter(is_active=True).order_by('name')
        self.fields['template'].queryset = Template.objects.filter(status='active').select_related('client').order_by('client__name', 'name')
        self.fields['assigned_to'].queryset = User.objects.order_by('first_name', 'last_name', 'username')
        self.fields['assigned_to'].required = False


class DeploymentStepUpdateForm(forms.ModelForm):
    class Meta:
        model = DeploymentStep
        fields = ['is_completed', 'notes', 'evidence_file']
        widgets = {
            'notes': forms.Textarea(attrs={
                'rows': 2,
                'style': 'resize: vertical; max-height: 80px;'
            }),
        }