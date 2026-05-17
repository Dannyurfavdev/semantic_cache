from django.contrib import admin
from .models import CacheEntry


@admin.register(CacheEntry)
class CacheEntryAdmin(admin.ModelAdmin):
    list_display = ["short_prompt", "hit_count", "last_hit_at", "created_at"]
    readonly_fields = ["vector", "created_at", "last_hit_at", "hit_count"]
    search_fields = ["prompt", "response"]

    def short_prompt(self, obj):
        return obj.prompt[:80]
    short_prompt.short_description = "Prompt"