import datetime as dt
import json
import types

import pytest
from bs4 import BeautifulSoup
from django.test import RequestFactory
from django.urls import reverse
from django_scopes import scopes_disabled

from pretalx.schedule.domain.release import freeze_schedule

from pretalx_halfnarp.models import Preference
from pretalx_halfnarp.signals import halfnarp_activitylog_display
from pretalx_halfnarp.views import HASH_COOKIE
from pretalx_halfnarp.views.frontend import FrontendView
from pretalx_halfnarp.views.organiser import OrganiserView


@pytest.mark.django_db
def test_frontend_sets_cookie_when_missing(client, event, submission):
    response = client.get(
        reverse("plugins:pretalx_halfnarp:frontend", kwargs={"event": event.slug})
    )
    assert response.status_code == 200
    assert HASH_COOKIE in response.cookies
    assert submission.title in response.content.decode()


@pytest.mark.django_db
def test_frontend_reuses_existing_cookie(client, event, submission, preference):
    client.cookies[HASH_COOKIE] = preference.hash
    response = client.get(
        reverse("plugins:pretalx_halfnarp:frontend", kwargs={"event": event.slug})
    )
    assert response.status_code == 200
    assert response.cookies[HASH_COOKIE].value == preference.hash
    page = BeautifulSoup(response.content, "html.parser")
    card = page.select_one(f'.submission[data-id="{submission.id}"]')
    toggle = card.select_one('button[aria-pressed="true"]')
    assert toggle.get_text(strip=True) == submission.title
    assert card.select_one("a[href]").find_parent("button") is None


@pytest.mark.django_db
@pytest.mark.parametrize("closed", (False, True))
def test_hub_transfer_respects_settings_and_saved_choices(
    client, event, submission, preference, closed
):
    url = reverse("plugins:pretalx_halfnarp:frontend", kwargs={"event": event.slug})
    client.cookies[HASH_COOKIE] = preference.hash
    assert 'class="hub-transfer"' not in client.get(url).content.decode()

    event.settings.set(
        "halfnarp_hub_import_url",
        "https://hub.example.org/en/favorites/import/fahrplan/",
    )
    if closed:
        event.settings.set("halfnarp_allow_voting_until", "2000-01-01")
    content = client.get(url).content.decode()
    assert 'data-conference="test"' in content
    assert f'data-code="{submission.code}"' in content
    assert (
        f'class="saved-preference" data-code="{submission.code}"' in content
    ) == closed

    event.settings.set("halfnarp_hub_conference_slug", "hub-slug")
    assert 'data-conference="hub-slug"' in client.get(url).content.decode()


@pytest.mark.django_db
def test_frontend_no_submissions(client, event):
    response = client.get(
        reverse("plugins:pretalx_halfnarp:frontend", kwargs={"event": event.slug})
    )
    assert response.status_code == 200
    assert "does not have any submissions" in response.content.decode()


@pytest.mark.django_db
def test_voting_disabled_when_schedule_released(client, event, submission):
    with scopes_disabled():
        freeze_schedule(event.wip_schedule, "v1")
    response = client.get(
        reverse("plugins:pretalx_halfnarp:frontend", kwargs={"event": event.slug})
    )
    assert response.status_code == 200
    assert "voting period has ended" in response.content.decode()


@pytest.mark.django_db
def test_voting_enabled_until_future_date(client, event, submission):
    event.settings.set("halfnarp_allow_voting_until", "2099-12-31")
    response = client.get(
        reverse("plugins:pretalx_halfnarp:frontend", kwargs={"event": event.slug})
    )
    assert response.status_code == 200
    assert submission.title in response.content.decode()


@pytest.mark.django_db
def test_voting_enabled_on_selected_day(client, event, submission):
    today = dt.date.today().isoformat()
    event.settings.set("halfnarp_allow_voting_until", today)
    response = client.get(
        reverse("plugins:pretalx_halfnarp:frontend", kwargs={"event": event.slug})
    )
    assert response.status_code == 200
    assert submission.title in response.content.decode()


@pytest.mark.django_db
def test_voting_disabled_after_past_date(client, event, submission):
    event.settings.set("halfnarp_allow_voting_until", "2000-01-01")
    response = client.get(
        reverse("plugins:pretalx_halfnarp:frontend", kwargs={"event": event.slug})
    )
    assert response.status_code == 200
    assert "voting period has ended" in response.content.decode()


@pytest.mark.django_db
def test_voting_is_enabled_handles_attributeerror(event):
    class BrokenSettings:
        @property
        def halfnarp_allow_voting_until(self):
            raise AttributeError

    class FakeEvent:
        settings = BrokenSettings()
        current_schedule = None

    view = FrontendView()
    view.request = RequestFactory().get("/")
    view.request.event = FakeEvent()
    assert view.voting_is_enabled() is True


@pytest.mark.django_db
def test_api_get_without_cookie(client, event):
    response = client.get(
        reverse(
            "plugins:pretalx_halfnarp:frontend_my_preferences_api",
            kwargs={"event": event.slug},
        )
    )
    assert response.status_code == 404


@pytest.mark.django_db
def test_api_get_without_preference(client, event):
    client.cookies[HASH_COOKIE] = "no-such-hash"
    response = client.get(
        reverse(
            "plugins:pretalx_halfnarp:frontend_my_preferences_api",
            kwargs={"event": event.slug},
        )
    )
    assert response.status_code == 404


@pytest.mark.django_db
def test_api_get_with_preference(client, event, preference, submission):
    client.cookies[HASH_COOKIE] = preference.hash
    response = client.get(
        reverse(
            "plugins:pretalx_halfnarp:frontend_my_preferences_api",
            kwargs={"event": event.slug},
        )
    )
    assert response.status_code == 200
    assert submission.id in response.json()["preferred_submissions"]


@pytest.mark.django_db
def test_api_post_invalid_data(client, event):
    client.cookies[HASH_COOKIE] = "somehash"
    response = client.post(
        reverse(
            "plugins:pretalx_halfnarp:frontend_my_preferences_api",
            kwargs={"event": event.slug},
        ),
        data=json.dumps({"preferred_submissions": "not-a-list"}),
        content_type="application/json",
    )
    assert response.status_code == 400


@pytest.mark.django_db
def test_api_post_without_cookie(client, event, submission):
    response = client.post(
        reverse(
            "plugins:pretalx_halfnarp:frontend_my_preferences_api",
            kwargs={"event": event.slug},
        ),
        data=json.dumps({"preferred_submissions": [submission.id]}),
        content_type="application/json",
    )
    assert response.status_code == 400


@pytest.mark.django_db
def test_api_post_creates_preference(client, event, submission):
    client.cookies[HASH_COOKIE] = "freshhash"
    response = client.post(
        reverse(
            "plugins:pretalx_halfnarp:frontend_my_preferences_api",
            kwargs={"event": event.slug},
        ),
        data=json.dumps({"preferred_submissions": [submission.id]}),
        content_type="application/json",
    )
    assert response.status_code == 204
    with scopes_disabled():
        pref = Preference.objects.get(hash="freshhash", event=event)
        assert list(pref.preferred_submission_ids) == [submission.id]


@pytest.mark.django_db
@pytest.mark.parametrize("closed_by", ("deadline", "schedule"))
def test_api_post_rejected_after_voting_closed(
    client, event, preference, submission, closed_by
):
    if closed_by == "deadline":
        event.settings.set("halfnarp_allow_voting_until", "2000-01-01")
    else:
        with scopes_disabled():
            freeze_schedule(event.wip_schedule, "v1")
    client.cookies[HASH_COOKIE] = preference.hash
    old_ids = list(preference.preferred_submission_ids)
    response = client.post(
        reverse(
            "plugins:pretalx_halfnarp:frontend_my_preferences_api",
            kwargs={"event": event.slug},
        ),
        data=json.dumps({"preferred_submissions": [submission.id, 12345]}),
        content_type="application/json",
    )
    assert response.status_code == 403
    with scopes_disabled():
        preference.refresh_from_db()
        assert list(preference.preferred_submission_ids) == old_ids


@pytest.mark.django_db
def test_api_post_updates_preference(client, event, preference, submission):
    client.cookies[HASH_COOKIE] = preference.hash
    response = client.post(
        reverse(
            "plugins:pretalx_halfnarp:frontend_my_preferences_api",
            kwargs={"event": event.slug},
        ),
        data=json.dumps({"preferred_submissions": [submission.id]}),
        content_type="application/json",
    )
    assert response.status_code == 204
    with scopes_disabled():
        preference.refresh_from_db()
        assert list(preference.preferred_submission_ids) == [submission.id]


@pytest.mark.django_db
def test_organiser_dashboard(orga_client, event, preference, submission):
    response = orga_client.get(
        reverse("plugins:pretalx_halfnarp:organiser", kwargs={"event": event.slug})
    )
    assert response.status_code == 200
    assert submission.title in response.content.decode()


@pytest.mark.django_db
def test_organiser_dashboard_empty(orga_client, event):
    response = orga_client.get(
        reverse("plugins:pretalx_halfnarp:organiser", kwargs={"event": event.slug})
    )
    assert response.status_code == 200
    assert "no votes yet" in response.content.decode()


@pytest.mark.django_db
def test_organiser_dashboard_ignores_deleted_submissions(orga_client, event):
    with scopes_disabled():
        pref = Preference(hash="ghosthash", event=event)
        pref.preferred_submission_ids = [99999]
        pref.save()
    response = orga_client.get(
        reverse("plugins:pretalx_halfnarp:organiser", kwargs={"event": event.slug})
    )
    assert response.status_code == 200


@pytest.mark.django_db
def test_organiser_dashboard_visible_to_reviewer(review_client, event):
    response = review_client.get(
        reverse("plugins:pretalx_halfnarp:organiser", kwargs={"event": event.slug})
    )
    assert response.status_code == 200


@pytest.mark.django_db
def test_organiser_dashboard_forbidden_for_unprivileged(other_client, event):
    response = other_client.get(
        reverse("plugins:pretalx_halfnarp:organiser", kwargs={"event": event.slug})
    )
    assert response.status_code == 404


@pytest.mark.django_db
def test_organiser_get_object(event):
    view = OrganiserView()
    view.request = RequestFactory().get("/")
    view.request.event = event
    assert view.get_object() == event


@pytest.mark.django_db
def test_settings_view_get(orga_client, event):
    response = orga_client.get(
        reverse("plugins:pretalx_halfnarp:settings", kwargs={"event": event.slug})
    )
    assert response.status_code == 200


@pytest.mark.django_db
def test_settings_view_post(orga_client, event):
    response = orga_client.post(
        reverse("plugins:pretalx_halfnarp:settings", kwargs={"event": event.slug}),
        {
            "halfnarp_allow_voting_until": "2099-12-31",
            "halfnarp_hub_import_url": "https://hub.example.org/en/favorites/import/fahrplan/",
            "halfnarp_hub_conference_slug": "hub-slug",
        },
        follow=True,
    )
    assert response.status_code == 200
    assert event.settings.halfnarp_allow_voting_until == dt.date(2099, 12, 31)
    assert event.settings.halfnarp_hub_import_url.endswith("/import/fahrplan/")
    assert event.settings.halfnarp_hub_conference_slug == "hub-slug"


@pytest.mark.django_db
def test_settings_view_post_is_logged(orga_client, orga_user, event):
    url = reverse("plugins:pretalx_halfnarp:settings", kwargs={"event": event.slug})
    orga_client.post(url, {"halfnarp_allow_voting_until": "2099-12-31"})
    orga_client.post(url, {"halfnarp_allow_voting_until": "2099-12-31"})
    with scopes_disabled():
        logs = list(
            event.logged_actions().filter(
                action_type="pretalx_halfnarp.settings.update"
            )
        )
    assert len(logs) == 1
    assert logs[0].person == orga_user
    assert logs[0].is_orga_action
    assert logs[0].data["changes"] == {
        "halfnarp_allow_voting_until": {"old": None, "new": "2099-12-31"}
    }
    assert str(logs[0].display) == "The Halfnarp settings have been modified."
    other = types.SimpleNamespace(action_type="pretalx.event.update")
    assert halfnarp_activitylog_display(event, other) is None


@pytest.mark.django_db
def test_settings_view_forbidden_for_reviewer(review_client, event):
    response = review_client.get(
        reverse("plugins:pretalx_halfnarp:settings", kwargs={"event": event.slug})
    )
    assert response.status_code == 404


@pytest.mark.django_db
@pytest.mark.parametrize("url_name", ("organiser", "settings"))
def test_orga_views_redirect_anonymous_to_login(client, event, url_name):
    response = client.get(
        reverse(f"plugins:pretalx_halfnarp:{url_name}", kwargs={"event": event.slug})
    )
    assert response.status_code == 302
    assert "/login/" in response.url
