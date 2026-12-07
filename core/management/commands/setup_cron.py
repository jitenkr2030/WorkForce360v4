"""
Celery Beat schedule for periodic tasks.

Run: celery -A workforce360 beat -l info

Or use `python manage.py setup_cron` to register schedules via django-celery-beat.
"""
import datetime as dt
from django.core.management.base import BaseCommand
from django.utils import timezone
from django_celery_beat.models import PeriodicTask, CrontabSchedule


class Command(BaseCommand):
    help = "Register periodic Celery tasks (license expiry, document expiry, payroll reminders)"

    def handle(self, *args, **options):
        # Daily 9 AM UTC — daily reminders
        daily, _ = CrontabSchedule.objects.get_or_create(
            minute=0, hour=9, day_of_week="*", day_of_month="*", month_of_year="*",
        )
        PeriodicTask.objects.update_or_create(
            name="daily-reminders",
            defaults={
                "crontab": daily,
                "task": "core.tasks.send_daily_reminders",
                "enabled": True,
            },
        )

        # 25th of each month at 10 AM — payroll reminder
        monthly_25, _ = CrontabSchedule.objects.get_or_create(
            minute=0, hour=10, day_of_week="*", day_of_month="25", month_of_year="*",
        )
        PeriodicTask.objects.update_or_create(
            name="monthly-payroll-reminder",
            defaults={
                "crontab": monthly_25,
                "task": "core.tasks.send_monthly_payroll_reminder",
                "enabled": True,
            },
        )

        # 1st of each month at 1 AM — auto-close attendance
        monthly_1, _ = CrontabSchedule.objects.get_or_create(
            minute=0, hour=1, day_of_week="*", day_of_month="1", month_of_year="*",
        )
        PeriodicTask.objects.update_or_create(
            name="monthly-attendance-close",
            defaults={
                "crontab": monthly_1,
                "task": "core.tasks.generate_monthly_attendance",
                "enabled": True,
            },
        )

        # Weekly Sunday 11 PM — license expiry scan
        weekly, _ = CrontabSchedule.objects.get_or_create(
            minute=0, hour=23, day_of_week="sun", day_of_month="*", month_of_year="*",
        )
        PeriodicTask.objects.update_or_create(
            name="weekly-license-expiry-scan",
            defaults={
                "crontab": weekly,
                "task": "core.tasks.scan_license_expiry",
                "enabled": True,
            },
        )

        self.stdout.write(self.style.SUCCESS(
            "Registered 4 periodic tasks: daily-reminders (9am daily), "
            "monthly-payroll-reminder (25th 10am), "
            "monthly-attendance-close (1st 1am), "
            "weekly-license-expiry-scan (Sun 11pm)"
        ))
