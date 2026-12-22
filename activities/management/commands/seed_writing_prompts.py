from django.core.management.base import BaseCommand
from django.utils.text import slugify

from activities.models import Domain, WritingPrompt

# (question, difficulty). Questions ask for explaining, persuading or
# informing someone, so they practise communication and not just the subject.
PROMPTS = {
    "Cloud Computing": [
        ("What is cloud computing? Explain it as if you were talking to a friend who has never heard of it.", "easy"),
        ("Explain the difference between IaaS, PaaS and SaaS to a manager who has no technical background.", "medium"),
        ("Your team wants to move its servers to the cloud. Write a short email to your manager explaining the main benefit and one risk.", "medium"),
        ("Describe a situation where a company should not move to the public cloud, and justify your view.", "hard"),
    ],
    "Artificial Intelligence": [
        ("What is artificial intelligence? Explain it simply to someone who has never used it.", "easy"),
        ("Explain how a chatbot understands a question and produces an answer, without technical jargon.", "medium"),
        ("Describe one way AI could change the job you hope to do in five years.", "medium"),
        ("Should companies tell customers when they are talking to an AI instead of a person? Give your opinion with reasons.", "hard"),
    ],
    "Pharmaceuticals": [
        ("Explain the difference between a brand-name drug and a generic drug to a customer at a pharmacy counter.", "easy"),
        ("Explain why medicines go through clinical trials before they reach patients.", "medium"),
        ("Write a short note for a patient explaining why they must finish a full course of antibiotics.", "medium"),
        ("Discuss one ethical challenge in drug pricing and give your view.", "hard"),
    ],
    "Cybersecurity": [
        ("Explain what phishing is and how to spot it, as if you were briefing new employees.", "easy"),
        ("Explain why using the same password everywhere is risky, to a non-technical audience.", "easy"),
        ("Convince a colleague to turn on two-factor authentication for their accounts.", "medium"),
        ("A teammate accidentally shared a password in a public chat. Write the message you would send to the team.", "medium"),
    ],
    "Healthcare": [
        ("Explain to a patient, in simple words, why regular check-ups matter even when they feel healthy.", "easy"),
        ("Explain the importance of hand hygiene to new hospital volunteers.", "easy"),
        ("How can technology make healthcare more accessible in rural areas? Share your view.", "medium"),
        ("Describe how you would share difficult news with a patient's family clearly and with empathy.", "hard"),
    ],
    "Business Communication": [
        ("Introduce yourself in a professional setting, like the start of a job interview.", "easy"),
        ("Politely decline a meeting invitation and suggest an alternative.", "easy"),
        ("Write a short update telling your team that a project deadline has moved by one week.", "medium"),
        ("Describe a mistake you made at work and what you learned from it, as you would in an interview.", "hard"),
    ],
}


class Command(BaseCommand):
    help = "Load the starter bank of Write on a Topic questions. Safe to run more than once."

    def handle(self, *args, **options):
        created = 0
        for domain_name, questions in PROMPTS.items():
            domain, _ = Domain.objects.get_or_create(
                slug=slugify(domain_name), defaults={"name": domain_name})
            for question, difficulty in questions:
                _, was_created = WritingPrompt.objects.get_or_create(
                    domain=domain, question=question, defaults={"difficulty": difficulty})
                created += was_created
        self.stdout.write(self.style.SUCCESS(
            f"{created} new questions added ({WritingPrompt.objects.count()} total)."))
