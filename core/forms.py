from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from .models import Connection, CONNECTOR_CHOICES

User = get_user_model()

class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")

class ConnectionForm(forms.ModelForm):
    # Generic fields common across many connectors
    host = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    port = forms.IntegerField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    database = forms.CharField(required=False, label="Database / Bucket / Dataset", widget=forms.TextInput(attrs={'class': 'form-control'}))
    username = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    password = forms.CharField(required=False, widget=forms.PasswordInput(attrs={'class': 'form-control', 'render_value': True}))
    url = forms.CharField(required=False, help_text="For APIs or cloud endpoints", widget=forms.TextInput(attrs={'class': 'form-control'}))

    class Meta:
        model = Connection
        fields = ["name", "connector_type"]

    def clean(self):
        cleaned_data = super().clean()
        connector_type = cleaned_data.get("connector_type")
        params = {
            "host": cleaned_data.get("host"),
            "port": cleaned_data.get("port"),
            "database": cleaned_data.get("database"),
            "username": cleaned_data.get("username"),
            "password": cleaned_data.get("password"),
            "url": cleaned_data.get("url"),
        }
        # Remove empty keys
        params = {k: v for k, v in params.items() if v not in (None, "", [])}

        # Connector-specific validation
        required_fields = {
            'MySQL': ['host', 'port', 'database', 'username', 'password'],
            'Postgres': ['host', 'port', 'database', 'username', 'password'],
            'MongoDB': ['host', 'port', 'database', 'username', 'password'],
            'Oracle': ['host', 'port', 'database', 'username', 'password'],
            'CSV': ['url'],
            'JSON': ['url'],
            'Google Sheets': ['url'],
            'Amazon S3': ['url', 'username', 'password'],
            'BigQuery': ['host', 'database', 'username', 'password'],
            'Redshift': ['host', 'port', 'database', 'username', 'password'],
            'Snowflake': ['host', 'database', 'username', 'password'],
            'AWS Datalake': ['url', 'username', 'password'],
            'Hubspot': ['url', 'username', 'password'],
            'DynamoDB': ['url', 'username', 'password'],
            'Microsoft Dataverse': ['url', 'username', 'password'],
            'Looker': ['url', 'username', 'password']
        }

        if connector_type and connector_type in required_fields:
            missing = [field for field in required_fields[connector_type] if not cleaned_data.get(field)]
            if missing:
                raise forms.ValidationError(f"Required fields are missing: {', '.join(missing)}")

        cleaned_data['params'] = params
        return cleaned_data