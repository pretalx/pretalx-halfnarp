import random
import secrets
from datetime import timedelta

from django.views.generic import TemplateView
from django_context_decorator import context

from pretalx.cfp.views.event import EventPageMixin
from pretalx.submission.models import SubmissionStates

from pretalx_halfnarp.models import Preference
from pretalx_halfnarp.views import HASH_COOKIE, voting_is_enabled


class FrontendView(EventPageMixin, TemplateView):
    template_name = "pretalx_halfnarp/frontend.html"
    halfnarp_hash = None

    def get(self, request, *args, **kwargs):
        self.halfnarp_hash = self.request.COOKIES.get(HASH_COOKIE, None)
        if not self.halfnarp_hash:
            self.halfnarp_hash = secrets.token_hex(32)

        response = super().get(request, *args, **kwargs)
        response.set_cookie(
            HASH_COOKIE,
            self.halfnarp_hash,
            httponly=True,
            secure=True,
            samesite="Lax",
            max_age=timedelta(days=365).total_seconds(),
        )
        return response

    @context
    def submissions(self):
        submissions = list(
            self.request.event.submissions.filter(
                state__in=[SubmissionStates.ACCEPTED, SubmissionStates.CONFIRMED]
            )
            .select_related("track")
            .with_sorted_speakers()
        )
        random.Random(self.halfnarp_hash).shuffle(submissions)  # noqa: S311  -- cosmetic
        return submissions

    @context
    def preferred_submissions(self):
        try:
            preference = Preference.objects.get(
                hash=self.halfnarp_hash, event=self.request.event
            )
            return list(preference.preferred_submission_ids)
        except Preference.DoesNotExist:
            return []

    @context
    def voting_is_enabled(self):
        return voting_is_enabled(self.request.event)
