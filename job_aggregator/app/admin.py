from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from job_aggregator.app.models import User, Job, SavedJob, ExportJob


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Admin configuration for User model."""
    list_display = ['email', 'first_name', 'last_name', 'is_active', 'date_joined']
    list_filter = ['is_active', 'is_staff', 'date_joined']
    search_fields = ['email', 'first_name', 'last_name']
    ordering = ['-date_joined']
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2'),
        }),
    )


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    """Admin configuration for Job model."""
    list_display = ['title', 'company', 'location', 'job_type', 'source', 'posted_at', 'created_at']
    list_filter = ['source', 'job_type', 'experience_level', 'posted_at', 'created_at']
    search_fields = ['title', 'company', 'location', 'description']
    readonly_fields = ['id', 'created_at', 'updated_at', 'scraped_at']
    ordering = ['-posted_at', '-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'external_id', 'source', 'title', 'company', 'location')
        }),
        ('Job Details', {
            'fields': ('description', 'job_type', 'experience_level', 'skills')
        }),
        ('Salary Information', {
            'fields': ('salary_min', 'salary_max', 'salary_currency')
        }),
        ('Additional Information', {
            'fields': ('url', 'posted_at')
        }),
        ('System Information', {
            'fields': ('created_at', 'updated_at', 'scraped_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related()


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    """Admin configuration for SavedJob model."""
    list_display = ['user_email', 'job_title', 'company', 'saved_at', 'applied_at', 'has_notes']
    list_filter = ['applied_at', 'created_at', 'job__job_type', 'job__source']
    search_fields = ['user__email', 'job__title', 'job__company', 'notes']
    readonly_fields = ['id', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('User Information', {
            'fields': ('id', 'user')
        }),
        ('Job Information', {
            'fields': ('job',)
        }),
        ('Application Details', {
            'fields': ('applied_at', 'notes')
        }),
        ('System Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        """Display user email."""
        return obj.user.email
    user_email.short_description = 'User Email'
    user_email.admin_order_field = 'user__email'
    
    def job_title(self, obj):
        """Display job title."""
        return obj.job.title
    job_title.short_description = 'Job Title'
    job_title.admin_order_field = 'job__title'
    
    def company(self, obj):
        """Display company name."""
        return obj.job.company
    company.short_description = 'Company'
    company.admin_order_field = 'job__company'
    
    def saved_at(self, obj):
        """Display saved date."""
        return obj.created_at
    saved_at.short_description = 'Saved At'
    saved_at.admin_order_field = 'created_at'
    
    def has_notes(self, obj):
        """Display if job has notes."""
        return bool(obj.notes)
    has_notes.boolean = True
    has_notes.short_description = 'Has Notes'
    
    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related('user', 'job')


@admin.register(ExportJob)
class ExportJobAdmin(admin.ModelAdmin):
    """Admin configuration for ExportJob model."""
    list_display = ['id', 'user_email', 'status', 'created_at', 'completed_at', 'file_url_display']
    list_filter = ['status', 'created_at', 'completed_at']
    search_fields = ['user__email']
    readonly_fields = ['id', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'user', 'status')
        }),
        ('Export Configuration', {
            'fields': ('filters',)
        }),
        ('Results', {
            'fields': ('file_url', 'error_message', 'completed_at')
        }),
        ('System Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        """Display user email."""
        return obj.user.email
    user_email.short_description = 'User Email'
    user_email.admin_order_field = 'user__email'
    
    def file_url_display(self, obj):
        """Display file URL as clickable link."""
        if obj.file_url:
            return format_html('<a href="{}" target="_blank">Download</a>', obj.file_url)
        return '-'
    file_url_display.short_description = 'File URL'
    
    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related('user')
