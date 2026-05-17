from django.db import models


class CacheEntry(models.Model):
    prompt = models.TextField()
    response = models.TextField()
    # Store the vector as a JSON array of floats
    vector = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    last_hit_at = models.DateTimeField(null=True, blank=True)
    hit_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Cache entries"

    def __str__(self):
        return self.prompt[:80]


class RequestLog(models.Model):
    prompt = models.TextField()
    cache_hit = models.BooleanField()
    similarity = models.FloatField(null=True, blank=True)  # None on miss
    latency_ms = models.PositiveIntegerField()             # total response time
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        status = "HIT" if self.cache_hit else "MISS"
        return f"{status} — {self.prompt[:60]}"

"""

We need a RequestLog model to record every prompt that 
comes in — hit or miss — so the dashboard has something to aggregate.

"""