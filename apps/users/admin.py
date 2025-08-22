from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django import forms
from .models import User, Broker


class CustomUserCreationForm(UserCreationForm):
    """
    Custom user creation form for admin.
    """
    class Meta:
        model = User
        fields = ('email', 'name', 'phone', 'role')


class CustomUserChangeForm(UserChangeForm):
    """
    Custom user change form for admin.
    """
    class Meta:
        model = User
        fields = ('email', 'name', 'phone', 'role', 'is_active', 'is_staff', 'is_superuser')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Custom User admin interface.
    """
    form = CustomUserChangeForm
    add_form = CustomUserCreationForm
    
    # Display configuration
    list_display = ('user_id', 'name', 'email', 'role', 'is_active', 'created_at')
    list_filter = ('role', 'is_active', 'is_staff', 'created_at')
    search_fields = ('name', 'email', 'phone')
    ordering = ('-created_at',)
    
    # Detail view configuration
    fieldsets = (
        (None, {
            'fields': ('email', 'password')
        }),
        ('Personal Info', {
            'fields': ('name', 'phone')
        }),
        ('Permissions', {
            'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        ('Important dates', {
            'fields': ('last_login', 'created_at', 'updated_at'),
        }),
    )
    
    # Add user form configuration
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'name', 'phone', 'role', 'password1', 'password2'),
        }),
    )
    
    readonly_fields = ('user_id', 'created_at', 'updated_at', 'last_login')
    
    # Custom actions
    actions = ['activate_users', 'deactivate_users']
    
    def activate_users(self, request, queryset):
        """
        Admin action to activate selected users.
        """
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} users have been activated.')
    activate_users.short_description = "Activate selected users"
    
    def deactivate_users(self, request, queryset):
        """
        Admin action to deactivate selected users.
        """
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} users have been deactivated.')
    deactivate_users.short_description = "Deactivate selected users"


@admin.register(Broker)
class BrokerAdmin(admin.ModelAdmin):
    """
    Broker admin interface.
    """
    list_display = ('broker_id', 'name', 'user', 'cd1_percentage', 'created_at')
    list_filter = ('cd1_percentage', 'created_at')
    search_fields = ('name', 'user__email', 'user__name')
    ordering = ('name',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('broker_id', 'user', 'name')
        }),
        ('Broker Details', {
            'fields': ('cd1_percentage',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('broker_id', 'created_at', 'updated_at')
    
    def get_queryset(self, request):
        """
        Filter to show only brokers (users with BROKER role).
        """
        return super().get_queryset(request).filter(user__role='BROKER') 