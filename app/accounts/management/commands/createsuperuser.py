from django.contrib.auth.management.commands import createsuperuser
from django.core.management import CommandError
from django.utils.translation import gettext_lazy as _

class Command(createsuperuser.Command):
    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument(
            '--full_name',
            dest='full_name',
            default=None,
            help='Specifies the full name for the superuser.',
        )

    def handle(self, *args, **options):
        options.setdefault('full_name', None)
        full_name = options.get('full_name')

        if not full_name:
            full_name = self.get_input_data('full_name', 'Full Name')

        if not full_name:
            raise CommandError(_('You must provide a full name for the superuser.'))

        user_data = {
            'email': options.get('email'),
            'full_name': full_name,
            'password': options.get('password'),
        }

        self.UserModel._default_manager.db_manager(options.get('database')).create_superuser(**user_data)

    def get_input_data(self, field, message, default=None):
        """
        Prompt for input if the field is not provided via command-line arguments.
        """
        raw_value = input(f"{message}: ")
        return raw_value or default