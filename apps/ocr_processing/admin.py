from django.contrib import admin
from .models import OCRSession, OCRProcessingLog, DocumentType, ProcessingStatus


@admin.register(OCRSession)
class OCRSessionAdmin(admin.ModelAdmin):
    """Admin interface for OCR sessions"""
    list_display = [
        'session_id', 'vehicle_number', 'uploaded_by', 'status', 
        'is_validated', 'weight_bridge_entry_created', 'created_at'
    ]
    list_filter = [
        'status', 'is_validated', 'weight_bridge_entry_created', 
        'created_at', 'validated_at'
    ]
    search_fields = ['session_id', 'vehicle_number', 'uploaded_by__name']
    readonly_fields = [
        'session_id', 'created_at', 'updated_at', 'validated_at',
        'weight_bridge_entry_id'
    ]
    fieldsets = (
        ('Session Information', {
            'fields': ('session_id', 'vehicle_number', 'uploaded_by', 'status')
        }),
        ('Document Tracking', {
            'fields': ('documents_uploaded', 'documents_processed')
        }),
        ('Validation', {
            'fields': ('is_validated', 'validated_by', 'validated_at')
        }),
        ('Weight Bridge Integration', {
            'fields': ('weight_bridge_entry_created', 'weight_bridge_entry_id')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    actions = ['mark_as_validated', 'mark_as_completed', 'cleanup_old_sessions']
    
    def get_queryset(self, request):
        """Filter sessions by user if not superuser"""
        qs = super().get_queryset(request)
        if not request.user.is_superuser:
            qs = qs.filter(uploaded_by=request.user)
        return qs
    
    def mark_as_validated(self, request, queryset):
        """Mark selected sessions as validated"""
        updated = queryset.update(
            is_validated=True,
            status=ProcessingStatus.VALIDATED
        )
        self.message_user(
            request, 
            f'Successfully marked {updated} session(s) as validated.'
        )
    mark_as_validated.short_description = "Mark selected sessions as validated"
    
    def mark_as_completed(self, request, queryset):
        """Mark selected sessions as completed"""
        updated = queryset.update(status=ProcessingStatus.COMPLETED)
        self.message_user(
            request, 
            f'Successfully marked {updated} session(s) as completed.'
        )
    mark_as_completed.short_description = "Mark selected sessions as completed"
    
    def cleanup_old_sessions(self, request, queryset):
        """Clean up old sessions (placeholder for Redis cleanup)"""
        # This would need to be implemented with Redis cleanup logic
        self.message_user(
            request, 
            'Cleanup action would remove old session data from Redis cache.'
        )
    cleanup_old_sessions.short_description = "Clean up old sessions from cache"


@admin.register(OCRProcessingLog)
class OCRProcessingLogAdmin(admin.ModelAdmin):
    """Admin interface for OCR processing logs"""
    list_display = [
        'log_id', 'session_id', 'activity_type', 'document_type', 
        'status', 'success', 'created_at'
    ]
    list_filter = [
        'activity_type', 'document_type', 'status', 'success', 'created_at'
    ]
    search_fields = ['log_id', 'session_id', 'activity_type', 'error_message']
    readonly_fields = [
        'log_id', 'session_id', 'activity_type', 'document_type', 
        'status', 'success', 'error_message', 'processing_time_ms',
        'confidence_score', 'created_at'
    ]
    fieldsets = (
        ('Log Information', {
            'fields': ('log_id', 'session_id', 'activity_type', 'document_type')
        }),
        ('Status and Results', {
            'fields': ('status', 'success', 'error_message')
        }),
        ('Processing Details', {
            'fields': ('processing_time_ms', 'confidence_score')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        })
    )
    
    def has_add_permission(self, request):
        """Prevent manual log creation"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Prevent log modification"""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Allow log deletion for cleanup"""
        return request.user.is_superuser


# Register document type and processing status as readonly admin
class DocumentTypeAdmin(admin.ModelAdmin):
    """Admin interface for document types (readonly)"""
    list_display = ['value', 'label']
    readonly_fields = ['value', 'label']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False


class ProcessingStatusAdmin(admin.ModelAdmin):
    """Admin interface for processing statuses (readonly)"""
    list_display = ['value', 'label']
    readonly_fields = ['value', 'label']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False 