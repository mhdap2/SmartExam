from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()

class Command(BaseCommand):
    help = 'Set is_staff=False for users with role TEACHER or STUDENT (except superusers).'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true', help='Apply changes')

    def handle(self, *args, **options):
        apply = options.get('apply', False)
        qs = User.objects.filter(role__in=['TEACHER','STUDENT']).exclude(is_superuser=True)
        self.stdout.write(f'Found {qs.count()} users with role TEACHER/STUDENT (excluding superusers).')
        if not apply:
            for u in qs:
                self.stdout.write(f' - would set is_staff=False for user {u.pk} ({u.username!r}), currently is_staff={u.is_staff}')
            self.stdout.write('\nDry-run. Re-run with --apply to change.')
            return
        for u in qs:
            if u.is_staff:
                u.is_staff = False
                u.save(update_fields=['is_staff'])
                self.stdout.write(f'Updated user {u.pk} ({u.username!r}) -> is_staff=False')
            else:
                self.stdout.write(f'User {u.pk} ({u.username!r}) already is_staff=False')
        self.stdout.write('\nDone.')
