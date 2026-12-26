from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """The same as Django's user for now. Our own class makes later changes possible."""
