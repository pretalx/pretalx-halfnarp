from django.apps import AppConfig
from django.utils.translation import gettext_lazy

from pretalx_halfnarp import __version__


class PluginApp(AppConfig):
    name = "pretalx_halfnarp"
    verbose_name = "tbd"

    class PretalxPluginMeta:
        name = gettext_lazy("Pretalx Halfnarp")
        author = "Peter Körner, Franziska Kunsmann"
        description = gettext_lazy(
            "Pretalx-Halfnarp is a Plugin that helps you to estimate the interest in your submissions and plan "
            "room-sizes accordingly by scheduling the most requested submissions into the larger rooms. It can "
            "also help you avoid overlaps by correlating submissions that are preferred by the same people so "
            "that you can plan them at different times. "
            "\n"
            "Halfnarp is an anagram of Fahrplan, a not-yet sorted Fahrplan."
        )
        visible = True
        version = __version__
        category = "FEATURE"
        settings_links = [
            (gettext_lazy("Settings"), "plugins:pretalx_halfnarp:settings", {})
        ]
        navigation_links = [
            (gettext_lazy("Dashboard"), "plugins:pretalx_halfnarp:organiser", {})
        ]

    def ready(self):
        import datetime as dt  # noqa: PLC0415

        from pretalx.common.models.settings import hierarkey  # noqa: PLC0415

        hierarkey.add_default("halfnarp_allow_voting_until", None, dt.date)
        hierarkey.add_default("halfnarp_hub_import_url", "", str)
        hierarkey.add_default("halfnarp_hub_conference_slug", "", str)

        from . import signals  # noqa: F401, PLC0415
