from decimal import Decimal

from django.db import models


class Item(models.Model):
    CURRENCY_CHOICES = [
        ('usd', 'USD'),
        ('eur', 'EUR'),
    ]

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='usd')

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.name} ({self.price} {self.currency.upper()})'

    def price_in_minor_units(self):
        return int((self.price * 100).to_integral_value())


class Discount(models.Model):
    name = models.CharField(max_length=100)
    stripe_coupon_id = models.CharField(
        max_length=100,
        blank=True,
        help_text='Coupon id from Stripe dashboard (e.g. "SUMMER10").',
    )
    percent_off = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
    )
    amount_off = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
    )

    def __str__(self):
        if self.percent_off:
            return f'{self.name} (-{self.percent_off}%)'
        if self.amount_off:
            return f'{self.name} (-{self.amount_off})'
        return self.name


class Tax(models.Model):
    name = models.CharField(max_length=100)
    stripe_tax_rate_id = models.CharField(
        max_length=100,
        blank=True,
        help_text='Tax rate id from Stripe dashboard (e.g. "txr_...").',
    )
    percentage = models.DecimalField(max_digits=5, decimal_places=2)
    inclusive = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.name} ({self.percentage}%)'


class Order(models.Model):
    items = models.ManyToManyField(Item, through='OrderItem', related_name='orders')
    discount = models.ForeignKey(
        Discount, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders',
    )
    tax = models.ForeignKey(
        Tax, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Order #{self.pk}'

    def currency(self):
        currencies = {oi.item.currency for oi in self.order_items.all()}
        if len(currencies) == 1:
            return next(iter(currencies))
        return None

    def subtotal(self):
        return sum(
            (oi.item.price * oi.quantity for oi in self.order_items.all()),
            Decimal('0'),
        )

    def total(self):
        total = self.subtotal()
        if self.discount:
            if self.discount.percent_off:
                total -= total * self.discount.percent_off / Decimal('100')
            elif self.discount.amount_off:
                total -= self.discount.amount_off
        if self.tax and not self.tax.inclusive:
            total += total * self.tax.percentage / Decimal('100')
        return max(total, Decimal('0')).quantize(Decimal('0.01'))


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='order_items')
    item = models.ForeignKey(Item, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ('order', 'item')

    def __str__(self):
        return f'{self.item.name} x {self.quantity}'
