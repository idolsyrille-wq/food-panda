from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin
from .models import *
class Lines(admin.TabularInline):
    model = OrderItem; extra = 0
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'total', 'status', 'created']
    list_editable = ['status']
    inlines = [Lines]
admin.site.register([Category, Restaurant, MenuItem])
admin.site.register([Voucher, Review, Address, Favorite, Profile])
admin.site.site_header = '🐼 Food Panda Admin'
admin.site.site_title = 'Food Panda Admin'
admin.site.index_title = 'Manage your food business'

admin.site.unregister(User)
@admin.register(User)
class SafeUserAdmin(UserAdmin):
    def has_delete_permission(self, request, obj=None): return False
