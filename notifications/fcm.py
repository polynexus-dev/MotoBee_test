"""notifications/fcm.py
Firebase Cloud Messaging helpers — Django port of the Node.js notification server.

Mirrors:
  Node: src/config/firebase.js      → _get_messaging()
  Node: src/services/notificationService.js → send_to_device / send_to_multiple / send_to_topic
"""
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

_app = None


def _get_messaging():
    """Lazy-initialise Firebase Admin SDK and return the Messaging instance."""
    global _app
    import firebase_admin
    from firebase_admin import credentials, messaging

    if not firebase_admin._apps:
        cred_path = getattr(settings, 'FIREBASE_CREDENTIALS', None)
        if cred_path:
            cred = credentials.Certificate(cred_path)
        else:
            # Fallback: build credential from individual settings
            cred = credentials.Certificate({
                "type":                        settings.FIREBASE_TYPE,
                "project_id":                  settings.FIREBASE_PROJECT_ID,
                "private_key_id":              settings.FIREBASE_PRIVATE_KEY_ID,
                "private_key":                 settings.FIREBASE_PRIVATE_KEY,
                "client_email":                settings.FIREBASE_CLIENT_EMAIL,
                "client_id":                   settings.FIREBASE_CLIENT_ID,
                "auth_uri":                    settings.FIREBASE_AUTH_URI,
                "token_uri":                   settings.FIREBASE_TOKEN_URI,
                "auth_provider_x509_cert_url": settings.FIREBASE_AUTH_PROVIDER_CERT_URL,
                "client_x509_cert_url":        settings.FIREBASE_CLIENT_CERT_URL,
            })
        _app = firebase_admin.initialize_app(cred)

    from firebase_admin import messaging
    return messaging


def send_to_device(fcm_token: str, title: str, body: str, data: dict = None):
    """
    Send a notification to a single device.
    Mirrors Node: sendToDevice(fcmToken, title, body, data)
    Returns the message ID string.
    """
    from firebase_admin import messaging
    msg = messaging.Message(
        token=fcm_token,
        notification=messaging.Notification(title=title, body=body),
        data={str(k): str(v) for k, v in (data or {}).items()},
        android=messaging.AndroidConfig(
            priority='high',
            notification=messaging.AndroidNotification(
                sound='default',
                channel_id='default',
            ),
        ),
    )
    _get_messaging()   # ensure initialised
    response = messaging.send(msg)
    logger.info("FCM sent to device: %s", response)
    return response


def send_to_multiple_devices(fcm_tokens: list, title: str, body: str, data: dict = None):
    """
    Send a notification to multiple devices at once.
    Mirrors Node: sendToMultipleDevices(fcmTokens, title, body, data)
    Returns { success_count, failure_count, responses }.
    """
    from firebase_admin import messaging
    msg = messaging.MulticastMessage(
        tokens=fcm_tokens,
        notification=messaging.Notification(title=title, body=body),
        data={str(k): str(v) for k, v in (data or {}).items()},
        android=messaging.AndroidConfig(
            priority='high',
            notification=messaging.AndroidNotification(
                sound='default',
                channel_id='default',
            ),
        ),
    )
    _get_messaging()
    response = messaging.send_each_for_multicast(msg)
    logger.info("FCM multicast: success=%s failure=%s", response.success_count, response.failure_count)
    return {
        'success_count': response.success_count,
        'failure_count': response.failure_count,
        'responses': [
            {'message_id': r.message_id, 'error': str(r.exception) if r.exception else None}
            for r in response.responses
        ],
    }


def send_to_topic(topic: str, title: str, body: str, data: dict = None):
    """
    Broadcast a notification to all devices subscribed to a topic.
    Mirrors Node: sendToTopic(topic, title, body, data)
    Returns the message ID string.
    """
    from firebase_admin import messaging
    msg = messaging.Message(
        topic=topic,
        notification=messaging.Notification(title=title, body=body),
        data={str(k): str(v) for k, v in (data or {}).items()},
        android=messaging.AndroidConfig(priority='high'),
    )
    _get_messaging()
    response = messaging.send(msg)
    logger.info("FCM sent to topic '%s': %s", topic, response)
    return response
