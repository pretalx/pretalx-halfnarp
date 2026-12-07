from django.dispatch import receiver
from django.urls import resolve, reverse
from django.utils.translation import gettext_lazy as _

from pretalx.common.signals import activitylog_display
from pretalx.orga.signals import nav_event, nav_event_settings


@receiver(nav_event, dispatch_uid="halfnarp")
def navbar_info_settings(sender, request, **kwargs):
    url = resolve(request.path_info)
    if not request.user.has_perm("submission.orga_list_submission", request.event):
        return []

    return [
        {
            "label": _("Halfnarp"),
            "icon": "thumbs-up",
            "url": reverse(
                "plugins:pretalx_halfnarp:organiser",
                kwargs={"event": request.event.slug},
            ),
            "active": url.namespace == "plugins:pretalx_halfnarp"
            and url.url_name == "organiser",
        }
    ]


@receiver(nav_event_settings, dispatch_uid="halfnarp_nav_settings")
def navbar_info(sender, request, **kwargs):
    url = resolve(request.path_info)

    if not request.user.has_perm("event.update_event", request.event):
        return []

    return [
        {
            "label": _("Halfnarp"),
            "url": reverse(
                "plugins:pretalx_halfnarp:settings",
                kwargs={"event": request.event.slug},
            ),
            "active": url.namespace == "plugins:pretalx_halfnarp"
            and url.url_name == "settings",
        }
    ]


@receiver(activitylog_display, dispatch_uid="pretalx_halfnarp_activitylog_display")
def halfnarp_activitylog_display(sender, activitylog, **kwargs):
    if activitylog.action_type == "pretalx_halfnarp.settings.update":
        return _("The Halfnarp settings have been modified.")
