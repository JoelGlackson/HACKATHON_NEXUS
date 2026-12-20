from django.contrib import admin

from .models import CustomerProfile, SupportTicket


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("customer_code", "company_name", "city", "state", "pin_code", "is_active")
    list_filter = ("state", "is_active")
    search_fields = ("customer_code", "company_name", "user__email", "city")


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ("ticket_number", "subject", "customer", "priority", "status", "created_at")
    list_filter = ("priority", "status")
    search_fields = ("ticket_number", "subject")
