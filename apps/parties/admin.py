from django.contrib import admin
from .models import Party


@admin.register(Party)
class PartyAdmin(admin.ModelAdmin):
    list_display = ['particulars', 'state', 'country', 'registration_type', 'gstin_uin', 'pan_it_no', 'created_at']
    list_filter = ['registration_type', 'state', 'country', 'created_at', 'updated_at']
    search_fields = ['particulars', 'gstin_uin', 'pan_it_no', 'address', 'state']
    readonly_fields = ['party_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('party_id', 'particulars')
        }),
        ('Address Information', {
            'fields': ('address', 'state', 'country')
        }),
        ('Registration Information', {
            'fields': ('registration_type', 'gstin_uin', 'pan_it_no')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

