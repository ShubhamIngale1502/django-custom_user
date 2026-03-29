from django.contrib import admin
from .models import Product, OrderInfo, OrderItemInfo,Transaction


admin.site.register(Product)

admin.site.register(Transaction)
admin.site.register(OrderInfo)
admin.site.register(OrderItemInfo)