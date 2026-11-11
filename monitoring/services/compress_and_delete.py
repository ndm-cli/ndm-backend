from django.db import transaction

from .compress import compress_a_day_of_monitor_checks
from .delete import delete_a_day_of_monitor_checks


def compress_and_delete_day(monitor, date):
    with transaction.atomic():
        compress_a_day_of_monitor_checks(monitor, date)
        delete_a_day_of_monitor_checks(monitor, date)
