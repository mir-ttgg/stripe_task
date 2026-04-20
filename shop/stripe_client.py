import stripe
from django.conf import settings


class StripeConfigError(Exception):
    pass


def keys_for(currency):
    currency = (currency or 'usd').lower()
    keys = settings.STRIPE_KEYS.get(currency)
    if not keys or not keys.get('secret'):
        raise StripeConfigError(f'Stripe keys are not configured for currency "{currency}".')
    return keys


def client_for(currency):
    keys = keys_for(currency)
    stripe.api_key = keys['secret']
    return stripe, keys
