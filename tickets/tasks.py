from celery import shared_task

from django.utils import timezone

from .models import TicketSLA

@shared_task
def check_sla_breaches():

    current_time = timezone.now()

    sla_records = TicketSLA.objects.all()

    for sla in sla_records:

        # Check response SLA

        if (
            sla.acknowledged_at is None
            and current_time > sla.response_deadline
            and not sla.response_breached
        ):
            sla.response_breached = True

        # Check resolution SLA

        if (
            sla.resolved_at is None
            and current_time > sla.resolution_deadline
            and not sla.resolution_breached
        ):
            sla.resolution_breached = True

        sla.save()


        if (
            (sla.response_breached or sla.resolution_breached)
            and not sla.escalated
        ):

            sla.escalated = True

            sla.escalated_at = current_time

        sla.save()