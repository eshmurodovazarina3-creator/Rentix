# utils.py or signals.py
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.utils import timezone

def send_notification(user, manager, title, message):
    from .models import Notification
    notif = Notification.objects.create(
        user=user,
        manager=manager,
        title=title,
        message=message,
        created_at=timezone.now()
    )

    # Real-time send through Channels
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f'notify_{user.id}',
        {
            'type': 'notify',
            'title': title,
            'message': message,
            'manager_name': manager.user.full_name,
            'created_at': str(notif.created_at),
        }
    )
    return notif
