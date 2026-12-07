from django.db import models
from django_scopes import ScopedManager


class Preference(models.Model):
    hash = models.CharField(max_length=64, db_index=True)
    created = models.DateTimeField(null=True, auto_now_add=True)
    modified = models.DateTimeField(null=True, auto_now=True)
    event = models.ForeignKey(
        to="event.Event",
        on_delete=models.CASCADE,
        related_name="pretalx_halfnarp_preferences",
    )
    preferred_submissions = models.TextField()

    objects = ScopedManager(event="event")

    class Meta:
        unique_together = (("hash", "event"),)

    def __str__(self):
        return f"Preference({self.hash})"

    @property
    def preferred_submission_ids(self):
        if self.preferred_submissions:
            return map(int, self.preferred_submissions.split(","))

        return []

    @preferred_submission_ids.setter
    def preferred_submission_ids(self, submission_ids):
        self.preferred_submissions = ",".join([str(i) for i in submission_ids])
