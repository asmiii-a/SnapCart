
from django.contrib import admin
from .models import (
    ContactEnquiry,
    Order,
    OrderItem,
    Product,
    Cart,
    CartItem,
    WishlistItem,
    Address
)


# ================= CONTACT ENQUIRY =================

@admin.register(ContactEnquiry)
class ContactEnquiryAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'created_at', 'is_read')
    list_filter = ('is_read', 'created_at')
    search_fields = ('name', 'email', 'subject')
    readonly_fields = ('created_at',)


# ================= ORDER ITEM INLINE =================

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


# ================= ORDER ADMIN =================

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'full_name',
        'total_amount',
        'payment_method',
        'payment_status',
        'status',
        'created_at'
    )

    list_filter = (
        'status',
        'payment_method',
        'payment_status',
        'created_at'
    )

    search_fields = (
        'id',
        'user__username',
        'full_name',
        'phone'
    )

    inlines = [OrderItemInline]
    readonly_fields = ('created_at',)


# ================= OTHER MODELS =================

admin.site.register(Product)
admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(WishlistItem)
admin.site.register(Address)
