from django.contrib import admin

from .models import ActivityAttempt, Domain, WritingPrompt


@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(WritingPrompt)
class WritingPromptAdmin(admin.ModelAdmin):
    list_display = ("question", "domain", "difficulty", "is_active")
    list_filter = ("domain", "difficulty", "is_active")
    search_fields = ("question",)


@admin.register(ActivityAttempt)
class ActivityAttemptAdmin(admin.ModelAdmin):
    list_display = ("user", "activity_type", "overall", "word_count", "created_at")
    list_filter = ("activity_type",)
    readonly_fields = ("created_at",)
