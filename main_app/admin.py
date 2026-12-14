from django.contrib import admin
from .models import Profile
from .models import LearningLevel

# Register your models here.

admin.site.register(Profile)

# -------------------------------------------------

@admin.register(LearningLevel)
class LearningLevelAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'sequence',
        'is_active',
        'created_at',
    )

    list_filter = ('is_active',)

    search_fields = ('name', 'description')

    ordering = ('sequence',)