from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

User = get_user_model()


def _style(form):
    for f in form.fields.values():
        f.widget.attrs["class"] = "form-control"


class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("username", "first_name", "email")

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fields["email"].required = True
        _style(self)


class LoginForm(AuthenticationForm):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        _style(self)


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        _style(self)
