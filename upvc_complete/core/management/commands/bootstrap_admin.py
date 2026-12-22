import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import (
    CommonPasswordValidator,
    MinimumLengthValidator,
    NumericPasswordValidator,
    UserAttributeSimilarityValidator,
    validate_password,
)
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction


class Command(BaseCommand):
    help = 'Create the first superuser using temporary environment variables.'

    def handle(self, *args, **options):
        User = get_user_model()
        if User.objects.filter(is_superuser=True).exists():
            self.stdout.write('A superuser already exists; no account was changed.')
            return

        username = os.environ.get('BOOTSTRAP_ADMIN_USERNAME', 'admin').strip()
        password = os.environ.get('BOOTSTRAP_ADMIN_PASSWORD', '')
        if not username or not password:
            raise CommandError('Set BOOTSTRAP_ADMIN_USERNAME and BOOTSTRAP_ADMIN_PASSWORD.')

        user = User(username=username)
        try:
            user.full_clean(exclude=['password'])
            validate_password(password, user, password_validators=[
                UserAttributeSimilarityValidator(),
                MinimumLengthValidator(min_length=12),
                CommonPasswordValidator(),
                NumericPasswordValidator(),
            ])
        except ValidationError as exc:
            raise CommandError('Invalid username or password: ' + '; '.join(exc.messages)) from exc

        try:
            with transaction.atomic():
                if User.objects.filter(is_superuser=True).exists():
                    self.stdout.write('A superuser already exists; no account was changed.')
                    return
                User.objects.create_superuser(username=username, password=password)
        except IntegrityError as exc:
            raise CommandError('The username is already in use; no account was changed.') from exc

        self.stdout.write(self.style.SUCCESS('Initial superuser created. Remove the bootstrap settings.'))