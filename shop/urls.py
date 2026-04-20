from django.urls import path

from . import views


urlpatterns = [
    path('', views.index, name='index'),
    path('item/<int:item_id>/', views.item_page, name='item-page'),
    path('item/<int:item_id>', views.item_page),
    path('buy/<int:item_id>/', views.buy_item, name='buy-item'),
    path('buy/<int:item_id>', views.buy_item),
    path('intent/<int:item_id>/', views.intent_for_item, name='intent-item'),
    path('pay/<int:item_id>/', views.pay_item_page, name='pay-item'),
    path('order/<int:order_id>/', views.order_page, name='order-page'),
    path('buy/order/<int:order_id>/', views.buy_order, name='buy-order'),
    path('success/', views.success, name='success'),
    path('cancel/', views.cancel, name='cancel'),
]
