from django.db import models
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVectorField
from django.core.cache import cache
from django.utils import timezone
from django.contrib.auth.models import AbstractUser, BaseUserManager
import uuid


class TimestampedModel(models.Model):
    """Abstract base model with timestamp fields."""
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)
    
    class Meta:
        abstract = True


class UserManager(BaseUserManager):
    """Custom user manager for email-based authentication."""
    
    def create_user(self, email, password=None, **extra_fields):
        """Create and save a regular user."""
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        """Create and save a superuser."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom user model with UUID primary key."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    
    # Override username to use email
    username = None
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    
    objects = UserManager()
    
    # Fix field conflicts with related_name
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name='custom_user_set',
        related_query_name='custom_user',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name='custom_user_set',
        related_query_name='custom_user',
    )
    
    class Meta:
        db_table = 'users'
        indexes = [
            models.Index(fields=['email', 'is_active']),
            models.Index(fields=['date_joined']),
        ]
    
    def __str__(self):
        return self.email


class Job(TimestampedModel):
    """Job model with optimized fields and indexing."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    external_id = models.CharField(max_length=255, db_index=True)
    source = models.CharField(max_length=50, db_index=True)
    title = models.CharField(max_length=500, db_index=True)
    company = models.CharField(max_length=255, db_index=True)
    location = models.CharField(max_length=255, db_index=True)
    description = models.TextField()
    salary_min = models.IntegerField(null=True, blank=True, db_index=True)
    salary_max = models.IntegerField(null=True, blank=True, db_index=True)
    salary_currency = models.CharField(max_length=3, default='USD')
    job_type = models.CharField(max_length=50, db_index=True)
    experience_level = models.CharField(max_length=50, db_index=True)
    skills = models.JSONField(default=list)
    url = models.URLField(max_length=1000)
    posted_at = models.DateTimeField(null=True, blank=True, db_index=True)
    scraped_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    # Search vector for full-text search
    search_vector = SearchVectorField(null=True, blank=True)
    
    class Meta:
        db_table = 'jobs'
        indexes = [
            models.Index(fields=['source', 'posted_at']),
            models.Index(fields=['company', 'location']),
            models.Index(fields=['salary_min', 'salary_max']),
            models.Index(fields=['job_type', 'experience_level']),
            models.Index(fields=['external_id', 'source']),
            GinIndex(fields=['search_vector']),
            GinIndex(fields=['skills']),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(salary_min__lte=models.F('salary_max')),
                name='salary_range_check'
            ),
        ]
    
    def __str__(self):
        return f"{self.title} at {self.company}"
    
    def save(self, *args, **kwargs):
        """Override save to update search vector and cache."""
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        # Update search vector
        self.update_search_vector()
        
        # Invalidate cache
        if not is_new:
            cache.delete(f'job:{self.id}')
    
    def update_search_vector(self):
        """Update search vector for full-text search."""
        from django.contrib.postgres.search import SearchVector
        from django.db.models import Value
        
        Job.objects.filter(id=self.id).update(
            search_vector=(
                SearchVector('title', weight='A') +
                SearchVector('company', weight='B') +
                SearchVector('location', weight='C') +
                SearchVector('description', weight='D')
            )
        )


class SavedJob(TimestampedModel):
    """Saved job junction table with user tracking."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, db_index=True)
    job = models.ForeignKey(Job, on_delete=models.CASCADE, db_index=True)
    applied_at = models.DateTimeField(null=True, blank=True, db_index=True)
    notes = models.TextField(blank=True)
    
    class Meta:
        db_table = 'saved_jobs'
        unique_together = ['user', 'job']
        indexes = [
            models.Index(fields=['user', 'applied_at']),
            models.Index(fields=['job', 'user']),
            models.Index(fields=['user', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.user.email} saved {self.job.title}"


class ExportJob(TimestampedModel):
    """Export job tracking for async processing."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, db_index=True)
    status = models.CharField(max_length=50, default='pending', db_index=True)
    filters = models.JSONField(default=dict)
    file_url = models.URLField(max_length=1000, null=True, blank=True)
    error_message = models.TextField(blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'export_jobs'
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['status', 'created_at']),
        ]
    
    def __str__(self):
        return f"Export {self.id} for {self.user.email}"
