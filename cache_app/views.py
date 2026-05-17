import json
import time
from django.http import JsonResponse
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from .models import RequestLog
from .services.cache import get_cached_response, store_response
from .services.llm import call_llm

#Dashboard imports
from django.shortcuts import render
from django.utils import timezone
from django.db.models import Count, Avg
from django.db.models.functions import TruncDate
import datetime


@method_decorator(csrf_exempt, name="dispatch")
class PromptView(View):

    def post(self, request):
        body = json.loads(request.body)
        prompt = body.get("prompt", "").strip()

        if not prompt:
            return JsonResponse({"error": "prompt is required"}, status=400)

        start = time.monotonic()

        cached = get_cached_response(prompt)
        if cached:
            latency_ms = int((time.monotonic() - start) * 1000)
            RequestLog.objects.create(
                prompt=prompt,
                cache_hit=True,
                similarity=cached["similarity"],
                latency_ms=latency_ms,
            )
            return JsonResponse({
                "response": cached["response"],
                "cache_hit": True,
                "similarity": cached["similarity"],
                "latency_ms": latency_ms,
            })

        response_text = call_llm(prompt)
        latency_ms = int((time.monotonic() - start) * 1000)

        store_response(prompt, response_text)
        RequestLog.objects.create(
            prompt=prompt,
            cache_hit=False,
            similarity=None,
            latency_ms=latency_ms,
        )

        return JsonResponse({
            "response": response_text,
            "cache_hit": False,
            "similarity": None,
            "latency_ms": latency_ms,
        })


"""
import json
from django.http import JsonResponse
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from .services.cache import get_cached_response, store_response
from .services.llm import call_llm


@method_decorator(csrf_exempt, name="dispatch")
class PromptView(View):

    def post(self, request):
        body = json.loads(request.body)
        prompt = body.get("prompt", "").strip()

        if not prompt:
            return JsonResponse({"error": "prompt is required"}, status=400)

        # 1. Check the semantic cache first
        cached = get_cached_response(prompt)
        if cached:
            return JsonResponse({
                "response": cached["response"],
                "cache_hit": True,
                "similarity": cached["similarity"],
                "latency_note": "Served from cache",
            })

        # 2. Cache miss — call the LLM
        response_text = call_llm(prompt)

        # 3. Store this new prompt+response for future use
        store_response(prompt, response_text)

        return JsonResponse({
            "response": response_text,
            "cache_hit": False,
            "similarity": None,
            "latency_note": "Called LLM API",
        })
"""

"""
Key Differences between the two Prompt Views above

1. Request Logging (RequestLog)

First Code: Logs every request to the database using RequestLog.objects.create().
Records whether it was a cache hit or miss.
Records similarity score (on hits).
Records actual latency.

Second Code: No logging at all.

This is the biggest difference.
2. Latency Measurement

First Code: Uses time.monotonic() to accurately measure end-to-end latency and includes latency_ms in both the log and the JSON response.
Second Code: No latency measurement.

3. Response JSON Structure
First Code returns:
JSON{
  "response": "...",
  "cache_hit": true,
  "similarity": 0.9234,
  "latency_ms": 45
}
Second Code returns:
JSON{
  "response": "...",
  "cache_hit": true,
  "similarity": 0.9234,
  "latency_note": "Served from cache"
}
4. Code Organization & Imports

The second (commented) version is cleaner:
Imports are at the top.
Better separation of concerns with comments (1. Check cache, 2. Call LLM, 3. Store).

The first version has imports inside the file (not shown in your snippet) and more logic mixed together.


Which One is Better?
The first (active) version is more production-ready because:

You can monitor cache hit rate over time.
You can analyze average latency.
You can track how often the cache is saving you money/time.
You have proper observability.

The second version is better for:

Early development / prototyping.
When you want minimal code.

"""


class DashboardView(View):

    def get(self, request):
        now = timezone.now()
        last_24h = now - datetime.timedelta(hours=24)
        last_7d  = now - datetime.timedelta(days=7)

        # --- Metric cards ---
        logs_24h = RequestLog.objects.filter(created_at__gte=last_24h)
        total_24h = logs_24h.count()
        hits_24h  = logs_24h.filter(cache_hit=True).count()
        hit_rate  = round((hits_24h / total_24h * 100) if total_24h else 0, 1)

        from .models import CacheEntry
        total_entries = CacheEntry.objects.count()
        total_hits_ever = RequestLog.objects.filter(cache_hit=True).count()

        avg_hit_latency  = logs_24h.filter(cache_hit=True).aggregate(a=Avg("latency_ms"))["a"] or 0
        avg_miss_latency = logs_24h.filter(cache_hit=False).aggregate(a=Avg("latency_ms"))["a"] or 0
        avg_saved = round((avg_miss_latency - avg_hit_latency) / 1000, 2)

        # --- Chart: hits vs misses per day for last 7 days ---
        daily = (
            RequestLog.objects
            .filter(created_at__gte=last_7d)
            .annotate(day=TruncDate("created_at"))
            .values("day", "cache_hit")
            .annotate(count=Count("id"))
            .order_by("day")
        )

        # Build a {date: {hits, misses}} dict covering all 7 days
        chart_data = {}
        for i in range(7):
            day = (now - datetime.timedelta(days=6 - i)).date()
            chart_data[day] = {"hits": 0, "misses": 0}

        for row in daily:
            if row["day"] in chart_data:
                key = "hits" if row["cache_hit"] else "misses"
                chart_data[row["day"]][key] = row["count"]

        chart_labels = [d.strftime("%a") for d in chart_data]
        chart_hits   = [v["hits"]   for v in chart_data.values()]
        chart_misses = [v["misses"] for v in chart_data.values()]

        # --- Recent request log ---
        recent_logs = RequestLog.objects.select_related()[:20]

        context = {
            "hit_rate": hit_rate,
            "total_entries": total_entries,
            "avg_saved": avg_saved,
            "total_hits_ever": total_hits_ever,
            "chart_labels": chart_labels,
            "chart_hits": chart_hits,
            "chart_misses": chart_misses,
            "recent_logs": recent_logs,
        }
        return render(request, "cache_app/dashboard.html", context)