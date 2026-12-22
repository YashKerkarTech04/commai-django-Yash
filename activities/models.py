from django.conf import settings
from django.db import models


class Domain(models.Model):
    """A subject area shown in the dropdown, e.g. "Cloud Computing"."""
    name = models.CharField(max_length=60)
    slug = models.SlugField(unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class WritingPrompt(models.Model):
    DIFFICULTY = [("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")]

    domain = models.ForeignKey(Domain, on_delete=models.CASCADE, related_name="prompts")
    question = models.TextField()
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY, default="medium")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"[{self.domain.slug}] {self.question[:60]}"


class ActivityAttempt(models.Model):
    """One row per attempt, shared by every activity so the progress
    dashboard and recommendations can read from a single table."""
    ACTIVITY = [
        ("write", "Write on a Topic"),
        ("speak", "Speak the Sentence"),
        ("quiz", "Quiz"),
        ("fill_blank", "Fill in the Blanks"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="attempts")
    activity_type = models.CharField(max_length=20, choices=ACTIVITY)
    prompt = models.ForeignKey(WritingPrompt, null=True, blank=True, on_delete=models.SET_NULL)
    user_text = models.TextField()
    word_count = models.PositiveIntegerField(default=0)
    scores = models.JSONField(default=dict)      # {"Readability": 62.1, ...}; a value is null if it could not be computed
    overall = models.FloatField(default=0)       # headline score, 0-100
    feedback = models.JSONField(default=dict)    # grammar issues, corrected text, AI feedback
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "activity_type", "created_at"])]

    def __str__(self):
        return f"{self.user} - {self.activity_type} - {self.overall}"
