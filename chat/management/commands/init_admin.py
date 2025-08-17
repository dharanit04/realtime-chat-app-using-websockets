# Create this file: your_app/management/commands/init_admin.py

import os
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.core.management import call_command

class Command(BaseCommand):
    help = 'Initialize the single admin system'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            default='admin',
            help='Admin username (default: admin)',
        )
        parser.add_argument(
            '--email',
            type=str,
            default='admin@chatapp.com',
            help='Admin email (default: admin@chatapp.com)',
        )
        parser.add_argument(
            '--password',
            type=str,
            default='admin123',
            help='Admin password (default: admin123)',
        )

    def handle(self, *args, **options):
        username = options['username']
        email = options['email']
        password = options['password']

        self.stdout.write(self.style.SUCCESS('Initializing Single Admin System...'))

        # Remove admin privileges from all existing users
        removed_count = User.objects.filter(is_staff=True).exclude(username=username).update(
            is_staff=False, 
            is_superuser=False
        )
        
        if removed_count > 0:
            self.stdout.write(
                self.style.WARNING(f'Removed admin privileges from {removed_count} users')
            )

        # Create or update the single admin user
        admin_user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'email': email,
                'is_staff': True,
                'is_superuser': True,
            }
        )

        if created:
            admin_user.set_password(password)
            admin_user.save()
            self.stdout.write(
                self.style.SUCCESS(f'✓ Admin user "{username}" created successfully')
            )
            self.stdout.write(
                self.style.SUCCESS(f'  Email: {email}')
            )
            self.stdout.write(
                self.style.SUCCESS(f'  Password: {password}')
            )
        else:
            # Update existing admin user
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.email = email
            admin_user.save()
            self.stdout.write(
                self.style.SUCCESS(f'✓ Admin user "{username}" updated successfully')
            )

        # Count total users
        total_users = User.objects.count()
        regular_users = User.objects.filter(is_staff=False).count()
        
        self.stdout.write(self.style.SUCCESS('\n' + '='*50))
        self.stdout.write(self.style.SUCCESS('SINGLE ADMIN SYSTEM INITIALIZED'))
        self.stdout.write(self.style.SUCCESS('='*50))
        self.stdout.write(f'Admin User: {username}')
        self.stdout.write(f'Total Users: {total_users}')
        self.stdout.write(f'Regular Users: {regular_users}')
        self.stdout.write(f'Admin Users: 1')
        self.stdout.write(self.style.SUCCESS('='*50))
        
        self.stdout.write(self.style.WARNING('\nIMPORTANT NOTES:'))
        self.stdout.write('• Only ONE admin user is allowed in the system')
        self.stdout.write('• All other users are regular users (cannot be admin)')
        self.stdout.write('• Admin can view dashboard with user activity')
        self.stdout.write('• Admin cannot chat with regular users')
        self.stdout.write('• Regular users cannot see or interact with admin')
        
        if created:
            self.stdout.write(self.style.ERROR(f'\n⚠️  CHANGE DEFAULT PASSWORD: {password}'))
            self.stdout.write(self.style.ERROR('   Use Django admin or profile settings to change it'))