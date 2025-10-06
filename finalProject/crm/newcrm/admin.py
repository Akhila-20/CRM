from django.contrib import admin
from .models import *
# Register your models here.
admin.site.register(customer_reg)
admin.site.register(coordinator_reg)
admin.site.register(UserLogin)
admin.site.register(serviceRegistration)
admin.site.register(ProductCategory)
admin.site.register(Product)
admin.site.register(SpareList)
admin.site.register(onlineRegistration)
admin.site.register(saleOrder)
admin.site.register(SaleOrderItem)
admin.site.register(PasswordResets)
admin.site.register(CourierService)