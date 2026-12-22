import json
from functools import wraps

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .models import ActivityAttempt, WritingPrompt
from .services import MAX_WORDS, MIN_WORDS, analyze_writing, clean_text


def api_login_required(view):
    """JSON endpoints answer 401 instead of redirecting to the login page."""
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Please log in to use this activity."}, status=401)
        return view(request, *args, **kwargs)
    return wrapped


@require_GET
@api_login_required
def write_prompt(request):
    """A random question for the chosen domain. `exclude` avoids repeating the
    question the user is already looking at."""
    slug = request.GET.get("domain", "").strip()
    active = WritingPrompt.objects.filter(is_active=True, domain__slug=slug)

    candidates = active
    exclude = request.GET.get("exclude", "")
    if exclude.isdigit():
        candidates = active.exclude(pk=int(exclude))

    prompt = candidates.select_related("domain").order_by("?").first() \
        or active.select_related("domain").first()   # domain with a single question
    if prompt is None:
        return JsonResponse({"error": "No questions found for this domain."}, status=404)

    return JsonResponse({
        "id": prompt.id,
        "domain": prompt.domain.name,
        "question": prompt.question,
        "difficulty": prompt.difficulty,
        "min_words": MIN_WORDS,
        "max_words": MAX_WORDS,
    })


@require_POST
@api_login_required
def write_submit(request):
    try:
        data = json.loads(request.body)
        prompt_id = int(data.get("prompt_id"))
        text = clean_text(str(data.get("text", "")))
    except (ValueError, TypeError, AttributeError):
        return JsonResponse({"error": "Invalid request."}, status=400)

    prompt = WritingPrompt.objects.filter(pk=prompt_id, is_active=True).first()
    if prompt is None:
        return JsonResponse({"error": "This question no longer exists."}, status=404)

    word_count = len(text.split())
    if word_count < MIN_WORDS:
        return JsonResponse(
            {"error": f"Please write at least {MIN_WORDS} words (you wrote {word_count})."},
            status=400)
    if word_count > MAX_WORDS:
        return JsonResponse(
            {"error": f"Please keep it under {MAX_WORDS} words (you wrote {word_count})."},
            status=400)

    result = analyze_writing(prompt.question, text)

    attempt = ActivityAttempt.objects.create(
        user=request.user,
        activity_type="write",
        prompt=prompt,
        user_text=text,
        word_count=word_count,
        scores=result["scores"],
        overall=result["overall"],
        feedback={
            "grammar_available": result["grammar_available"],
            "issues": result["issues"],
            "corrected_text": result["corrected_text"],
            "ai_feedback": result["ai_feedback"],
        },
    )

    return JsonResponse({"attempt_id": attempt.id, "word_count": word_count, **result})
